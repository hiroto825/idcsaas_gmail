# 骨子生成ブリーフ（Stage 3c / Sonnet 用）

適合度 高・中の事業について、`/home/user/idcsaas_gmail/weekly/SKELETON_PROMPT.md` のルールで骨子を作り直す。
⑦最終整形の summary・customer・problem・value・uniqueness・features はこの結果で上書きされる。

## 最初に読むもの
1. `/home/user/idcsaas_gmail/weekly/SKELETON_PROMPT.md`（STEP 1〜5・各項目のルール・禁止事項。これが本体）
2. 入力 `/home/user/idcsaas_gmail/weekly/data/runs/<RUN>/skeleton_input_<XX>.json`（約12件）

入力の各要素がプロンプト末尾の表の1行にあたる（事業主体・上場親会社・事業・サービス名・URL・発表日・発表リリースURL・国籍・サービス概要）。

## 手順（1件ずつ）
1. 発表リリースURLと公式ページを `python3 /home/user/idcsaas_gmail/scripts/fetch_text.py <URL> 15000` で開く（1件あたり4ページまで。WebSearch は使わない）
2. SKELETON_PROMPT.md の STEP 2〜5 に従って骨子を作る。入力のサービス概要は言い換えず、本文から作り直す
3. 同名の別会社・グループ外と分かった場合、または事業を特定できない場合はパターンB

## 出力
`/home/user/idcsaas_gmail/weekly/data/runs/<RUN>/skeleton_output_<XX>.json`（入力の全 key を含む JSON 配列）

```json
[
 {"key": "R06394", "pattern": "A",
  "company": "会社名（事業主体が親会社と異なる場合は 事業主体名（上場親会社名））",
  "summary": "70〜100字・体言止め・句点なし",
  "customer": "", "problem": "xxxを実現したいが、xxxのため、xxxが困難である",
  "value": "", "uniqueness": "250〜350字。最後は「このサービスのKSF（成功要因）は…」",
  "features": [{"name": "〇〇機能", "text": "100〜150字"}],
  "url": "開いて確認できた公式ページ（入力URLより適切なものが見つかった場合だけ。なければ空）",
  "sources": ["参照したURL"]},
 {"key": "R00000", "pattern": "B", "reason": "特定できなかった理由（1〜2文）", "need": "追加で必要な情報"}
]
```

## 書いた後
`cd /home/user/idcsaas_gmail/weekly && python3 skeleton.py --run <RUN> --check <XX>` で文字数・形式を確認し、NG が 0 になるまで直す
（文字数は Python の len で数える。features は機能ごとに 100〜150 字）。

返答は「A N 件／B M 件」と、B の key と理由だけでよい。
