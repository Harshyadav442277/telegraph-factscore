import json, random, re, urllib.request, concurrent.futures as cf, ssl
rng = random.Random(5); K = {v['cveID']: v for v in json.load(open('kev-data/known_exploited_vulnerabilities.json'))['vulnerabilities']}
kev = [c for c in K if int(c.split('-')[1]) >= 2018]; rng.shuffle(kev)
other = ['CVE-%d-%d' % (y, n) for y, n in ((rng.choice([2021, 2022, 2023, 2024, 2025]), rng.randint(1000, 48000)) for _ in range(1500))]
def one(c):
    _, y, n = c.split('-'); u = 'https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/%s/%sxxx/%s.json' % (y, n[:-3], c)
    try: j = json.load(urllib.request.urlopen(u, timeout=20))
    except Exception: return None
    if j.get('cveMetadata', {}).get('state') != 'PUBLISHED': return None
    cs = j['containers']; ms = []
    for x in [cs.get('cna', {})] + cs.get('adp', []):
        for m in x.get('metrics', []):
            for k in ('cvssV3_1', 'cvssV3_0', 'cvssV4_0'):
                if k in m and 'baseScore' in m[k]: ms.append(m[k]['baseScore'])
    if not ms: return None
    a = (cs['cna'].get('affected') or [{}])[0]; d = next((x['value'] for x in cs['cna'].get('descriptions', []) if x['lang'].startswith('en')), '')
    return dict(id=c, cvss=ms[0], vendor=a.get('vendor') or '', product=a.get('product') or '', desc=d[:200], kev=c in K, ransom=K.get(c, {}).get('knownRansomwareCampaignUse') == 'Known')
with cf.ThreadPoolExecutor(6) as ex: r = [x for x in ex.map(one, kev[:420] + other) if x]
json.dump(r, open('cves.json', 'w')); print(len(r), sum(x['kev'] for x in r), r[0], r[-1])
