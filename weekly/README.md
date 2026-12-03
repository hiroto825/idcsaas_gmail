# 新規事業リサーチ（0円版・日次〜週次）

国内上場企業（約3,700社）とその子会社が指定期間に出したリリースから、
**お手本（ReCute・NURA・KINTO・はこビュン等）と同じタイプの新規事業**を拾い、IDC マスター形式の Excel と閲覧用 HTML にする。
API 課金なし。Claude Code（サブスク）のセッション内で実行する。

## 1. 使い方（人がやること）

1. 依頼ページ（https://claude.ai/artifact/DNUvHNj1SdRXskkovgmdFQ ）で期間を選び、依頼文をコピー
2. Claude Code（このリポジトリのセッション）に貼り付ける。依頼文の例:

> weekly/README.md の手順で、2026-12-03 の1日分の新規事業リサーチをやって。結果は Excel で出力して、閲覧用HTMLページも作って。

3. 届いた Excel（②収集一覧・⑦最終整形）と HTML を確認する

目安: 1日分で 20〜30 分、1週間分で 40〜90 分。TDnet は約1か月分しか残らないので、溜めずに回す。

## 2. Claude 向け実行手順

RUN = `<start>_<end>`（例: `2026-12-03_2026-12-03`）。コマンドはリポジトリ直下で実行。

| # | 工程 | 実行 |
|---|------|------|
| 1 | リリース収集（AIなし） | `python3 weekly/collect.py --start <start> --end <end>`（バックグラウンド推奨、1日分で約10分） |
| 2 | ルール除外（AIなし） | `python3 weekly/prefilter.py --run <RUN> --batch 60` |
| 3 | 一次選別（Haiku） | `screen_input_XX.json` 1つにつき Haiku サブエージェント1本を並列起動（下記プロンプトA） |
| 4 | 候補まとめ（AIなし） | `python3 weekly/candidates.py --run <RUN> --batch 7` |
| 5 | 情報整理（Sonnet） | `verify_input_XX.json` 1つにつき Sonnet サブエージェント1本を並列起動（下記プロンプトB、8本程度まで） |
| 5b | 穴埋め（Sonnet） | `python3 weekly/fill_targets.py --run <RUN>` で高・中の空欄を確認し、あれば Sonnet 1本に `FILL_BRIEF.md` を渡す（下記プロンプトC） |
| 6 | 進み具合の確認 | `python3 weekly/status.py --run <RUN>`（未出力のバッチがあれば同じプロンプトで再実行） |
| 7 | 出力（AIなし） | `python3 weekly/build_excel.py --run <RUN>` と `python3 weekly/build_viewer.py --run <RUN>` |
| 8 | 共有 | Excel を SendUserFile で送付、`weekly/output/viewer_<RUN>.html` を Artifact で公開、コミット＆プッシュ |

### プロンプトA（一次選別・model=haiku）
```
/home/user/idcsaas_gmail/weekly/SCREEN_BRIEF.md を読み、その指示どおりに RUN=<RUN>, XX=<XX> で実行してください。
入力: /home/user/idcsaas_gmail/weekly/data/runs/<RUN>/screen_input_<XX>.json
出力: 同じフォルダの screen_output_<XX>.json（入力の全idを含むJSON配列）。Writeツールで書き、python3 で件数を確認してください。
```

### プロンプトB（情報整理・model=sonnet）
```
/home/user/idcsaas_gmail/weekly/COLLECT_BRIEF.md を読み、その指示どおりに RUN=<RUN>, XX=<XX> で実行してください
（お手本 /home/user/idcsaas_gmail/data/pilot50/final_format.json と SCREEN_BRIEF.md の「拾いたい事例」も読むこと）。
入力: /home/user/idcsaas_gmail/weekly/data/runs/<RUN>/verify_input_<XX>.json
出力: 同じフォルダの collect_output_<XX>.json。WebSearch は使わない。書いた後に python3 で JSON として読めることを確認してください。
```

### プロンプトC（穴埋め・model=sonnet）
```
/home/user/idcsaas_gmail/weekly/FILL_BRIEF.md を読み、その指示どおりに RUN=<RUN> で実行してください。
対象一覧は cd /home/user/idcsaas_gmail/weekly && python3 fill_targets.py --run <RUN> で出ます。
書き換え後に各ファイルが JSON として読めることを確認し、最後にもう一度 fill_targets.py を実行して残りを報告してください。
```

### 結果の報告（ユーザーへ）
- 収集件数（リリース → ルール除外後 → 候補 → 収集）と、適合度 高・中・低の件数
- 適合度「高」の事業名を数件
- Excel と HTML のリンク

## 3. ファイル

| ファイル | 役割 |
|---|---|
| `SCREEN_BRIEF.md` | 一次選別の基準（お手本13件・拾う/拾わないの例） |
| `COLLECT_BRIEF.md` | 情報整理の指示（⑦の項目・適合度 高/中/低の付け方） |
| `VERIFY_BRIEF.md` | 厳密判定用（IDC 収録基準で収録／保留／除外）。深掘りしたいときだけ使う |
| `collect.py` / `prefilter.py` / `candidates.py` | 収集・ルール除外・候補分割 |
| `build_excel.py` / `build_viewer.py` / `html/` | Excel・HTML 出力、依頼ページ |
| `status.py` | 実行中の進み具合（どのバッチが終わったか） |
| `FILL_BRIEF.md` / `fill_targets.py` | 適合度 高・中で⑦の必須項目が空のレコードを追加調査で埋める |
| `data/companies.json` | JPX 上場企業一覧（月1回 `python3 weekly/companies.py` で更新） |
| `data/prtimes_map.json` | 上場企業 → PR TIMES 企業ID（2,160社・2,580アカウント。新規上場分は `python3 weekly/map_prtimes.py` で追加） |
| `data/runs/<RUN>/` | 各回の中間データ |
| `output/` | Excel・HTML |

## 4. 出力の見方
- **②収集一覧**: 全件。適合度（高→中→低）順。フィルターで分類・段階・有料を絞れる
- **⑦最終整形**: 適合度 高・中のうち、必須項目（組織名・URL・概要・資産・顧客・課題・価値・機能・独自性・trafic）が**すべて埋まった行だけ**。IDC マスターへの取り込み用。末尾に `trafic`（売上・ユーザー数など実績値）列
- **②の「⑦出力」「空欄の項目」**: ⑦に載らなかった理由（どの項目が空か）
- **適合度**: 高＝お手本と同じタイプ（自社資産の転用／売り方・課金の変更）と本文から言える、中＝新事業だが仕組みが弱い・発表段階・続報、低＝新商品・機能追加など
- AI が本文から抜き出した内容。IDC 収録基準（有料実績・A/B）の判定はしていないので、使う前に出典で確認する

## 5. 限界
- PR TIMES は上場企業名と一致したアカウントのみ（別名の子会社・スピンアウト企業は拾えない）。
  社名一致のため同名の別会社が混ざることがあり、情報整理の段階で AI がグループ会社か確認して除外する（見つけたら `data/prtimes_map.json` から削除）
- 企業サイトだけで発表したニュースは対象外
- 発表当日のリリースは「開始」段階が多く、実績（A）は後から確認が必要
