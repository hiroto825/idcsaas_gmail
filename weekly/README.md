# 週次・新規事業リサーチ（0円版）

国内上場企業（約3,700社）＋子会社が **1週間** に出したリリースから、新しい事業・サービス・商品に関する発表を**広く収集**し（この段階では合否判定しない）、IDC マスター形式の Excel にする。
API 課金なし。Claude Code（サブスク）のセッション内で実行する。

## 使い方（Claude Code に頼むだけ）

> `weekly/README.md` の手順で、2026-11-30〜2026-12-06 の週をやって

Claude が以下を順に実行する。

| # | 工程 | 実行 | AI | 目安 |
|---|------|------|----|------|
| 1 | リリース収集 | `python3 weekly/collect.py --start YYYY-MM-DD --end YYYY-MM-DD` | なし | 20〜30分 |
| 2 | ルール除外 | `python3 weekly/prefilter.py --run <start>_<end>` | なし | 数秒 |
| 3 | AI 一次選別 | `screen_input_XX.json` ごとに Haiku サブエージェントへ `SCREEN_BRIEF.md` を渡す（並列） | Haiku | 5〜10分 |
| 4 | 候補まとめ | `python3 weekly/candidates.py --run <start>_<end>` | なし | 数秒 |
| 5 | AI 情報整理 | `verify_input_XX.json` ごとに Sonnet サブエージェントへ `COLLECT_BRIEF.md` を渡す（並列・8本程度） | Sonnet | 5〜15分 |
| 6 | Excel・HTML 出力 | `python3 weekly/build_excel.py --run <run>` と `python3 weekly/build_viewer.py --run <run>` | なし | 数秒 |

出力: `weekly/output/新規事業_週次_<start>_<end>.xlsx`（必要なら Google スプレッドシートへ転記）

### サブエージェントへの指示文（Claude 用）
- 工程3: 「`/home/user/idcsaas_gmail/weekly/SCREEN_BRIEF.md` を読み、RUN=<run>, XX=<nn> で実行して」 model=haiku
- 工程5: 「`/home/user/idcsaas_gmail/weekly/COLLECT_BRIEF.md` を読み、RUN=<run>, XX=<nn> で実行して」 model=sonnet
  - 厳密判定（IDC 収録基準で収録／保留／除外）をしたい場合は `VERIFY_BRIEF.md` を使う（出力 verify_output_XX.json、旧形式）
  - WebSearch は 1 ターン全体で約 200 回が上限。精査は本文 URL を直接開く方式なので通常は足りる
  - 失敗・未出力のバッチは同じ指示で再実行する

## 初回だけ（済み）
- `python3 weekly/companies.py` … JPX の上場企業一覧（月 1 回更新推奨）
- `python3 weekly/map_prtimes.py` … 上場企業 → PR TIMES 企業 ID の対応表（新規上場分は再実行で追加）
  - 名前が一致しない企業は `data/prtimes_map.json` の `ids` に手で `[ID, 名前]` を足せる

## 情報源と限界
- TDnet: 全上場企業の適時開示。**約1か月分しか残らない**ので、週次で回すこと
- PR TIMES: 上場企業名と一致したアカウントのみ。別名の子会社（例: スピンアウト企業）は拾えない
- 企業サイトだけで発表したニュースは対象外（今後の拡張候補）
- AI 判定のため、使う前に出典 URL で確認すること
