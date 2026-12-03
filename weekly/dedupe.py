"""Merge records about the same business across batches (same company + similar business name)."""
import re, unicodedata

REQ = ["organization_name", "url", "location", "summary", "assets", "customer", "problem", "value", "features", "uniqueness", "trafic"]
FIT = {"高": 0, "中": 1, "低": 2}


def key(r):
    n = unicodedata.normalize("NFKC", r.get("business_name") or "")
    n = re.sub(r"[（(「『【].*?[）)」』】]", "", n)
    n = re.sub(r"[\s・／/\-—:：、。]", "", n).lower()[:20]
    return (r.get("company_code"), n)


def score(r):
    f = r.get("final") or {}
    return (FIT.get(r.get("fit"), 3), -sum(1 for k in REQ if str(f.get(k) or "").strip()))


def dedupe(recs):
    groups = {}
    for r in recs:
        groups.setdefault(key(r), []).append(r)
    out = []
    for rs in groups.values():
        rs.sort(key=score)
        best = dict(rs[0])
        ids, srcs = [], []
        for r in rs:
            ids += [i for i in r.get("release_ids", []) if i not in ids]
            srcs += [s for s in r.get("sources", []) if s.get("url") not in {x.get("url") for x in srcs}]
        best["release_ids"], best["sources"] = ids, srcs
        out.append(best)
    return out
