# 日次運用（毎日 22:00 JST に自動実行）

前日1日分（JST）の上場企業リリースを調べ、⑦最終整形の行を Google スプレッドシートに追記し、Slack に通知する。
人の確認は挟まない。途中で止めずに最後まで流すこと。

- 追記先: https://docs.google.com/spreadsheets/d/1Ai0K4izJK_C_XPm6hB4mYP0kM5Of4vZ3RobnpHahl9s （シート「収集データ」、A〜AD の30列、1行目は見出し）
- 通知先: Slack のユーザー本人への DM（channel_id = `U05TS3HSRK2`）

## 0. 準備
```bash
cd /home/user/idcsaas_gmail   # リポジトリ直下（パスが違えば読み替える）
git fetch origin claude/friendly-planck-8jfkb8 && git checkout -B daily-work FETCH_HEAD
D=$(TZ=Asia/Tokyo date -d yesterday +%F); RUN=${D}_${D}; echo $RUN
```
以降、ブリーフ内の `/home/user/idcsaas_gmail` は実際のリポジトリパスに読み替える。

## 1. 調査（weekly/README.md の 2. と同じ流れ）
1. `python3 weekly/collect.py --start $D --end $D`（約10分）
2. `python3 weekly/prefilter.py --run $RUN --batch 60`
3. `screen_input_XX.json` ごとに Haiku サブエージェント（README のプロンプトA）。終わったら全バッチの出力があることを確認
4. `python3 weekly/candidates.py --run $RUN --batch 7`
5. `verify_input_XX.json` ごとに Sonnet サブエージェント（プロンプトB、同時8本まで）
6. `python3 weekly/fill_targets.py --run $RUN` で空欄があれば Sonnet 1本（プロンプトC）
7. `python3 weekly/status.py --run $RUN` で抜けがないか確認。抜けたバッチは同じプロンプトで再実行
8. 骨子: `cd weekly && python3 skeleton.py --run $RUN --batch 12` → `skeleton_input_XX.json` ごとに Sonnet サブエージェント:
   ```
   /home/user/idcsaas_gmail/weekly/SKELETON_BRIEF.md を読み、その指示どおりに RUN=<RUN>, XX=<XX> で実行してください（SKELETON_PROMPT.md も必ず全文読むこと）。作業用ファイルはスクラッチパッド配下に置くこと。数値の対応づけに推定が入る場合、その数値は書かないこと。features の文字数合わせで文を足すときは句点が「。。」と重ならないようにすること。
   ```
   全バッチで `python3 skeleton.py --run $RUN --check XX` が NG 0 になることを確認。`grep -l '。。'` で句点の重なりがあれば `。` に直す
- WebSearch はどの工程でも使わない（fetch_text.py だけ）

## 2. シートへ追記
1. Google Sheets の get_values で `収集データ!A1:AD5000` を読み、`values` をそのまま JSON 配列で
   `weekly/data/runs/$RUN/existing.json` に保存（取得結果が空なら `[]`）
2. `cd weekly && python3 sheet_rows.py --run $RUN --existing data/runs/$RUN/existing.json`
   → `data/runs/$RUN/sheet_rows.json`（シートに既にある事業は除外済み）
   url 列は実際に開けることを確認済みのものだけ（公式ページが開けなければ読んだページ→リリースURLの順に差し替え、どれも開けなければその行は出さない）
3. 行があれば append_values（range `収集データ!A1`）で追記。1回 20 行までに分けて順に送る
4. もう一度 get_values で最終行付近を読み、追記されたことを確認

5. 「実行ログ」シートに1行追記する（append_values、range `実行ログ!A1`）。列:
   No（前行+1）｜対象期間（$D）｜実行日時（JST, `TZ=Asia/Tokyo date '+%F %H:%M'`）｜実行種別（定期）｜リリース件数｜ルール除外後｜候補件数｜適合 高｜適合 中｜適合 低｜シート追加件数｜追加行（収集データ の「n〜m行目」）｜結果・備考（成功／どこで失敗したか、重複除外件数など）
   件数は `python3 weekly/status.py --run $RUN` と collect_output の fit 集計から取る。途中で失敗した場合も分かる範囲で記録する

## 3. Slack 通知（毎回送る。0件でも送る）
slack_send_message で channel_id `U05TS3HSRK2` に送る。形式:
```
【新規事業リサーチ】<D>分：<N>件をシートに追加しました
・<organization_name>：<summary 先頭40字>…
（最大15件まで列挙。超えたら「ほか○件」）
リリース <件数> 件 → 候補 <件数> 件 → 追加 <N> 件（既にシートにあった <件数> 件は除外）
https://docs.google.com/spreadsheets/d/1Ai0K4izJK_C_XPm6hB4mYP0kM5Of4vZ3RobnpHahl9s
```
途中で失敗して追記できなかった場合も、どこで止まったかを同じ宛先に送る。

## 4. 後片付け
`weekly/data/runs/$RUN/` をコミットし、このセッションで push が許可されているブランチに push する（許可されていなければ省略してよい）。
