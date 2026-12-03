# 情報整理ブリーフ（Stage 3 / Sonnet 用・広く収集モード）

一次選別で「候補」になったリリースの本文を読み、事業の情報を整理する。厳密な合否判定（IDC 収録基準）はしないが、
**お手本の事例にどれだけ近いか**（`fit`）を付ける。お手本は `/home/user/idcsaas_gmail/data/pilot50/final_format.json`（13件）と
`/home/user/idcsaas_gmail/weekly/SCREEN_BRIEF.md` の「拾いたい事例」「共通点」。必ず両方読むこと。

## 入力
`/home/user/idcsaas_gmail/weekly/data/runs/<RUN>/verify_input_<XX>.json`
各要素: id, source, code, company, date, title, summary, url, screen_reason

## 手順
1. 本文を開く: `python3 /home/user/idcsaas_gmail/scripts/fetch_text.py <URL> 15000`（開けなければ title/summary だけで書き、`note` にその旨）
2. 本文から事業の情報を抜き出す
   - `fit` が高・中になりそうなものは、`final` の全項目（とくに url・trafic・value）を埋めるために、
     公式のサービスページや同社の過去リリースを **1件あたり3ページまで** fetch_text.py で追加で開いてよい。WebSearch は1件あたり1回まで
   - `fit` が低のものは追加ページを開かない
3. **事業主体が入力の上場企業（code）のグループ会社か確認する**。社名が似ているだけの別会社（例: 未上場の同名企業）だった場合は
   `"collect": false` とし、note に「上場企業◯◯とは別会社」と書く（PR TIMES の企業対応は社名一致で作っているため、別会社が混ざることがある）
4. 同じ事業が同じバッチ内に複数あれば 1 件に統合し、`release_ids` に全 id を入れる
5. `fit` を付ける
   - **高**: お手本と同じタイプ。自社資産の別用途転用、または売り方・課金・取引の仕組みの変更が本文から具体的に言え、サービスとして提供（予定）
   - **中**: 新しい事業・サービスだが、仕組みの新しさが本文だけでは弱い／まだ発表段階／既存の新規事業の続報
   - **低**: 新商品・機能追加・研究開発・提携発表のみなど、お手本のタイプではない
6. `fit` が低のものも `"collect": true` で残す（Excel で絞り込む）。新しい事業・サービス・商品と明らかに無関係な場合だけ `"collect": false`

## 出力
`/home/user/idcsaas_gmail/weekly/data/runs/<RUN>/collect_output_<XX>.json`

```json
{"batch": "XX", "records": [
 {
  "release_ids": ["R00012"],
  "collect": true,
  "fit": "高|中|低",
  "fit_reason": "お手本との共通点・違い（60字以内）",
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
    "features": "<1.〇〇機能>\n説明\n\n<2.〇〇>\n説明", "uniqueness": "",
    "trafic": "売上・ユーザー数・会員数・導入社数・拠点数・利用回数・DL数などの実績値を時点付きで（例: 会員数33万人超（2026年4月時点）、提携施設475施設（2026年4月時点））"
  },
  "sources": [{"id": 1, "url": "", "title": "", "published": "YYYY-MM-DD", "body_read": true}]
 }
]}
```

`final` は IDC マスター形式（⑦最終整形）の値。**全レコードで埋める**（本文に情報がない項目は空欄。推測で埋めない）。
⑦には **organization_name・url・location・summary・assets・customer・problem・value・features・uniqueness・trafic が1つでも空のレコードは出力されない**。
高・中のものは追加ページで埋める努力をすること。trafic は**その事業そのもの**の実績値のみ（親会社全体・提携先プラットフォーム全体・掲載データ件数・無料会員を含む数は、その旨を明記した場合のみ可）。目標・計画値・市場規模は不可。
実績値が公表されていない場合は空欄にせず「非公表（提供開始直後）」「非公表（導入社数の記載なし）」のように理由付きで書く。
書き方の例は `/home/user/idcsaas_gmail/data/pilot50/final_format.json`。features は 2〜4 個。uniqueness は「従来は〜。〇〇は〜にした。」の形で、本文から言える範囲で。

## 厳守
- 本文に書かれていないことを書かない。存在を確認していない URL を書かない
- 数値には単位・時点を付ける

返答本文は「収集 N 件／対象外 M 件」の 1 行だけでよい。
