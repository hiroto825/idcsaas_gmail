"""Build a self-contained HTML viewer for a run (broad-collection mode).

Usage: python3 weekly/build_viewer.py --run 2026-12-02_2026-12-02
Output: weekly/output/viewer_<run>.html  (template: weekly/html/viewer_template.html)
"""
import os, sys, glob, json
from common import load_json, DATA, ROOT
from dedupe import dedupe
import skeleton

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
run = args["--run"]
run_dir = os.path.join(DATA, "runs", run)
relj = load_json(os.path.join(run_dir, "releases.json"), {})
screen = {r["id"]: r for r in load_json(os.path.join(run_dir, "screen_result.json"), [])}
recs = []
for p in sorted(glob.glob(os.path.join(run_dir, "collect_output_*.json"))):
    recs += load_json(p, {}).get("records", [])
done = {i for r in recs if r.get("collect", True) for i in r.get("release_ids", [])}
drop = {i for r in recs if not r.get("collect", True) for i in r.get("release_ids", [])}

data = {
    "period": relj.get("period"),
    "collected_at": relj.get("collected_at"),
    "feeds": relj.get("n_prtimes_feeds"),
    "records": skeleton.apply(run_dir, dedupe([r for r in recs if r.get("collect", True)])),
    "releases": [
        {"id": r["id"], "src": r["source"], "code": r["code"], "co": r["company"], "date": r["date"],
         "title": r["title"], "url": r["url"],
         "stage": ("rule" if r["id"] not in screen else
                   "ai_out" if screen[r["id"]].get("screen_label") == "対象外" else
                   "drop" if r["id"] in drop else "got" if r["id"] in done else "cand"),
         "why": screen.get(r["id"], {}).get("screen_reason", "")}
        for r in relj.get("releases", [])],
}
tpl = open(os.path.join(ROOT, "html", "viewer_template.html"), encoding="utf-8").read()
blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
out = os.path.join(ROOT, "output", f"viewer_{run}.html")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w", encoding="utf-8").write(tpl.replace("/*__DATA__*/null", blob))
print(out, len(data["records"]), "records", len(data["releases"]), "releases")
