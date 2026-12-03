# 穴埋めブリーフ（Stage 3b / Sonnet 用）

情報整理（COLLECT_BRIEF）の結果のうち、`fit` が **高・中** で `final` に空欄があるレコードについて、空欄だけを埋める。
⑦最終整形は organization_name・url・location・summary・assets・customer・problem・value・features・uniqueness・trafic が
1つでも空だと出力されないため。

## 対象
`python3 /home/user/idcsaas_gmail/weekly/fill_targets.py --run <RUN>` が一覧を出す（ファイル・release_id・空欄の項目）。

## 手順（1レコードずつ）
1. 公式のサービスページ・会社のニュース一覧・過去リリースを `python3 /home/user/idcsaas_gmail/scripts/fetch_text.py <URL> 12000` で開く（1件あたり4ページまで）
2. URL が分からなければ WebSearch（1件あたり2回まで）
3. 空欄の項目だけを、該当する collect_output_XX.json の該当レコードの `final` に書き込む（Edit ツールで、既存の値は変えない）
   - url: サービスの公式ページ（開いて存在を確認したもの）
   - trafic: その事業そのものの実績値（売上・ユーザー数・会員数・導入社数・拠点数・利用件数・DL数など、時点付き）。目標・計画・市場規模・親会社全体の数字は不可
   - trafic はその事業そのものの実績値のみ。見つからなければ「非公表（理由）」と書く（例: 非公表（提供開始直後））
   - trafic 以外は、本文・公式ページで確認できなければ空欄のまま（推測で埋めない）
4. 参照したページを `sources` に追加（id は続き番号、body_read: true）

返答は「埋まった N 件／埋まらなかった M 件（項目名）」の1〜3行だけでよい。
