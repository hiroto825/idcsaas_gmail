#!/usr/bin/env python3
"""Compile pilot50 batch JSONs into the IDC research workbook (6 sheets)."""
import json, glob, os, sys
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

BASE = os.path.join(os.path.dirname(__file__), "..", "data", "pilot50")
OUT = os.path.join(os.path.dirname(__file__), "..", "output", "pilot50_new_business_2026.xlsx")
meta = json.load(open(os.path.join(BASE, "meta.json"), encoding="utf-8"))
companies = json.load(open(os.path.join(BASE, "companies.json"), encoding="utf-8"))

comp_status, cases = {}, []
for f in sorted(glob.glob(os.path.join(BASE, "raw", "batch_*.json"))):
    d = json.load(open(f, encoding="utf-8"))
    for c in d.get("companies", []):
        comp_status[str(c.get("code"))] = c
    for k in d.get("cases", []):
        k["_batch"] = d.get("batch")
        cases.append(k)

def fmt_sources(srcs, only=None):
    out = []
    for s in srcs or []:
        tag = "2026対象" if s.get("in_period_2026") else "補足(期間外/日付不明)"
        read = "" if s.get("body_read", True) else "【本文未確認】"
        out.append(f"[{s.get('id')}] {s.get('url')} （{s.get('published','不明')}／{tag}）{read} {s.get('supports','')}")
    return "\n".join(out)

def j(x, *keys):
    for k in keys:
        x = (x or {}).get(k) if isinstance(x, dict) else None
    return x or ""

def ab_text(a, kind):
    if kind == "A":
        return f"{j(a,'judgement')}｜{j(a,'viewpoint')}｜{j(a,'evidence')}｜対象期間: {j(a,'period')}"
    return f"{j(a,'judgement')}｜{j(a,'viewpoint')}｜比較対象: {j(a,'comparison')}｜違い: {j(a,'difference')}｜効果: {j(a,'effect')}"

acc = [c for c in cases if c.get("verdict") == "収録"]
hold = [c for c in cases if c.get("verdict") == "保留"]
excl = [c for c in cases if c.get("verdict") == "除外"]
def isA(c): return j(c, "A", "judgement") == "該当"
def isB(c): return j(c, "B", "judgement") == "該当"
a_only = sum(1 for c in acc if isA(c) and not isB(c))
b_only = sum(1 for c in acc if isB(c) and not isA(c))
ab = sum(1 for c in acc if isA(c) and isB(c))

wb = Workbook()
HDR = PatternFill("solid", fgColor="DDEBF7")
def sheet(ws, header, rows, widths=None):
    ws.append(header)
    for r in rows: ws.append(r)
    for cell in ws[1]:
        cell.font = Font(bold=True); cell.fill = HDR
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    for row in ws.iter_rows(min_row=2):
        for cell in row: cell.alignment = Alignment(wrap_text=True, vertical="top")
    for i, _ in enumerate(header, 1):
        ws.column_dimensions[get_column_letter(i)].width = (widths or {}).get(i, 28)
    ws.freeze_panes = "B2"

# ① summary
ws = wb.active; ws.title = "①調査サマリー"
n_done = sum(1 for c in companies if comp_status.get(c["code"], {}).get("status") == "調査済み")
n_part = sum(1 for c in companies if comp_status.get(c["code"], {}).get("status") == "一部調査")
n_none = len(companies) - n_done - n_part
summary = [
    ("調査実行日", meta["run_date"]),
    ("対象期間", meta["period"]),
    ("対象企業リストの取得元・基準日", meta["list_source"]),
    ("把握した対象企業グループ数（母集団）", meta["universe"]),
    ("今回のパイロット対象", f"{len(companies)}社（選定方法: {meta['selection']}）"),
    ("調査済み／一部調査／未調査（パイロット50社内）", f"{n_done}／{n_part}／{n_none}"),
    ("母集団に対する未調査", f"{meta['universe_n'] - len(companies)}社（パイロット対象外）"),
    ("重複排除後の候補件数", len(cases)),
    ("収録／保留／除外", f"{len(acc)}／{len(hold)}／{len(excl)}"),
    ("収録の内訳 Aのみ／Bのみ／A・B両方", f"{a_only}／{b_only}／{ab}"),
    ("主な保留・除外理由", meta.get("main_reasons", "")),
    ("調査上の制約と残る調査範囲", meta["constraints"]),
    ("既存DBとの重複確認", "未実施（ご指示により対象外）"),
]
sheet(ws, ["項目", "内容"], summary, {1: 36, 2: 110})

# ② company status
rows = []
for c in companies:
    st = comp_status.get(c["code"], {})
    mine = [k for k in cases if str(k.get("company_code")) == c["code"]]
    rows.append([c["no"], c["name"], c["code"], c["sector33"], st.get("official_site", ""),
                 st.get("status", "未調査"), st.get("checked_scope", ""), len(mine),
                 sum(k.get("verdict") == "収録" for k in mine), sum(k.get("verdict") == "保留" for k in mine),
                 sum(k.get("verdict") == "除外" for k in mine), st.get("remaining", "")])
sheet(wb.create_sheet("②企業別の調査状況"),
      ["No.", "上場企業名", "証券コード", "業種", "公式サイト", "調査状況", "確認した範囲", "候補件数", "収録件数", "保留件数", "除外件数", "残る確認事項"],
      rows, {1: 5, 2: 22, 3: 9, 4: 14, 6: 10, 7: 50, 8: 8, 9: 8, 10: 8, 11: 8, 12: 40})

# ③ accepted cases
rows = []
for i, c in enumerate(sorted(acc, key=lambda x: (not (isA(x) and isB(x)), str(x.get("company_code")))), 1):
    rows.append([i, c.get("entity"), c.get("parent"), c.get("entity_type"), c.get("business_name"), c.get("region"),
                 c.get("launch_date"), c.get("target_customer_problem"), c.get("offering_value"), c.get("revenue_model"),
                 c.get("origin_assets"), c.get("paid_evidence"), c.get("scalability"), c.get("ingenuity"),
                 ab_text(c.get("A"), "A"), ab_text(c.get("B"), "B"), c.get("reason"), c.get("current_status"),
                 c.get("service_url"), fmt_sources(c.get("sources")), meta["run_date"]])
sheet(wb.create_sheet("③収録事例一覧"),
      ["No.", "事業主体の企業名", "親会社名・証券コード", "自社／子会社／スピンアウト", "事業名", "国・地域", "提供開始時期",
       "対象顧客・課題", "提供内容・価値", "収益モデル", "従来の事業・活用資産", "有料提供の根拠", "複数顧客・地域への展開性と根拠",
       "参考となる事業上の工夫", "A：成功実績の判定・根拠・対象期間", "B：独自性の判定・比較対象・違い・顧客への効果", "収録理由",
       "現在の提供状況", "サービスURL", "根拠URL・発表日", "確認日"],
      rows, {1: 5, 6: 10, 7: 14, 18: 10, 20: 70, 21: 11})

# ④ hold/exclude
rows = []
for i, c in enumerate(hold + excl, 1):
    rows.append([i, c.get("entity") or c.get("parent"), c.get("business_name"), c.get("verdict"),
                 c.get("facts_confirmed"), c.get("reason"), c.get("todo"), fmt_sources(c.get("sources"))])
sheet(wb.create_sheet("④保留・除外事例一覧"),
      ["No.", "企業名", "事業名・候補名", "判定", "確認できた事実", "保留・除外理由", "追加確認事項", "根拠URL"],
      rows, {1: 5, 4: 8, 5: 50, 6: 45, 7: 35, 8: 70})

# ⑤ metrics
req = ["entity", "business_name", "launch_date", "target_customer_problem", "offering_value", "revenue_model",
       "origin_assets", "paid_evidence", "scalability", "ingenuity", "reason", "service_url"]
def filled(v): return bool(v) and "未確認" not in str(v)
num = sum(filled(c.get(k)) for c in acc for k in req)
den = len(acc) * len(req)
src_all = [s for c in acc for s in c.get("sources", [])]
src_read = sum(1 for s in src_all if s.get("body_read"))
groups_done = n_done + n_part
metrics = [
    ("収集件数", "総収録件数", f"{len(acc)}件"),
    ("収集件数", "調査済み企業グループ当たりの収録件数",
     f"{len(acc)}÷{groups_done}（調査済み＋一部調査）＝{len(acc)/groups_done:.2f}件" if groups_done else "算出不可"),
    ("内容の充実度", "必須項目の充足率（収録事例）",
     f"{num}÷{den}（収録{len(acc)}件×{len(req)}項目、空欄・未確認を不充足）＝{num/den:.1%}" if den else "算出不可"),
    ("内容の充実度", "根拠本文を確認できた割合（収録事例の出典）",
     f"{src_read}÷{len(src_all)}＝{src_read/len(src_all):.1%}" if src_all else "算出不可"),
    ("内容の充実度", "主な不足情報", meta.get("main_gaps", "")),
    ("コスト", "確認できる実費", "0円（有料DB・外部有料サービス不使用）。Claude利用量（プラン利用枠）の消費は計測不可"),
    ("コスト", "収録1件当たりの費用", "計測不可（Claude利用量の金額換算ができないため）"),
    ("時間", "実測できる調査時間", meta.get("elapsed", "")),
    ("時間", "収録1件当たりの作業時間", meta.get("per_case_time", "")),
    ("時間", "注意", "50社パイロットの実測であり、全社調査の実績ではない"),
]
sheet(wb.create_sheet("⑤調査・収集の実績"), ["検証観点", "指標", "結果（分子÷分母・計算方法）"], metrics, {1: 14, 2: 36, 3: 100})

# ⑥ handover
sheet(wb.create_sheet("⑥継続調査の引き継ぎ"), ["項目", "内容"], meta["handover"], {1: 30, 2: 110})

os.makedirs(os.path.dirname(OUT), exist_ok=True)
wb.save(OUT)
print(OUT, "cases", len(cases), "acc", len(acc), "hold", len(hold), "excl", len(excl), "A/B/AB", a_only, b_only, ab)
