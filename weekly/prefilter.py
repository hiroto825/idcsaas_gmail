"""Stage 2a: rule-based prefilter (no AI). Drops releases that are clearly not new businesses
(earnings, dividends, personnel, shareholder meetings, ...) and splits the rest into
batches for AI screening.

Usage: python3 weekly/prefilter.py --run 2026-11-23_2026-11-29 [--batch 150]
Output: <run>/screen_input_XX.json (one per batch) and <run>/prefilter_stats.json
"""
import os, re, sys
from common import load_json, save_json, DATA

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
run_dir = os.path.join(DATA, "runs", args["--run"])
size = int(args.get("--batch", 150))
rel = load_json(os.path.join(run_dir, "releases.json"), {})["releases"]

DROP = re.compile(
    r"決算|業績|配当|株主総会|自己株式|自己株|役員|人事|代表取締役の異動|組織変更|株主優待|"
    r"有価証券報告書|四半期報告|定款|上場|株式分割|新株予約権|社債|資本業務提携に関する|"
    r"開示事項の経過|訂正|コーポレート・ガバナンス|月次|ＩＲ|IR説明会|説明会資料|ストックオプション|"
    r"特別損失|特別利益|減損|借入|担保|公開買付|株式の取得|子会社の異動|合併|吸収分割|監査|行動指針|"
    r"お詫び|障害|不正アクセス|リコール|価格改定|値上げ|求人|採用|セミナー|ウェビナー|展示会|出展|キャンペーン|"
    r"プレゼント|受賞|ランキング|調査結果|アンケート|寄付|寄贈|協賛|イベント開催")
KEEP = re.compile(
    r"新規事業|新事業|事業化|提供開始|サービス開始|販売開始|発売|ローンチ|リリース|開始|スタート|"
    r"サブスク|プラットフォーム|ソリューション|新サービス|社内起業|スピンアウト|カーブアウト|"
    r"子会社設立|新会社|ライセンス|受注|導入|展開|提携|実証|共同開発|設立")

keep, dropped = [], 0
for r in rel:
    t = r["title"]
    if DROP.search(t) and not KEEP.search(t):
        dropped += 1
        continue
    keep.append({k: r[k] for k in ("id", "source", "code", "company", "date", "title", "summary", "url")})

for i in range(0, len(keep), size):
    save_json(os.path.join(run_dir, f"screen_input_{i // size + 1:02d}.json"), keep[i:i + size])
stats = {"total": len(rel), "dropped_by_rule": dropped, "to_screen": len(keep),
         "batches": (len(keep) + size - 1) // size}
save_json(os.path.join(run_dir, "prefilter_stats.json"), stats)
print(stats)
