"""Minimal helpers used by engine_eval.py: the pinned tokenizer and the node's judgment template.

Training used the kit's float_runtime.train_adapter unchanged except for where the frozen base weights come from. With the
fine-tuned foundation, load the weights extract_ft.py wrote instead of the pinned checkpoint:

    cfg = AutoConfig.from_pretrained(<pinned snapshot>, num_labels=2)
    model = AutoModelForSequenceClassification.from_config(cfg, attn_implementation="eager")
    model.load_state_dict(load_file("foundation-ref/ft_state.safetensors"), strict=True)
"""
import os
from pathlib import Path


class kit:  # noqa: N801  (mirrors float_runtime.train_adapter.render, character for character)
    @staticmethod
    def render(prompt: str, answer: str) -> str:
        return f"### Task:\n{prompt}\n\n### Answer:\n{answer}"


def tokenizer():
    from transformers import AutoTokenizer

    snap = Path(os.environ["MINICHECK_SNAPSHOT"])  # snapshots/<pinned revision> of lytang/MiniCheck-DeBERTa-v3-Large
    return AutoTokenizer.from_pretrained(str(snap))
