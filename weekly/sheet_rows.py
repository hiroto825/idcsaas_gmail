"""Daily: build the ⑦ rows to append to the Google Sheet, skipping businesses already in it.

Usage: python3 weekly/sheet_rows.py --run 2026-12-03_2026-12-03 [--existing existing.json]
  existing.json: the sheet's current rows as returned by get_values (list of lists, A:AD, header included)
Output: weekly/data/runs/<run>/sheet_rows.json  (list of 30-column rows, ⑦ column order)
"""
import os, sys, glob, json, re
from common import load_json, DATA
from dedupe import dedupe
import skeleton

FINAL_COLS = ["master_id", "organization_name", "url", "location", "summary", "funding_date", "funding_round",
              "funding_amount", "investors", "business_model", "industry", "trend", "service_model", "target1_gender",
              "target1_age", "target2_gender", "target2_age", "target1_industry", "target1_department",
              "target2_industry", "target2_department", "skills", "assets", "description", "customer", "problem",
              "value", "features", "uniqueness", "trafic"]
REQ = ["organization_name", "url", "location", "summary", "assets", "customer", "problem", "value", "features",
       "uniqueness", "trafic"]
IO, IU, IS = FINAL_COLS.index("organization_name"), FINAL_COLS.index("url"), FINAL_COLS.index("summary")


def norm(s):
    return re.sub(r"[\s・･、。,.（）()「」『』\-ー－株式会社]", "", str(s or "")).lower()


def norm_url(u):
    u = re.sub(r"^https?://", "", str(u or "").strip().lower()).rstrip("/")
    return re.sub(r"^www\.", "", u)


def same(a, b):
    """Same business: same organization and (same specific URL, or same summary opening)."""
    if norm(a[IO]) != norm(b[IO]):
        return False
    ua, ub = norm_url(a[IU]), norm_url(b[IU])
    if ua and ua == ub and "/" in ua:          # service page, not just a company domain
        return True
    return norm(a[IS])[:20] == norm(b[IS])[:20]


def main():
    args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    run_dir = os.path.join(DATA, "runs", args["--run"])
    existing = load_json(args["--existing"], []) if args.get("--existing") else []
    existing = [(r + [""] * 30)[:30] for r in existing[1:]]   # drop header
    recs = []
    for p in sorted(glob.glob(os.path.join(run_dir, "collect_output_*.json"))):
        recs += load_json(p, {}).get("records", [])
    got = skeleton.apply(run_dir, dedupe([r for r in recs if r.get("collect", True)]))
    fit = {"高": 0, "中": 1}
    got = sorted([r for r in got if r.get("fit") in fit], key=lambda r: (fit[r["fit"]], r.get("company_code", "")))
    rows, dup, hole = [], 0, 0
    for r in got:
        f = r.get("final") or {}
        if str(r.get("skeleton", "")).startswith("B") or any(not str(f.get(k) or "").strip() for k in REQ):
            hole += 1
            continue
        row = [str(f.get(k) or "") for k in FINAL_COLS]
        if any(same(row, e) for e in existing + rows):
            dup += 1
            continue
        rows.append(row)
    out = os.path.join(run_dir, "sheet_rows.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"append": len(rows), "already_in_sheet": dup, "incomplete": hole,
                      "names": [r[IO] + " / " + r[IS][:30] for r in rows]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
