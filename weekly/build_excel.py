"""Stage 4: compile a weekly run into an Excel workbook (IDC format).

Usage: python3 weekly/build_excel.py --run 2026-11-23_2026-11-29
Output: weekly/output/新規事業_週次_<run>.xlsx
Sheets: ⓪前提 / ①サマリー / ③収録 / ④保留・除外 / ⑤全リリース / ⑦最終整形
"""
import os, sys, glob
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from common import load_json, DATA, ROOT

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
run = args["--run"]
run_dir = os.path.join(DATA, "runs", run)
OUT = os.path.join(ROOT, "output", f"新規事業_週次_{run}.xlsx")
HDR = PatternFill("solid", fgColor="DDEBF7")

relj = load_json(os.path.join(run_dir, "releases.json"), {})
rel = relj.get("releases", [])
pre = load_json(os.path.join(run_dir, "prefilter_stats.json"), {})
screen = {r["id"]: r for r in load_json(os.path.join(run_dir, "screen_result.json"), [])}
cases = []
for p in sorted(glob.glob(os.path.join(run_dir, "verify_output_*.json"))):
    cases += load_json(p, {}).get("cases", [])
verified_ids = {i for c in cases for i in c.get("release_ids", [])}

# dedupe across batches: same company + business name
seen, uniq = set(), []
order = {"収録": 0, "保留": 1, "除外": 2}
for c in sorted(cases, key=lambda c: order.get(c.get("verdict"), 3)):
    key = (c.get("company_code"), (c.get("business_name") or "").replace(" ", ""))
    if key in seen:
        continue
    seen.add(key); uniq.append(c)
acc = [c for c in uniq if c.get("verdict") == "収録"]
other = [c for c in uniq if c.get("verdict") != "収録"]


def j(c, *ks):
    for k in ks:
        c = (c or {}).get(k, "") if isinstance(c, dict) else ""
    return c or ""


def srcs(c):
    return "\n".join(f"[{s.get('id')}] {s.get('title','')} ({s.get('published','')}) {s.get('url','')}"
                     for s in c.get("sources", []))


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


wb = Workbook()
ws = wb.active; ws.title = "⓪前提"
start, end = relj.get("period", ["", ""])
premise = [
    ("この表は何か", f"{start}〜{end} の 1 週間に、国内上場企業（約3,700社）とその子会社が出したリリースから、"
                    "IDC の基準を満たす「企業発の新規事業」を抽出したもの。"),
    ("情報源", "TDnet（適時開示・全上場企業）＋ PR TIMES（上場企業と名前が一致した企業アカウントの RSS）。"
             "企業サイトのみで発表したリリース、別名の子会社アカウントは取りこぼす可能性がある。"),
    ("処理の流れ", "①全リリース収集（プログラム）→ ②ルールで決算・人事等を除外 → ③AI 一次選別（Haiku・タイトル判断） → "
                "④AI 精査（Sonnet・本文を読んで基準判定） → ⑤この Excel に出力"),
    ("収録基準", "基本条件 5 つ（既存企業が創出／商品・サービスが具体的／正式な有料提供／複数顧客へ展開可能／他社の参考になる工夫）を"
               "すべて満たし、A（事業単体の成功実績）または B（仕組みの独自性）を一次情報で確認できたもの。"),
    ("判定の意味", "収録＝基準を満たすと確認／保留＝根拠が足りず判断できない（非該当とは限らない）／除外＝基準外と確認"),
    ("費用", "0 円（Claude Code のサブスク内で実行。API 課金なし）"),
    ("注意", "AI が作成。収録・保留の判断は出典 URL で確認してから使うこと。"),
]
sheet(ws, ["項目", "内容"], premise, {1: 18, 2: 120})

ws = wb.create_sheet("①サマリー")
n_screen = len(screen)
n_cand = sum(1 for r in screen.values() if r.get("screen_label") != "対象外")
summary = [
    ("対象期間", f"{start}〜{end}"),
    ("収集リリース数", f"{len(rel)}（TDnet {sum(r['source']=='TDnet' for r in rel)} / PR TIMES {sum(r['source']=='PR TIMES' for r in rel)}）"),
    ("PR TIMES で確認した企業アカウント数", relj.get("n_prtimes_feeds", "")),
    ("ルール除外（決算・人事等）", pre.get("dropped_by_rule", "")),
    ("AI 一次選別の対象 → 候補", f"{n_screen} → {n_cand}"),
    ("AI 精査した事例数（統合後）", len(uniq)),
    ("収録", len(acc)),
    ("　うち A 該当 / B 該当", f"{sum(j(c,'A','judgement')=='該当' for c in acc)} / {sum(j(c,'B','judgement')=='該当' for c in acc)}"),
    ("保留", sum(c.get('verdict') == '保留' for c in uniq)),
    ("除外", sum(c.get('verdict') == '除外' for c in uniq)),
]
sheet(ws, ["項目", "値"], summary, {1: 36, 2: 60})

CASE_HDR = ["判定", "コード", "事業主体", "親会社", "区分", "事業名", "提供開始", "顧客・課題", "提供価値", "収益モデル",
            "活用資産", "有料の根拠", "展開性", "工夫", "A 判定", "A 根拠", "B 判定", "B 根拠", "理由", "要確認", "出典"]


def case_row(c):
    return [c.get("verdict"), c.get("company_code"), c.get("entity"), c.get("parent"), c.get("entity_type"),
            c.get("business_name"), c.get("launch_date"), c.get("target_customer_problem"), c.get("offering_value"),
            c.get("revenue_model"), c.get("origin_assets"), c.get("paid_evidence"), c.get("scalability"),
            c.get("ingenuity"), j(c, "A", "judgement"), f"{j(c,'A','viewpoint')} {j(c,'A','evidence')}".strip(),
            j(c, "B", "judgement"),
            f"{j(c,'B','viewpoint')}: 比較={j(c,'B','comparison')} / 違い={j(c,'B','difference')} / 効果={j(c,'B','effect')}",
            c.get("reason"), c.get("todo"), srcs(c)]


W = {i: 30 for i in range(1, 22)}; W.update({1: 8, 2: 8, 5: 10, 7: 14, 15: 10, 17: 10, 21: 60})
sheet(wb.create_sheet("③収録"), CASE_HDR, [case_row(c) for c in acc], W, "G2")
sheet(wb.create_sheet("④保留・除外"), CASE_HDR, [case_row(c) for c in other], W, "G2")

rows = []
for r in rel:
    s = screen.get(r["id"], {})
    stage = ("ルール除外" if r["id"] not in screen else
             "AI選別で対象外" if s.get("screen_label") == "対象外" else
             "精査済み" if r["id"] in verified_ids else "候補（未精査）")
    rows.append([r["id"], r["source"], r["code"], r["company"], r["date"], r["title"], stage, s.get("screen_reason", ""), r["url"]])
sheet(wb.create_sheet("⑤全リリース"), ["ID", "情報源", "コード", "企業名", "日時", "タイトル", "処理結果", "選別理由", "URL"], rows,
      {1: 9, 2: 9, 3: 7, 4: 22, 5: 16, 6: 70, 7: 14, 8: 36, 9: 50}, "F2")

FINAL_COLS = ["master_id", "organization_name", "url", "location", "summary", "funding_date", "funding_round",
              "funding_amount", "investors", "business_model", "industry", "trend", "service_model", "target1_gender",
              "target1_age", "target2_gender", "target2_age", "target1_industry", "target1_department",
              "target2_industry", "target2_department", "skills", "assets", "description", "customer", "problem",
              "value", "features", "uniqueness"]
wide = ("summary", "assets", "customer", "problem", "value", "features", "uniqueness")
sheet(wb.create_sheet("⑦最終整形"), FINAL_COLS, [[(c.get("final") or {}).get(k, "") for k in FINAL_COLS] for c in acc],
      {i: (60 if k in wide else 16) for i, k in enumerate(FINAL_COLS, 1)}, "C2")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
wb.save(OUT)
print(OUT, {"releases": len(rel), "cases": len(uniq), "収録": len(acc)})
