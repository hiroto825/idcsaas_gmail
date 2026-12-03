"""Stage 4: compile a run into an Excel workbook (broad-collection mode).

Usage: python3 weekly/build_excel.py --run 2026-12-02_2026-12-02
Output: weekly/output/新規事業_週次_<run>.xlsx
Sheets: ⓪前提 / ①サマリー / ②収集一覧 / ⑤全リリース / ⑦最終整形
"""
import os, sys, glob
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from common import load_json, DATA, ROOT
from dedupe import dedupe
import skeleton

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
run = args["--run"]
run_dir = os.path.join(DATA, "runs", run)
OUT = os.path.join(ROOT, "output", f"新規事業_週次_{run}.xlsx")
HDR = PatternFill("solid", fgColor="DDEBF7")

relj = load_json(os.path.join(run_dir, "releases.json"), {})
rel = relj.get("releases", [])
pre = load_json(os.path.join(run_dir, "prefilter_stats.json"), {})
screen = {r["id"]: r for r in load_json(os.path.join(run_dir, "screen_result.json"), [])}
recs = []
for p in sorted(glob.glob(os.path.join(run_dir, "collect_output_*.json"))):
    recs += load_json(p, {}).get("records", [])
got = skeleton.apply(run_dir, dedupe([r for r in recs if r.get("collect", True)]))
dropped = [r for r in recs if not r.get("collect", True)]
done_ids = {i for r in recs for i in r.get("release_ids", [])}
drop_ids = {i: r.get("note", "") for r in dropped for i in r.get("release_ids", [])}
CAT_ORDER = ["新規事業・新会社", "新サービス", "新商品", "実証・PoC", "提携・共同開発", "実績・続報", "機能追加・リニューアル", "その他"]
FIT = {"高": 0, "中": 1, "低": 2}
got.sort(key=lambda r: (FIT.get(r.get("fit"), 3), CAT_ORDER.index(r.get("category")) if r.get("category") in CAT_ORDER else 99, r.get("company_code", "")))
REQ = ["organization_name", "url", "location", "summary", "assets", "customer", "problem", "value", "features", "uniqueness", "trafic"]
missing = lambda r: [k for k in REQ if not str((r.get("final") or {}).get(k) or "").strip()] + (["骨子B（特定不可）"] if str(r.get("skeleton", "")).startswith("B") else [])
fin = [r for r in got if r.get("fit") in ("高", "中") and not missing(r)]


def sheet(ws, header, rows, widths=None, freeze="B2"):
    ws.append(header)
    for r in rows:
        ws.append(r)
    for cell in ws[1]:
        cell.font = Font(bold=True); cell.fill = HDR
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for i in range(1, len(header) + 1):
        ws.column_dimensions[get_column_letter(i)].width = (widths or {}).get(i, 24)
    ws.freeze_panes = freeze
    if len(header) > 2:
        ws.auto_filter.ref = ws.dimensions


start, end = relj.get("period", ["", ""])
wb = Workbook()
ws = wb.active; ws.title = "⓪前提"
premise = [
    ("この表は何か", f"{start}〜{end} に国内上場企業（約3,700社）とその子会社が出したリリースから、"
                    "新しい事業・サービス・商品に関する発表を広く集め、IDC マスター形式に整理したもの。"),
    ("収集方針", "お手本（ReCute・NURA・KINTO・はこビュン等の13事例）と同じタイプ＝既存企業が自社資産を別用途に転用、"
               "または売り方・課金の仕組みを変えた新規事業を狙って収集。各事業に「適合度」（高・中・低）を付けた。"
               "IDC 収録基準（有料実績・A/B）の厳密な判定はしていない。"),
    ("適合度", "高＝お手本と同じタイプと本文から言える／中＝新しい事業だが仕組みの新しさが弱い・発表段階・続報／低＝新商品・機能追加など。"
             "⑦最終整形には高・中のうち、必須項目（組織名・URL・概要・資産・顧客・課題・価値・機能・独自性・trafic）がすべて埋まったものだけを載せる。"),
    ("情報源", "TDnet（適時開示・全上場企業）＋ PR TIMES（上場企業と名前が一致した企業アカウントの RSS）。"
             "企業サイトのみの発表、別名の子会社アカウントは取りこぼす可能性がある。"),
    ("処理の流れ", "①全リリース収集（プログラム）→ ②ルールで決算・人事等を除外 → ③AI 一次選別（Haiku） → "
                "④AI 情報整理（Sonnet・本文を読んで項目を抽出） → ⑤この Excel に出力"),
    ("費用", "0 円（Claude Code のサブスク内で実行。API 課金なし）"),
    ("注意", "AI が本文から抜き出した内容。使う前に出典 URL で確認すること。本文にない項目は空欄。"),
]
sheet(ws, ["項目", "内容"], premise, {1: 18, 2: 120})

ws = wb.create_sheet("①サマリー")
cat, stg, paid = Counter(r.get("category") for r in got), Counter(r.get("stage") for r in got), Counter(r.get("paid") for r in got)
summary = [
    ("対象期間", f"{start}〜{end}"),
    ("収集リリース数", f"{len(rel)}（TDnet {sum(r['source']=='TDnet' for r in rel)} / PR TIMES {sum(r['source']=='PR TIMES' for r in rel)}）"),
    ("PR TIMES で確認した企業アカウント数", relj.get("n_prtimes_feeds", "")),
    ("ルール除外（決算・人事等）", pre.get("dropped_by_rule", "")),
    ("AI 一次選別の候補", sum(1 for r in screen.values() if r.get("screen_label") != "対象外")),
    ("収集した事業（統合後）", len(got)),
    ("　適合度", " / ".join(f"{k} {sum(r.get('fit') == k for r in got)}" for k in ("高", "中", "低"))),
    ("　分類別", " / ".join(f"{k} {v}" for k, v in cat.most_common())),
    ("　段階別", " / ".join(f"{k} {v}" for k, v in stg.most_common())),
    ("　有料かどうか", " / ".join(f"{k} {v}" for k, v in paid.most_common())),
    ("本文確認後に対象外", len(dropped)),
    ("⑦最終整形に出力（高・中で項目がすべて埋まったもの）", len(fin)),
    ("　高・中だが項目の穴で⑦に出さなかった", sum(1 for r in got if r.get("fit") in ("高", "中") and missing(r))),
]
sheet(ws, ["項目", "値"], summary, {1: 36, 2: 90})

HDR2 = ["適合度", "⑦出力", "空欄の項目", "適合の理由", "分類", "段階", "コード", "事業主体", "親会社", "区分", "事業・サービス名", "概要", "提供開始", "有料", "料金",
        "trafic（実績値）", "IDC基準の手がかり", "顧客", "課題", "提供価値", "活用資産", "出典"]


def row(r):
    f = r.get("final") or {}
    src = "\n".join(f"{s.get('title','')} ({s.get('published','')}) {s.get('url','')}" for s in r.get("sources", []))
    ms = missing(r)
    out7 = "○" if r.get("fit") in ("高", "中") and not ms else "—"
    return [r.get("fit"), out7, "、".join(ms), r.get("fit_reason"), r.get("category"), r.get("stage"), r.get("company_code"), r.get("entity"), r.get("parent"), r.get("entity_type"),
            r.get("business_name"), f.get("summary"), r.get("launch_date"), r.get("paid"), r.get("price"), f.get("trafic") or r.get("numbers"),
            r.get("hints"), f.get("customer"), f.get("problem"), f.get("value"), f.get("assets"), src]


W = {i: 28 for i in range(1, 23)}; W.update({1: 8, 2: 7, 3: 22, 4: 36, 5: 14, 6: 12, 7: 7, 10: 9, 13: 12, 14: 14, 12: 50, 22: 60})
sheet(wb.create_sheet("②収集一覧"), HDR2, [row(r) for r in got], W, "L2")

rows = []
for r in rel:
    s = screen.get(r["id"], {})
    stage = ("ルール除外" if r["id"] not in screen else
             "AI選別で対象外" if s.get("screen_label") == "対象外" else
             "本文確認で対象外" if r["id"] in drop_ids else
             "収集" if r["id"] in done_ids else "候補（未処理）")
    rows.append([r["id"], r["source"], r["code"], r["company"], r["date"], r["title"], stage,
                 drop_ids.get(r["id"]) or s.get("screen_reason", ""), r["url"]])
sheet(wb.create_sheet("⑤全リリース"), ["ID", "情報源", "コード", "企業名", "日時", "タイトル", "処理結果", "理由", "URL"], rows,
      {1: 9, 2: 9, 3: 7, 4: 22, 5: 16, 6: 70, 7: 14, 8: 36, 9: 50}, "F2")

FINAL_COLS = ["master_id", "organization_name", "url", "location", "summary", "funding_date", "funding_round",
              "funding_amount", "investors", "business_model", "industry", "trend", "service_model", "target1_gender",
              "target1_age", "target2_gender", "target2_age", "target1_industry", "target1_department",
              "target2_industry", "target2_department", "skills", "assets", "description", "customer", "problem",
              "value", "features", "uniqueness", "trafic"]
wide = ("summary", "assets", "customer", "problem", "value", "features", "uniqueness", "trafic")
sheet(wb.create_sheet("⑦最終整形"), FINAL_COLS, [[(r.get("final") or {}).get(k, "") for k in FINAL_COLS] for r in fin],
      {i: (60 if k in wide else 16) for i, k in enumerate(FINAL_COLS, 1)}, "C2")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
wb.save(OUT)
print(OUT, {"releases": len(rel), "collected": len(got), "dropped_after_read": len(dropped)})
