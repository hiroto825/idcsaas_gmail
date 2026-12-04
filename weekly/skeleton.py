"""Skeleton stage (SKELETON_PROMPT.md): regenerate ⑦ text fields for 高・中 records.

python3 weekly/skeleton.py --run <RUN> --batch 12   # write skeleton_input_XX.json
python3 weekly/skeleton.py --run <RUN> --check XX   # validate skeleton_output_XX.json
apply(run_dir, recs) is used by build_excel / build_viewer to overlay the outputs.
"""
import os, sys, glob, json, re
from common import load_json, save_json, DATA
from dedupe import dedupe

FIELDS = ["summary", "customer", "problem", "value", "uniqueness", "features"]


def load_recs(run_dir):
    recs = []
    for p in sorted(glob.glob(os.path.join(run_dir, "collect_output_*.json"))):
        recs += load_json(p, {}).get("records", [])
    return dedupe([r for r in recs if r.get("collect", True)])


def fmt_features(fs):
    return "\n\n".join(f"<{i}.{f.get('name','').strip('<>').split('.',1)[-1]}>\n{f.get('text','')}" for i, f in enumerate(fs, 1))


def keys(recs):
    """release_ids[0], plus the business name when two records share the same first release."""
    from collections import Counter
    c = Counter((r.get("release_ids") or [""])[0] for r in recs)
    rk = lambda r: (r.get("release_ids") or [""])[0]
    return {id(r): rk(r) if c[rk(r)] == 1 else f"{rk(r)}#{(r.get('business_name') or '')[:12]}" for r in recs}


def load_outputs(run_dir):
    out = {}
    for p in sorted(glob.glob(os.path.join(run_dir, "skeleton_output_*.json"))):
        for s in load_json(p, []):
            out[s.get("key")] = s
    return out


def apply(run_dir, recs):
    sk = load_outputs(run_dir)
    ks = keys(recs)
    for r in recs:
        s = sk.get(ks[id(r)])
        if not s:
            continue
        if s.get("pattern") == "B":
            r["skeleton"] = "B: " + s.get("reason", "")
            continue
        f = dict(r.get("final") or {})
        for k in FIELDS[:-1]:
            if s.get(k):
                f[k] = s[k]
        if s.get("features"):
            f["features"] = fmt_features(s["features"])
        r["skeleton_sources"] = s.get("sources", [])
        if s.get("url"):
            f["url"] = s["url"]
        r["final"], r["skeleton"] = f, "A"
    return recs


def check(s):
    errs = []
    if s.get("pattern") == "B":
        return errs if s.get("reason") else ["B なのに reason が空"]
    L = lambda k: len(s.get(k) or "")
    if not 70 <= L("summary") <= 100: errs.append(f"summary {L('summary')}字（70〜100）")
    if (s.get("summary") or "").endswith("。"): errs.append("summary の文末に句点")
    if not 250 <= L("uniqueness") <= 350: errs.append(f"uniqueness {L('uniqueness')}字（250〜350）")
    if "このサービスのKSF（成功要因）は" not in (s.get("uniqueness") or ""): errs.append("uniqueness に KSF の一文がない")
    if not re.search(r"を実現したいが.*ため.*が困難である", s.get("problem") or ""): errs.append("problem の形式")
    fs = s.get("features") or []
    if not 1 <= len(fs) <= 5: errs.append(f"features {len(fs)}個（1〜5）")
    for i, f in enumerate(fs, 1):
        n = len(f.get("text") or "")
        if not 100 <= n <= 150: errs.append(f"features[{i}] {n}字（100〜150）")
    if "crunchbase" in json.dumps(s, ensure_ascii=False).lower(): errs.append("禁止語")
    for k in ["company"] + FIELDS[:-1]:
        if not s.get(k): errs.append(f"{k} が空")
    return errs


if __name__ == "__main__":
    a = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    run_dir = os.path.join(DATA, "runs", a["--run"])
    if "--check" in a:
        bad = 0
        for s in load_json(os.path.join(run_dir, f"skeleton_output_{a['--check']}.json"), []):
            e = check(s)
            if e:
                bad += 1; print(s.get("key"), "／".join(e))
        print("NG", bad)
        sys.exit(0)
    allr = load_recs(run_dir)
    ks = keys(allr)
    recs = [r for r in allr if r.get("fit") in ("高", "中")]
    recs.sort(key=lambda r: (r.get("fit") != "高", r.get("company_code", "")))
    items = []
    for r in recs:
        f = r.get("final") or {}
        items.append({"key": ks[id(r)], "fit": r.get("fit"), "事業主体": r.get("entity"), "上場親会社": r.get("parent"),
                      "事業・サービス名": r.get("business_name"), "URL": f.get("url", ""), "発表日": (r.get("sources") or [{}])[0].get("published", ""),
                      "発表リリースURL": [s.get("url") for s in r.get("sources", [])][:4], "国籍": f.get("location") or "日本",
                      "サービス概要": f.get("summary", ""), "段階": r.get("stage"), "メモ": r.get("note", "")})
    n = int(a.get("--batch", 12))
    for i in range(0, len(items), n):
        save_json(os.path.join(run_dir, f"skeleton_input_{i // n + 1:02d}.json"), items[i:i + n])
    print({"targets": len(items), "batches": (len(items) + n - 1) // n})
