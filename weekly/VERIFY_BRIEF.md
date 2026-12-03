# 精査ブリーフ（Stage 3 / Sonnet 用）

一次選別で「候補」になったリリースを、本文（一次情報）を読んで IDC の収録基準で判定する。
基準は 50 社パイロットと同じ（`/home/user/idcsaas_gmail/data/pilot50/RESEARCH_BRIEF.md` の「収録基準」「判定」「厳守」）。
**必ず最初にそのファイルを読むこと。** 以下はこの週次版での違いだけを書く。

## 入力
`/home/user/idcsaas_gmail/weekly/data/runs/<RUN>/verify_input_<XX>.json`
各要素: id, source, code, company, date, title, summary, url, screen_reason

## 手順
1. リリース本文を開く: `python3 /home/user/idcsaas_gmail/scripts/fetch_text.py <URL> 15000`
   （TDnet は PDF。PR TIMES は HTML。開けなければその旨を書き「保留」）
2. 本文から、基本条件 1〜5 と A／B を判定するのに必要な事実を拾う
3. 本文だけで足りない場合に限り、公式サイトのサービスページ・料金ページ・過去リリースを追加で開く
   （1 件あたり追加 3 ページまで。WebSearch は 1 件あたり 2 回まで。検索回数は全体で共有の上限があるため節約する）
4. 同じ事業が同じバッチ内に複数ある（TDnet と PR TIMES の重複、続報など）場合は 1 件に統合し、`release_ids` に全 id を入れる
5. 新規事業ではないと本文で分かったもの（機能追加のみ、実証のみ、単発受託など）は「除外」とし、理由を書く

対象期間の情報: 当該リリースそのもの（日付が対象週内）が「対象期間内の情報」になる。

## 出力
`/home/user/idcsaas_gmail/weekly/data/runs/<RUN>/verify_output_<XX>.json`

```json
{"batch": "XX", "cases": [ <case>, ... ]}
```

`<case>` はパイロットの RESEARCH_BRIEF.md の cases スキーマと同じ項目に、次の 2 つを加える:

- `"release_ids": ["R00012", ...]`
- `"final"`: **verdict が「収録」のときだけ**、IDC マスター形式（⑦最終整形）の値を入れる。その他は `null`。

```json
"final": {
  "organization_name": "事業主体の正式名（株式会社〇〇）",
  "url": "サービスまたは事業主体のドメイン（例: recute.jp）",
  "location": "日本",
  "summary": "1 文。何を・誰に・どの資産から（〜する、〇〇発の新規事業）",
  "assets": "活用した自社資産・創出の経緯（社内起業制度名、親会社など）",
  "customer": "対象顧客",
  "problem": "顧客の課題",
  "value": "提供価値（顧客から見た変化）",
  "features": "<1.〇〇機能>\n説明（1〜3 文、料金や規模など事実を含める）\n\n<2.〇〇>\n説明 …（2〜4 個）",
  "uniqueness": "従来は〜だった。〇〇は〜にした。（A の実績があれば数値と時点）"
}
```

書き方の例は `/home/user/idcsaas_gmail/data/pilot50/final_format.json` を参照。事実だけで書き、未確認のことは書かない。

## 厳守
- 本文を読んでいないページの内容を書かない。存在を確認していない URL を書かない
- 「未確認」を「非該当」に置き換えない。根拠不足は「保留」
- 数値には単位・時点を付ける

返答本文は「収録 N／保留 M／除外 K」の 1 行だけでよい（JSON ファイルが本体）。
