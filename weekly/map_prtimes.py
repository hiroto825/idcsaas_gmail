"""One-time (resumable) mapping: listed company -> PR TIMES company_id(s).

Searches PR TIMES by company name and keeps accounts whose name matches.
Usage: python3 weekly/map_prtimes.py [--limit N]
Output: weekly/data/prtimes_map.json  {code: {"name":..., "ids": [[id, account_name], ...]}}
Re-running skips codes already mapped. Unmatched companies get ids=[] (fix by hand if needed).
"""
import os, re, sys, urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
WORKERS = 4
from common import get, load_json, save_json, norm, DATA

limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
comps = load_json(os.path.join(DATA, "companies.json"), {})["companies"]
path = os.path.join(DATA, "prtimes_map.json")
mp = load_json(path, {})
todo = [c for c in comps if c["code"] not in mp][:limit]
print(f"{len(mp)} mapped, {len(todo)} to do")
def lookup(c):
    q = urllib.parse.quote(c["name"])
    raw = get(f"https://prtimes.jp/main/action.php?run=html&page=searchkey&search_word={q}")
    ids = []
    if raw:
        t = raw.decode("utf-8", "ignore")
        target = norm(c["name"])
        for (cid, cname), _ in Counter(re.findall(r'company_id/(\d+)">([^<]+)</a>', t)).most_common():
            n = norm(cname)
            if target and (n == target or n.startswith(target) or target.startswith(n) and len(n) >= 2):
                if cid not in [x[0] for x in ids]:
                    ids.append([cid, cname.replace("\x00", "")])
    return c, ids


with ThreadPoolExecutor(WORKERS) as ex:
    for i, (c, ids) in enumerate(ex.map(lookup, todo), 1):
        mp[c["code"]] = {"name": c["name"], "ids": ids}
        if i % 50 == 0 or i == len(todo):
            save_json(path, mp)
            print(f"  {i}/{len(todo)}  matched so far: {sum(1 for v in mp.values() if v['ids'])}", flush=True)
save_json(path, mp)
