"""Stage 1: collect every release of listed companies in a period (no AI, no cost).

Sources
  - TDnet (適時開示): daily lists, every listed company (kept ~31 days by TDnet)
  - PR TIMES: per-company RSS for companies mapped in prtimes_map.json

Usage: python3 weekly/collect.py --start 2026-11-23 --end 2026-11-29 [--sources tdnet,prtimes]
Output: weekly/data/runs/<start>_<end>/releases.json (+ releases.csv)
"""
import os, re, sys, csv, datetime as dt
from html import unescape
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
from common import get, load_json, save_json, DATA

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
start = dt.date.fromisoformat(args["--start"]); end = dt.date.fromisoformat(args["--end"])
run_dir = os.path.join(DATA, "runs", f"{start}_{end}")
comps = {c["code"]: c for c in load_json(os.path.join(DATA, "companies.json"), {})["companies"]}
sources = args.get("--sources", "tdnet,prtimes").split(",")
out = []

# --- TDnet ---------------------------------------------------------------
d = start
while "tdnet" in sources and d <= end:
    for page in range(1, 50):
        raw = get(f"https://www.release.tdnet.info/inbs/I_list_{page:03d}_{d:%Y%m%d}.html", wait=0.5)
        if not raw:
            break
        rows = BeautifulSoup(raw, "html.parser").select("table#main-list-table tr")
        if not rows:
            break
        for r in rows:
            tds = [td.get_text(strip=True) for td in r.find_all("td")]
            a = r.find("a", href=True)
            if len(tds) < 4 or not a:
                continue
            code = tds[1][:4]
            if code not in comps:  # keep listed domestic companies only
                continue
            out.append(dict(source="TDnet", code=code, company=comps[code]["name"], date=f"{d} {tds[0]}",
                            title=tds[3], url="https://www.release.tdnet.info/inbs/" + a["href"], summary=""))
        if len(rows) < 100:
            break
    d += dt.timedelta(days=1)
print(f"TDnet: {len(out)}")

# --- PR TIMES ------------------------------------------------------------
mp = load_json(os.path.join(DATA, "prtimes_map.json"), {}) if "prtimes" in sources else {}
feeds = [(code, v["name"], cid) for code, v in mp.items() for cid, _ in v["ids"]]


def read_feed(job):
    code, name, cid = job
    raw = get(f"https://prtimes.jp/companyrdf.php?company_id={cid}", wait=0.8)
    found = []
    if not raw:
        return found
    t = raw.decode("utf-8", "ignore")
    for item in re.findall(r"<item\b.*?</item>", t, re.S):
        def f(tag):
            m = re.search(rf"<{tag}>(.*?)</{tag}>", item, re.S)
            return unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", m.group(1))).strip() if m else ""
        date = f("dc:date")[:10]
        if not date or not (str(start) <= date <= str(end)):
            continue
        found.append(dict(source="PR TIMES", code=code, company=name, date=f("dc:date")[:16].replace("T", " "),
                          title=f("title"), url=f("link"), summary=re.sub(r"\s+", " ", f("description"))[:300]))
    return found


n_feeds = 0
with ThreadPoolExecutor(4) as ex:
    for found in ex.map(read_feed, feeds):
        out += found
        n_feeds += 1
        if n_feeds % 300 == 0:
            print(f"  PR TIMES feeds {n_feeds}/{len(feeds)}, releases so far {len(out)}", flush=True)
print(f"PR TIMES feeds read: {n_feeds}")

# dedupe by url
seen, rel = set(), []
for r in sorted(out, key=lambda x: (x["code"], x["date"])):
    if r["url"] not in seen:
        seen.add(r["url"]); rel.append(r)
for i, r in enumerate(rel, 1):
    r["id"] = f"R{i:05d}"
save_json(os.path.join(run_dir, "releases.json"),
          {"period": [str(start), str(end)], "collected_at": dt.datetime.now().isoformat(timespec="seconds"),
           "n_prtimes_feeds": n_feeds, "releases": rel})
with open(os.path.join(run_dir, "releases.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["id", "source", "code", "company", "date", "title", "url", "summary"])
    w.writeheader(); w.writerows(rel)
print(f"saved {len(rel)} releases -> {run_dir}")
