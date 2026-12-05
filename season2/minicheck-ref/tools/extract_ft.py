"""Rebuild PyTorch weights of the organisers' fine-tuned foundation (ec915083...) from its ONNX release.

The ONNX graph holds the weights as initialisers: named ones (embeddings, norms, biases, pooler) and
anonymous MatMul operands ('onnx::MatMul_N', stored [in, out]). The MatMul node name gives the module.
The classifier is not in the graph: it is the graph input head.weight / head.bias, read from head.safetensors.

    python extract_ft.py            # writes foundation-ref/ft_state.safetensors, then checks it against
                                    # onnxruntime with zero LoRA on three inputs (max |logit diff| < 1e-4)
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import onnx
import torch
from onnx import numpy_helper
from safetensors.torch import load_file, save_file

REF = Path("foundation-ref")  # the downloaded release: foundation.json, .onnx, .onnx.data, head.safetensors, SHA256SUMS
SNAP = Path("hub/models--lytang--MiniCheck-DeBERTa-v3-Large/snapshots")  # the pinned base, for its config and tokenizer only


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def extract():
    m = onnx.load(str(REF / "foundation.onnx"))  # reads foundation.onnx.data from the same folder
    g = m.graph
    init = {t.name: t for t in g.initializer}
    out = {}
    used = set()
    for n in g.node:
        if n.op_type == "MatMul" and n.input[1] in init and n.name.startswith("/m/"):
            mod = n.name[len("/m/"):-len("/MatMul")].replace("/inner", "").replace("/", ".")
            w = numpy_helper.to_array(init[n.input[1]])  # [in, out]
            out[mod + ".weight"] = torch.from_numpy(np.ascontiguousarray(w.T.copy()))
            used.add(n.input[1])
    for name, t in init.items():
        if name.startswith("m."):
            key = name[2:].replace(".inner.", ".")
            out[key] = torch.from_numpy(numpy_helper.to_array(t).copy())
            used.add(name)
    left = [k for k in init if k not in used]
    head = load_file(str(REF / "head.safetensors"))
    return out, head, left


def check(state, head):
    import onnxruntime as ort
    from transformers import AutoConfig, AutoModelForSequenceClassification, AutoTokenizer

    snap = next(SNAP.iterdir())
    cfg = AutoConfig.from_pretrained(str(snap), num_labels=2)
    model = AutoModelForSequenceClassification.from_config(cfg, attn_implementation="eager")
    sd = dict(state)
    print("head keys", {k: tuple(v.shape) for k, v in head.items()})
    hw = [k for k in head if k.endswith("weight")][0]
    hb = [k for k in head if k.endswith("bias")][0]
    w = head[hw]
    sd["classifier.weight"] = w if tuple(w.shape) == (2, 1024) else w.T.contiguous()
    sd["classifier.bias"] = head[hb]
    missing, unexpected = model.load_state_dict(sd, strict=False)
    print("missing", missing, "unexpected", unexpected)
    model.eval()
    tok = AutoTokenizer.from_pretrained(str(snap))
    texts = [
        "### Task:\nSummarise.\n\n### Answer:\nRevenue fell 35% in Q2.",
        "### Task:\nIs the claim true? Paris is the capital of Germany.\n\n### Reference:\nRefuted. Berlin is the capital.\n\n### Answer:\nRefuted. Paris is in France.",
        "### Task:\n" + "alpha beta gamma delta " * 140 + "\n\n### Answer:\n" + "epsilon zeta " * 60,
    ]
    sess = ort.InferenceSession(str(REF / "foundation.onnx"), providers=["CPUExecutionProvider"])
    feeds0 = {}
    for i in sess.get_inputs():
        if i.name.startswith("lora."):
            shape = [d if isinstance(d, int) else 1 for d in i.shape]
            feeds0[i.name] = np.ones(shape, np.float32) if i.name == "lora.scale" else np.zeros(shape, np.float32)
    worst = 0.0
    for t in texts:
        enc = tok(t, truncation=True, max_length=512, return_tensors="np")
        feeds = dict(feeds0)
        feeds["input_ids"] = enc["input_ids"].astype(np.int64)
        feeds["attention_mask"] = enc["attention_mask"].astype(np.int64)
        feeds["head.weight"] = head[hw].numpy().astype(np.float32)
        feeds["head.bias"] = head[hb].numpy().astype(np.float32)
        ref = sess.run(["logits"], feeds)[0]
        with torch.no_grad():
            lg = model(input_ids=torch.from_numpy(enc["input_ids"]), attention_mask=torch.from_numpy(enc["attention_mask"])).logits
            got = (lg[:, 1] - lg[:, 0]).numpy().reshape(ref.shape)  # the graph returns the reward logit[1]-logit[0]
        d = float(np.abs(ref - got).max())
        worst = max(worst, d)
        print("tokens", enc["input_ids"].shape[1], "onnx", ref.round(5).tolist(), "torch", got.round(5).tolist(), "diff", d)
    print("WORST", worst)
    return worst, sd


def main():
    for name, want in [l.split()[::-1] for l in (REF / "SHA256SUMS").read_text().splitlines() if l.strip()]:
        got = sha(REF / name)
        print(name, "OK" if got == want else f"MISMATCH {got}")
        if got != want:
            sys.exit(2)
    state, head, left = extract()
    print("tensors", len(state), "unused initialisers", len(left), left[:5])
    worst, sd = check(state, head)
    if worst > 1e-4:
        sys.exit(f"weights do not reproduce the engine: {worst}")
    save_file({k: v.contiguous() for k, v in sd.items()}, str(REF / "ft_state.safetensors"))
    print("wrote ft_state.safetensors")


if __name__ == "__main__":
    main()
