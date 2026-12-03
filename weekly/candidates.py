"""Merge Stage 2 screening outputs and split candidates into Stage 3 batches.

Usage: python3 weekly/candidates.py --run 2026-11-23_2026-11-29 [--batch 8]
Output: <run>/verify_input_XX.json, <run>/screen_result.json
"""
import os, sys, glob
from common import load_json, save_json, DATA

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
run_dir = os.path.join(DATA, "runs", args["--run"])
size = int(args.get("--batch", 8))

inputs = {}
for p in sorted(glob.glob(os.path.join(run_dir, "screen_input_*.json"))):
    for r in load_json(p, []):
        inputs[r["id"]] = r
labels = {}
for p in sorted(glob.glob(os.path.join(run_dir, "screen_output_*.json"))):
    for x in load_json(p, []):
        labels[x["id"]] = x

missing = [i for i in inputs if i not in labels]
if missing:
    print(f"WARNING: {len(missing)} releases were not screened -> treated as 候補: {missing[:10]}")
cands = []
for i, r in inputs.items():
    lab = labels.get(i, {"label": "候補", "reason": "未選別（安全側で候補）"})
    r["screen_label"], r["screen_reason"] = lab["label"], lab.get("reason", "")
    if lab["label"] != "対象外":
        cands.append(r)
save_json(os.path.join(run_dir, "screen_result.json"), list(inputs.values()))

for old in glob.glob(os.path.join(run_dir, "verify_input_*.json")):
    os.remove(old)
cands.sort(key=lambda r: (r["code"], r["date"]))  # keep same company together for dedupe
for k in range(0, len(cands), size):
    save_json(os.path.join(run_dir, f"verify_input_{k // size + 1:02d}.json"), cands[k:k + size])
print({"screened": len(inputs), "candidates": len(cands), "verify_batches": (len(cands) + size - 1) // size})
