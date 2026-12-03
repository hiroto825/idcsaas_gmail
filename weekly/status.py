"""Show progress of a run: which stages and batches are done.

Usage: python3 weekly/status.py --run 2026-12-02_2026-12-02
"""
import os, sys, glob, re
from common import load_json, DATA

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
d = os.path.join(DATA, "runs", args["--run"])


def nums(pat):
    return sorted(re.search(r"_(\d+)\.json$", p).group(1) for p in glob.glob(os.path.join(d, pat)))


rel = load_json(os.path.join(d, "releases.json"), {})
print("1 収集        :", f"{len(rel.get('releases', []))} 件" if rel else "未実行")
pre = load_json(os.path.join(d, "prefilter_stats.json"), {})
print("2 ルール除外  :", pre or "未実行")
si, so = nums("screen_input_*.json"), nums("screen_output_*.json")
print("3 一次選別    :", f"{len(so)}/{len(si)} バッチ完了", "未完了:", [x for x in si if x not in so] or "なし")
vi, co = nums("verify_input_*.json"), nums("collect_output_*.json")
print("4 候補まとめ  :", f"{len(vi)} バッチ" if vi else "未実行")
print("5 情報整理    :", f"{len(co)}/{len(vi)} バッチ完了", "未完了:", [x for x in vi if x not in co] or "なし")
