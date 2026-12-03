"""List fit 高/中 records whose ⑦ required fields are empty (targets for FILL_BRIEF).

Usage: python3 weekly/fill_targets.py --run 2026-12-02_2026-12-02
"""
import os, sys, glob, json
from common import DATA

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
REQ = ["organization_name", "url", "location", "summary", "assets", "customer", "problem", "value", "features", "uniqueness", "trafic"]
for p in sorted(glob.glob(os.path.join(DATA, "runs", args["--run"], "collect_output_*.json"))):
    for r in json.load(open(p, encoding="utf-8")).get("records", []):
        if not r.get("collect", True) or r.get("fit") not in ("高", "中"):
            continue
        f = r.get("final") or {}
        miss = [k for k in REQ if not str(f.get(k) or "").strip()]
        if miss:
            src = (r.get("sources") or [{}])[0].get("url", "")
            print(f"{os.path.basename(p)}\t{','.join(r.get('release_ids', []))}\t{r.get('entity')}｜{r.get('business_name')}\t空欄: {','.join(miss)}\t{src}")
