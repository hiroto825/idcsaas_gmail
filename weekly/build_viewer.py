"""Build a self-contained HTML viewer for a run (results page).

Usage: python3 weekly/build_viewer.py --run 2026-12-02_2026-12-02
Output: weekly/output/viewer_<run>.html  (template: weekly/html/viewer_template.html)
"""
import os, sys, glob, json
from common import load_json, DATA, ROOT

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
run = args["--run"]
run_dir = os.path.join(DATA, "runs", run)
relj = load_json(os.path.join(run_dir, "releases.json"), {})
screen = {r["id"]: r for r in load_json(os.path.join(run_dir, "screen_result.json"), [])}
cases = []
for p in sorted(glob.glob(os.path.join(run_dir, "verify_output_*.json"))):
    cases += load_json(p, {}).get("cases", [])
verified = {i for c in cases for i in c.get("release_ids", [])}

keep = ("verdict", "company_code", "entity", "parent", "entity_type", "business_name", "launch_date",
        "target_customer_problem", "offering_value", "revenue_model", "origin_assets", "paid_evidence",
        "scalability", "ingenuity", "A", "B", "reason", "todo", "sources", "final", "release_ids")
data = {
    "period": relj.get("period"),
    "collected_at": relj.get("collected_at"),
    "feeds": relj.get("n_prtimes_feeds"),
    "cases": [{k: c.get(k) for k in keep} for c in cases],
    "releases": [
        {"id": r["id"], "src": r["source"], "code": r["code"], "co": r["company"], "date": r["date"],
         "title": r["title"], "url": r["url"],
         "stage": ("rule" if r["id"] not in screen else
                   "ai_out" if screen[r["id"]].get("screen_label") == "対象外" else
                   "verified" if r["id"] in verified else "cand"),
         "why": screen.get(r["id"], {}).get("screen_reason", "")}
        for r in relj.get("releases", [])],
}
tpl = open(os.path.join(ROOT, "html", "viewer_template.html"), encoding="utf-8").read()
blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
out = os.path.join(ROOT, "output", f"viewer_{run}.html")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w", encoding="utf-8").write(tpl.replace("/*__DATA__*/null", blob))
print(out, len(data["cases"]), "cases", len(data["releases"]), "releases")
