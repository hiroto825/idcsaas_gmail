# 情報整理ブリーフ（Stage 3 / Sonnet 用・広く収集モード）

一次選別で「候補」になったリリースの本文を読み、**合否を判定せずに**事業の情報を整理する。
後で人が IDC の収録基準（`/home/user/idcsaas_gmail/data/pilot50/RESEARCH_BRIEF.md`）で判断するための材料を作るのが目的。

## 入力
`/home/user/idcsaas_gmail/weekly/data/runs/<RUN>/verify_input_<XX>.json`
各要素: id, source, code, company, date, title, summary, url, screen_reason

## 手順
1. 本文を開く: `python3 /home/user/idcsaas_gmail/scripts/fetch_text.py <URL> 15000`（開けなければ title/summary だけで書き、`note` にその旨）
2. 本文から事業の情報を抜き出す。追加ページ・検索はしない（速さ優先）
3. 同じ事業が同じバッチ内に複数あれば 1 件に統合し、`release_ids` に全 id を入れる
4. 本文を読んだ結果、新しい事業・サービス・商品と**明らかに無関係**だった場合だけ `"collect": false`（理由を `note` に）。それ以外はすべて `"collect": true`

## 出力
`/home/user/idcsaas_gmail/weekly/data/runs/<RUN>/collect_output_<XX>.json`

```json
{"batch": "XX", "records": [
 {
  "release_ids": ["R00012"],
  "collect": true,
  "company_code": "1234",
  "entity": "事業主体の企業名（子会社ならその名前）",
  "parent": "上場親会社名（コード）",
  "entity_type": "自社|子会社|関連会社|スピンアウト|共同",
  "business_name": "事業・サービス・商品名",
  "category": "新サービス|新商品|新規事業・新会社|実証・PoC|提携・共同開発|実績・続報|機能追加・リニューアル|その他",
  "stage": "提供中|提供開始予定|実証中|開発中|発表のみ",
  "launch_date": "提供開始（予定）日。不明は空欄",
  "paid": "有料（料金あり）|有料（料金非公表）|無料|不明",
  "price": "料金の記載（本文どおり）",
  "numbers": "導入社数・契約数・売上などの数値と時点（あれば）",
  "hints": "IDC基準の手がかりメモ（例: 自社の〇〇技術を別業界へ転用＝B候補／有料根拠なし）。判定はしない",
  "note": "",
  "final": {
    "organization_name": "", "url": "", "location": "日本",
    "summary": "", "assets": "", "customer": "", "problem": "", "value": "",
    "features": "<1.〇〇機能>\n説明\n\n<2.〇〇>\n説明", "uniqueness": ""
  },
  "sources": [{"id": 1, "url": "", "title": "", "published": "YYYY-MM-DD", "body_read": true}]
 }
]}
```

`final` は IDC マスター形式（⑦最終整形）の値。**全レコードで埋める**（本文に情報がない項目は空欄。推測で埋めない）。
書き方の例は `/home/user/idcsaas_gmail/data/pilot50/final_format.json`。features は 2〜4 個。uniqueness は「従来は〜。〇〇は〜にした。」の形で、本文から言える範囲で。

## 厳守
- 本文に書かれていないことを書かない。存在を確認していない URL を書かない
- 数値には単位・時点を付ける

返答本文は「収集 N 件／対象外 M 件」の 1 行だけでよい。
