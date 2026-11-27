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

# ⓪ premises (first sheet)
pre = wb.create_sheet("⓪前提", 0)
SEC = PatternFill("solid", fgColor="1F4E78")
P = [
 ("■ この調査について", None),
 ("目的", "新規事業開発支援SaaS「IDEATION Cloud（IDC）」のデータベースに、利用者の新規事業検討の参考になる「国内の既存企業が生み出し、事業として成り立っている新規事業」の事例を集める"),
 ("知りたいこと", "どんな自社資産（技術・設備・データ・顧客網など）や仕組みを使い、誰にどんな新しい価値を提供しているか"),
 ("方針", "件数を増やすために基準を緩めない。根拠（一次情報の本文）を確認できたものだけを「収録」にする"),
 ("■ 調査の範囲", None),
 ("対象企業", "国内の上場企業とその子会社・スピンアウト企業（企業グループ単位で集計）。大学・研究機関発の研究テーマ、助成金の採択だけの案件は対象外"),
 ("対象期間", "2026年1月1日〜2026年11月27日（調査実行日）に公開・更新された情報。事業の開始は2025年以前でもよいが、2026年の情報で実績か独自性を確認できることが条件"),
 ("企業リストの出典", "日本取引所グループ（JPX）「東証上場銘柄一覧」2026年10月末版。内国株式 3,693社（プライム1,553／スタンダード1,550／グロース590）"),
 ("今回の試行の範囲", f"上記のうち50社（33業種中18業種の大型・中型株）。新規事業の情報発信が多そうな企業を優先して選んだため、無作為抽出ではない。残り{meta['universe_n'] - len(companies):,}社は未調査"),
 ("既存DBとの重複確認", "今回は実施していない（ご指示による）"),
 ("■ 収録の判定基準（3ステップ）", None),
 ("ステップ1：基本条件（5つすべて必須）", "①既存企業が自ら生み出した事業である（自社開発・社内起業・技術の事業化など）\n②対象顧客・課題・提供内容が具体的に分かる\n③正式にお金をもらって提供している（料金・販売開始・有料契約で確認。「提供開始」だけでは不可、実証実験は不可）\n④複数の顧客・地域に同じ形で展開できる仕組みがある（将来計画だけでは不可）\n⑤従来のやり方と比べて何を変え、顧客にどんな効果があるかを説明できる"),
 ("ステップ2-A：成功の実績", "その事業単体の数字で、次のどれかを確認できること\n・売上が伸びている（同じ範囲・期間で比較）\n・有料の顧客数／契約数が増えている（同じ定義の2時点で比較）\n・契約更新や追加注文がある\n・事業単体で黒字化している\n※会社全体の業績、無料利用を含む利用者数・導入数は「参考実績」扱い"),
 ("ステップ2-B：仕組みの独自性", "次のどれかで、従来との違いと顧客への効果を根拠付きで説明できること\n・自社資産の転用：既存の技術・設備・データなどを別の用途や業界に使う\n・利用障壁の解消：費用・設備・専門知識・場所の壁を取り除く\n・収益モデルの変更：誰が・何に・どう払うかを変える（例：売り切り→継続課金）\n・取引構造の変更：分断されていた供給側と需要側をつなぐ\n※「AI活用」「業界初」「受賞」「提携」だけでは該当しない"),
 ("ステップ3：収録の条件", "基本条件5つをすべて満たし、さらにAかBの少なくとも一方を満たすもの（A・B両方を満たすものを優先）"),
 ("対象外となるもの", "実証段階（有償実証含む）／会社を作っただけ／販売予定だけ／社内の業務改善だけ／1社向けの個別対応・単発受託／他社製品の再販／買収・出資先の事業の紹介／単なるアプリ化・AI導入・機能追加"),
 ("■ 判定区分", None),
 ("収録", "基本条件5つ＋A・Bのいずれかを一次情報で確認できたもの → ③収録事例一覧"),
 ("保留", "判定に必要な根拠が足りないもの（料金が見つからない、2026年の情報がない、サイトが読めない等）。「基準を満たさない」と確定したわけではない → ④保留・除外事例一覧"),
 ("除外", "基準を満たさないことを確認できたもの（実証段階、機能追加、無料提供など） → ④保留・除外事例一覧"),
 ("■ 各シートの見方", None),
 ("①調査サマリー", "調査全体の結果（件数・内訳・主な保留理由・制約）を1枚で確認"),
 ("②企業別の調査状況", "50社それぞれの調査状況・確認した範囲・候補数・残る確認事項。次回はここから再開"),
 ("③収録事例一覧", "収録した事例（1事業1行）。A・B両方を満たすものを上に並べている。いちばん参考になるのはこのシート"),
 ("④保留・除外事例一覧", "収録に至らなかった候補と、その理由・追加で確認すべきこと"),
 ("⑤調査・収集の実績", "件数・内容の充実度・コスト・時間の検証結果（計算式付き）"),
 ("⑥継続調査の引き継ぎ", "残りの範囲と、次に調べる順序の提案"),
 ("■ 表の中の表記", None),
 ("該当／参考実績あり／未確認／非該当", "該当＝基準を満たす根拠を確認／参考実績あり＝数字はあるがAの条件（事業単体・有料・比較可能）を満たさない／未確認＝情報が見つからない（「実績なし」という意味ではない）／非該当＝基準に合わないことを確認"),
 ("［1］［2］…", "根拠URLの番号。各事実の後ろの番号が、どの出典で裏付けたかを示す"),
 ("2026対象／補足", "2026対象＝対象期間内（2026年）の情報。補足＝2025年以前や日付不明の資料で、補足的に参照したもの"),
 ("【本文未確認】", "ページ本文を開けず、検索結果の要約などしか見られなかった出典（この出典だけで収録はしていない）"),
 ("■ ご注意", None),
 ("事実と評価", "「確認できた事実」と、調査者による評価・推論（例：独自性の判断理由）は分けて記載している"),
 ("今回の制約", "検索回数の上限（200回）に早い段階で達したこと、一部企業サイトが自動取得を拒否したことから、50社中48社が「一部調査」。保留が多いのは基準を厳格に適用した結果で、追加確認で収録に上がる候補を含む"),
 ("費用・時間", "実費は0円（有料データベース不使用）。Claude利用量の金額換算は計測不可。所要時間は約18分（10並列）"),
]
for k, v in P:
    pre.append([k, v or ""])
    r = pre.max_row
    if v is None:
        for c in pre[r]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = SEC
    else:
        pre.cell(r, 1).font = Font(bold=True)
        for c in pre[r]: c.alignment = Alignment(wrap_text=True, vertical="top")
pre.column_dimensions["A"].width = 34
pre.column_dimensions["B"].width = 110
pre.insert_rows(1)
pre["A1"] = "前提（この調査の目的・範囲・判定基準・シートの見方）"
pre["A1"].font = Font(bold=True, size=14)
wb.active = 0

# ⑦ final format (IDC master import layout)
FINAL_COLS = ["master_id","organization_name","url","location","summary","funding_date","funding_round","funding_amount","investors","business_model","industry","trend","service_model","target1_gender","target1_age","target2_gender","target2_age","target1_industry","target1_department","target2_industry","target2_department","skills","assets","description","customer","problem","value","features","uniqueness"]
fin = json.load(open(os.path.join(BASE, "final_format.json"), encoding="utf-8"))
ws7 = wb.create_sheet("⑦最終整形")
ws7.append(FINAL_COLS)
for r in fin:
    ws7.append([r.get(c, "") for c in FINAL_COLS])
for cell in ws7[1]:
    cell.font = Font(bold=True); cell.fill = HDR
for row in ws7.iter_rows(min_row=2):
    for cell in row: cell.alignment = Alignment(wrap_text=True, vertical="top")
for i, c in enumerate(FINAL_COLS, 1):
    ws7.column_dimensions[get_column_letter(i)].width = 60 if c in ("summary","assets","customer","problem","value","features","uniqueness") else 16
ws7.freeze_panes = "C2"

os.makedirs(os.path.dirname(OUT), exist_ok=True)
wb.save(OUT)
print(OUT, "cases", len(cases), "acc", len(acc), "hold", len(hold), "excl", len(excl), "A/B/AB", a_only, b_only, ab)
