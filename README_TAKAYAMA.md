# みらい議会＠高山市

> [!NOTE]
> **2026-12-01 に、Codespaces で起動を確認しました**（手順は下のとおり。パソコンから `gh codespace ssh` で実行）。
> 確認したこと：seed で会期1・議案23・タグ4が入る／公開側の一覧に23件が出る／23件すべての詳細で、やさしい版・くわしい版の本文と出典リンクが出る／
> 「説明をもっと詳しく」の切り替え（Server Action）が動く／フッターに免責文言と出典が出る／管理画面にログインでき、議案23件が一覧に出る。
> 2026-12-02 に9月定例会の33件を足し、手元で会期2・議案56・タグ8が入ること、9月の議案ページに経過の1行（上程・付託・結果）が出ることを確認しました。
> lint・型チェック・ビルド・単体テストは GitHub Actions の `code_check.yml` で通っています。
> 同じ日に、**手元の Windows パソコン（Docker Desktop + Node.js 24）でも起動を確認しました**（下の「手元の Windows パソコンで起動する」）。同じ項目を確かめ、`pnpm lint` も手元で通りました。

## これは何か

- 高山市議会の記録（議案、一般質問と答弁、委員会の質疑）を、AI と一緒に読める形に並べたサイトの、ソースコードとデータです。個人（とまと）が作っています。
- **高山市・高山市議会の公式サービスではありません。政党チームみらいが運営しているものでもありません。**
- 土台：チームみらいが公開する [みらい議会](https://github.com/team-mirai/mirai-gikai) の地方議会版テンプレート
  [bakumon-mirai/local-mirai-gikai](https://github.com/bakumon-mirai/local-mirai-gikai)（`main` ブランチ、コミット `9ad44f3`）を `git clone` で取り込んだもの（GitHub の Fork ではありません）。
- ライセンス：[AGPL-3.0](LICENSE)（テンプレートと同じ。LICENSE とソースコード内の著作権表示は変えていません）。
  テンプレートの [FORK_GUIDELINES.md](FORK_GUIDELINES.md) に沿って、名称・ロゴ・配色・免責文言を変えています。
- ブランチ：作業用のリポジトリは `takayama`、公開用のリポジトリは `main`（公開用は、作業用から `takayama/scripts/sync_public.py` で写したもの。`takayama/README.md` の「公開用の写し」）
- 記録の写し（`takayama/sources/`）では、請願者など市の外の個人の氏名を「●」に置きかえています。原文は、高山市議会の会議録検索システムで読めます。置きかえは氏名の字ごとに「●」1字なので、行の数と行の中の字の位置は原文と同じです。

### 本家テンプレートからの変更点（2026-12-01）

| 変更 | 主なファイル |
|---|---|
| サイト名・自治体名・議会名・URL などを高山市の値に | `web/src/config/site.config.ts`、`admin/src/config/site.config.ts`、`web/public/manifest.json` |
| 一般質問・委員会・記者会見・AIチャットを無効に（データ・APIキーが無いため） | `web/src/config/site.config.ts` の `features` |
| 配色を焦茶系（primary `#7a4b32`）に | `web/src/app/globals.css`、`web/src/config/brand.ts`、`web/src/app/layout.tsx`、`web/public/icons/*.svg` |
| ロゴ（文字だけ）・ファビコン・PWAアイコン・OGP画像・トップ画像を手作りのものに差し替え | `web/public/img/`、`web/public/ogp.jpg`、`web/public/icons/pwa/`、`admin/public/icons/pwa/` |
| フッターに免責文言3つと、出典（本家・テンプレートへのリンク）を表示。「© Team Mirai」の表示を外した | `web/src/components/layouts/footer/footer.tsx` ほか |
| FAQ・トップ・管理画面ログインのチームみらい関連の文言を整理 | `web/src/app/faq/page.tsx`、`web/src/components/top/about.tsx` ほか |
| 令和8年第6回定例会（12月定例会）の議案23件を開発用データに | `takayama/`、`packages/seed/main/` |
| 令和8年第5回定例会（9月定例会）の議案33件を追加（2026-12-02）。上程日・付託委員会・議決結果を状態の下の1行（`status_note`）で表示 | `takayama/`、`packages/seed/main/` |
| 状態 `reported` の表示の言葉を「専決処分報告」から「報告終了」に（2026-12-02。公開側4か所・管理画面3か所） | `web/src/features/bills/`、`admin/src/features/bills*/` |
| 議案番号の一意を、DB 全体から「会期と番号の組」に（2026-12-02。高山市は暦年ごとに番号を1から振り直すため）。変換・照合・seed の鍵も同じ組に | `supabase/migrations/20261202000002_bills_number_unique_per_session.sql`、`takayama/scripts/`、`packages/seed/main/run.ts` |
| ホームの一番上の画像を外し、キャッチコピーの下に「このサイトの使い方」を置いた（2026-12-03） | `web/src/components/top/hero.tsx` |
| 「AI で読む方へ」のページ（`/for-ai-readers`）と `/llms.txt` を追加（2026-12-03）。文言は1か所に持ち、会期名と最終更新日（会期・議案・議案の中身・一般質問の `updated_at` のいちばん新しいもの、日本時間）は DB から出す | `web/src/features/ai-readers/`、`web/src/app/(main)/for-ai-readers/`、`web/src/app/llms.txt/` |
| 議案ごとの委員会の審査の表 `bill_committee_reviews` を追加（2026-12-05）。中身は委員会記録をもとにした論点と、問い・答弁の要約（下書き → `committee_tool.py merge` → 変換 → 照合 → seed。決まりは `takayama/README.md` の「委員会の質疑」）。テンプレートの委員会の機能（`committee_meetings` など）は使わず、切ったまま | `supabase/migrations/20261205000001_bill_committee_reviews.sql`、`takayama/scripts/committee_tool.py`、`takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py`、`packages/seed/main/run.ts` |
| 議案の詳細ページに「委員会の審査」の欄を追加（2026-12-05）。経過の1行の下、本文の上。やさしい版・くわしい版で同じもの。質疑の一覧ははじめは畳む。吹き出しは一般質問と共通の部品に | `web/src/features/bill-committee-review/`、`web/src/components/chat/chat-bubbles.tsx`、`web/src/features/bills/server/components/bill-detail/bill-detail-layout.tsx` |
| 議案の検索で、委員会の審査（論点・問い・答弁の要約など、`search_text`）も探す（2026-12-05）。「AI で読む方へ」・よくあるご質問に委員会の審査の説明 | `web/src/features/search/server/repositories/search-repository.ts`、`web/src/features/ai-readers/`、`web/src/app/(main)/faq/page.tsx` |
| 委員会の審査の表に、数の列（やり取り・論点・質疑が0の論点・はい・いいえ）と委員会の順を追加（2026-12-05）。変換で数え、照合で確かめる | `supabase/migrations/20261205000002_bill_committee_reviews_counts.sql`、`takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py` |
| 上のメニューに「委員会」（委員会の審査があるときだけ）、2段目に「委員会」の段、会期ごとの委員会の審査の一覧 `/sessions/<slug>/committee-reviews`（入口 `/committee-reviews`）を追加（2026-12-05）。3本線の箱に高さの上限とスクロール。テンプレートの `/committees` は切ったまま | `web/src/components/header/`、`web/src/components/layouts/navigation/nav-items.ts`、`web/src/features/bill-committee-review/`、`web/src/app/(main)/committee-reviews/`、`web/src/app/(main)/sessions/[slug]/committee-reviews/`、`web/src/lib/routes.ts` |
| 議案のカード（会期の議案一覧・ホーム・検索結果）に札「委員会の質疑 ○問」（2026-12-05）。ホームの「このサイトの使い方」、「AI で読む方へ」、よくあるご質問の文を合わせて直した | `web/src/features/bills/`、`web/src/features/search/`、`web/src/components/top/hero.tsx`、`web/src/features/ai-readers/`、`web/src/app/(main)/faq/page.tsx` |
| 委員会の審査を3月の3つの委員会・21件に（2026-12-05）。表に `joint_key`（一括審査のまとまり）と `discussion_statement_count` を追加し、一括審査は議案ごとに同じ中身の行。欄に委員長のまとめの全文・一括審査の行・委員間討議の発言・副委員長の札、論点が無い議案の形。一覧は一括審査を1行に。「AI で読む方へ」・`/llms.txt` に読み方を2行 | `supabase/migrations/20261205000003_bill_committee_reviews_joint.sql`、`packages/supabase/types/supabase.types.ts`（2列を手で足した）、`takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py`、`web/src/features/bill-committee-review/`、`web/src/features/ai-readers/` |
| 委員会の審査に6月の3つの常任委員会・9件を追加（2026-12-06。3月と合わせて30件）。質疑が0問の議案（議第45号）は review に委員長の言葉 `no_question` を持ち、欄に「委員の質疑は、記録にありません。」と委員長の言葉の2行。DB の形は変えていない。「AI で読む方へ」・`/llms.txt` に0問の読み方を1行 | `takayama/committee/reiwa8-06-teireikai.committee.json`、`takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py`、`web/src/features/bill-committee-review/`、`web/src/features/ai-readers/` |
| 委員会の審査に予算決算特別委員会（6月19日、議第49号）を追加（2026-12-06。31件）。論点整理の回が無い委員会の形（review に `has_ronten: false`、`ronten_date` は null）。欄は注記2文で論点を出さず、一覧は「論点整理の記録なし」。議第49号のくわしい版に、委員会の記録の返還金の説明を足した。「AI で読む方へ」・`/llms.txt` に1行 | `takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py`、`takayama/data/reiwa8-06-teireikai.json`、`web/src/features/bill-committee-review/`、`web/src/features/ai-readers/` |
| 委員会の審査に9月の産業建設委員会（議第73号）を追加（2026-12-06。32件）。質疑の途中の委員長の言葉の形（review のやり取りに `chair`：`[{position: "before" \| "during", text}]`。行番号は持たない）。欄は、問いの上に「委員長（問いの前に）：「…」」、問いの下・答弁の上に「委員長（問いの途中で）：「…」」をただの行で出す。9月の一覧（産業建設委員会の節）、上のメニューの「委員会」は9月へ移る。「AI で読む方へ」・`/llms.txt` に1行 | `takayama/committee/reiwa8-09-teireikai.committee.json`、`takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py`、`web/src/features/bill-committee-review/`、`web/src/features/ai-readers/` |
| 委員会の審査に3月の予算決算特別委員会（3月16日、補正予算の議第24〜27号）を追加（2026-12-06。36件）。新しい形は無い（論点整理の回が無い委員会と、質疑0問の組み合わせ）。3月の一覧に予算決算特別委員会の節。議第24号のくわしい版に、委員会の記録の生活保護費の返還金の説明を足した | `takayama/committee/reiwa8-03-teireikai.committee.json`、`takayama/data/reiwa8-03-teireikai.json` |
| 委員会の審査に3月の予算決算特別委員会（3月18日、特別会計・企業会計の当初予算の議第29〜35号）を追加（2026-12-06。43件）。委員間討議の中の委員長の言葉の形（review の討議の並びに `{chair: true, text}`。行番号は持たず、委員の発言の数に入れない）。欄は討議の並びに「委員長：「…」」のただの行。委員間討議についての委員長の言葉が無い議案（議第30号）は、まとめの行に委員間討議を出さない。3月の一覧の予算決算特別委員会の節は11件で、審査の日を2つ並べる。「AI で読む方へ」・`/llms.txt` に1行 | `takayama/committee/reiwa8-03-teireikai.committee.json`、`takayama/scripts/committee_tool.py`、`takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py`、`web/src/features/bill-committee-review/`、`web/src/features/ai-readers/` |
| 委員会の審査に3月の予算決算特別委員会の当初予算（議第28号）を追加（2026-12-06。44件・772問。議第28号は432問）。款ごとの区切りの下書き（`議第28号/part00.json`〜`part09.json`）を、`committee_tool.py merge` が `check-bill` を通してから1つの議案に組み立てる（やり取りは一字も変えず、`part`・`seq` を足す）。review に `method`（委員長が述べた審査の方法）と `parts`（区切りの名前・審査の日・説明した人の役職・質疑の数・尋ねた委員）、やり取りに `part`・`part_no`、答弁のあとの委員長の言葉 `chair` の `position: "after"`。表に `part_count`。欄に審査の方法の行・区切りの表・区切りごとに畳む質疑（閉じた高さ 240px）、一覧の論点の欄は「論点整理の記録なし（審査の区切り 9つ）」、見出しの下の1行は日付の「、」で折れる。「AI で読む方へ」・`/llms.txt` に4行。決まりは `takayama/README.md` の「merge と区切り」「審査の区切り（変換・照合・画面）」 | `supabase/migrations/20261206000001_bill_committee_reviews_part_count.sql`、`packages/supabase/types/supabase.types.ts`（1列を手で足した）、`takayama/committee/reiwa8-03-teireikai.committee.json`、`takayama/scripts/committee_tool.py`、`takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py`、`web/src/features/bill-committee-review/`、`web/src/features/ai-readers/` |
| 委員会の審査に令和7年3月定例会の6つの委員会・41件（議案45）を追加（2026-12-11。89件）。新しい形：本会議の質疑の言葉が記録に無い議案（`honkaigi_shitsugi` が null。「本会議の質疑：論点整理の回の記録に、本会議の質疑についての言葉はありません。」の行）、採決のあとの理事者の発言（review の `after`。どの議案も持ち、無い議案は空。結果の下に「採決のあとの発言」の塊）、質疑が無い区切り（review の区切りの `no_question`。区切りの質疑の所に2行、表の尋ねた委員は「―」）、特別委員会2つの順（駅西5・自総6）。一覧の論点の欄「論点は出ていない」を「論点の表なし」に、論点整理の回が無い委員会の注記の頭を「この委員会は、」に。DB の表の列は変えていない | `takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py`、`web/src/features/bill-committee-review/`、`web/src/features/ai-readers/shared/ai-readers-content.ts`、`packages/seed/main/takayama-data.generated.ts` |
| 委員会の審査に令和7年6月定例会の3つの委員会・8件（議案10）を追加（2026-12-12。99件）。新しい形：論点整理の回が2つある一括審査（議第63・68・69号。議第63号は6月5日、追加の議第68・69号は6月13日）。review に `ronten_rounds`（回ごとの日・議案・委員長のまとめの全文）と、論点ごとの `round`（回の番号）。欄のまとめの行は「論点整理：令和7年6月5日（議第63号）、令和7年6月13日（議第68号・議第69号）」、委員長のまとめは回ごとに日と議案を頭に付けて出し、論点の表に「論点整理の回」の列（この形の審査だけ。幅の狭い画面の箱にも「論点整理の回：」）。ほかの審査の review と画面の文字は変えていない。議第67号のくわしい版に、委員会の記録の給食費の説明を足した。DB の表の列は変えていない。「AI で読む方へ」・`/llms.txt` に1行 | `takayama/committee/reiwa7-06-teireikai.committee.json`、`takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py`、`takayama/scripts/verify_db.py`、`takayama/data/reiwa7-06-teireikai.json`、`web/src/features/bill-committee-review/`、`web/src/features/ai-readers/shared/ai-readers-content.ts`、`packages/seed/main/takayama-data.generated.ts` |
| 委員会の審査に令和7年9月定例会の4つの委員会・21件（議案22）を追加（2026-12-13。121件）。新しい形：答弁の前の委員長の言葉（review のやり取りの `chair` に `position: "before_answer"`。欄は問いの下・最初の答弁の上に「委員長（答弁の前に）：「…」」）、2つの答弁のあいだの委員長の言葉（`position: "between"` と、答弁の並びの中の位置 `after_answer`。欄はその答弁の下に「委員長（答弁の途中で）：「…」」）。どちらも記録の字のまま、強めない。一覧の論点の欄の区切りの数は、10以上を「○個」に（認第1号は「論点整理の記録なし（審査の区切り 13個）」）。DB の表の列は変えていない。「AI で読む方へ」・`/llms.txt` に1行 | `takayama/committee/reiwa7-09-teireikai.committee.json`、`takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py`、`web/src/features/bill-committee-review/`、`web/src/features/ai-readers/shared/ai-readers-content.ts`、`packages/seed/main/takayama-data.generated.ts` |
| 委員会の審査の2つの新しい形を、まとめ・変換・照合・画面まで運ぶコード（2026-12-18、令和5年 第7段階 F。データ（令和5年9月のまとめたファイル）はまだ入れていない）。討議をするかを起立で決めた所（下書きの `discussion.proposal`。議第83号・認第1号・認第5号）：`merge` は落とさずに運び、review の `discussion.proposal`（`statements`・`standing`・`result`）。欄は委員間討議の塊のすぐ上に「委員間討議の申出」の塊（起立の行は「起立：」）、討議をしなかった議案は、まとめの行の「委員間討議：」に結果の言葉を記録の字のまま。採決のあとの協議を区切りでない議案に広げた形（議第103号）：`next_day` を無くてよい形にし、同じ日の理事者への言葉 `conveyed`（欄は「委員長から理事者へ（同じ日）」）、副委員長の ○ の発言に `speaker_title`（委員間討議の中も。前からの会期の委員間討議には付けない）。一覧の行に `review` の中の2つの値（討議をするかの結果・採決のあとの協議の有無）を足し、「AI で読む方へ」・`/llms.txt` の会期ごとの入口に1行と、読み方に1行。採決のあとの協議の行は、議案を一覧の行から並べる形に。マイグレーションは無い。生成物の型の宣言（`TakayamaSeedCommitteeReview`）が変わる（データの部分は前からの会期で一字も同じ） | `takayama/scripts/committee_tool.py`、`takayama/scripts/convert_sessions.py`、`takayama/scripts/verify_seed.py`、`takayama/scripts/verify_db.py`、`web/src/features/bill-committee-review/`、`web/src/features/ai-readers/` |
| 3月の会期の名前を、ほかの定例会と同じ形「令和8年第2回定例会（3月定例会）」に（2026-12-05。slug は変えない） | `takayama/data/reiwa8-03-teireikai.json` |
| テンプレートの架空データ（サンプル市）を seed から外した | `packages/seed/template-sample/`（参考として保管） |
| AI 向けの指示を高山市版のルールに差し替え。元の内容とツール設定は参考として退避 | `AGENTS.md`（`CLAUDE.md`・`GEMINI.md` はリンク）、`docs/upstream-dev-rules-reference.md`、`docs/upstream-ai-tools/` |
| デプロイ・外部送信・自動 PR の設定を止めた（lint・型チェック・ビルド・単体テストの workflow だけ残す） | `.github/_disabled/`、`.github/workflows/code_check.yml` |
| Codespaces 用の設定を追加 | `.devcontainer/devcontainer.json` |
| ローカル Supabase の project_id を変更 | `supabase/config.toml` |
| フォントを `next/font/google` から Fontsource のパッケージに（2026-12-04）。理由は、ビルドと `pnpm dev` のたびに Google へフォントを取りに行き、時々落ちていたため（Code Check の #45・#54 の「Run build」、手元の `pnpm dev` の全ページ 500）。web は `@fontsource-variable/noto-sans-jp`・`@fontsource-variable/lexend-giga`・`@fontsource/zen-maru-gothic`（700）、admin は `@fontsource-variable/geist`・`@fontsource-variable/geist-mono`。どれも SIL Open Font License 1.1。日本語の小分け（unicode-range）はパッケージの CSS のままで、フォントは同じサイト（`/_next/static/media/`）から配る。CSS 変数の名前は前と同じ（`globals.css` の `:root`）。太さ 600（`font-semibold` など）は、前は 700 で描かれていたが、いまは本当の SemiBold で描かれるので少し細く見える | `web/src/app/layout.tsx`、`web/src/app/globals.css`、`admin/src/app/layout.tsx`、`admin/src/app/globals.css` |

### 外に出すときにやること

2026-12-04 に、`公開の準備_調べ.md`（リポジトリの外の作業フォルダ。第1段階の調べ）をもとに見直した。

**済んだもの（2026-12-04）**

- ~~利用規約とプライバシーポリシーがテンプレートの文章のまま~~ → 高山版の文に全文を差し替えた（`web/src/app/(main)/terms/page.tsx`、`web/src/app/(main)/privacy/page.tsx`）。
- ~~運営者名・問い合わせ先・管轄裁判所が仮の値~~ → `web/src/config/site.config.ts` の `operator` に入れた（運営者名「とまと」、問い合わせは Google フォーム、管轄は「運営者の住所地を管轄する地方裁判所」、立場の開示も入れた）。誤り報告（`externalLinks.report`）も同じフォーム。実名・住所・電話・メールアドレスは入れていない。
  - 立場の開示の文を「運営者は、高山市議会の会派・議員・候補者と関係のない個人です。」に替えた（2026-12-05。前は「特定の政党・会派・候補者と関係のない個人」で、事実より広かった）
- ~~外部のスクリプトを読み込む~~ → Google アナリティクス、Vercel Speed Insights、ふりがなの rubyful を外した（パッケージ `@next/third-parties`・`@vercel/speed-insights` も外した）。ページを開いただけで外部へ通信しないことを、画面なしの Edge で確かめた。
- ~~議案詳細とトップの「免責事項」が AIチャットに触れている~~ → 高山版の文にした（`web/src/features/bills/client/components/bill-detail/bill-disclaimer.tsx`）。
- 「非公開の試作」の文言を、サイトの説明・`manifest.json`・フッター・トップ・よくあるご質問・OGP 画像から外した。
- AI チャット・AI インタビューの API（`/api/chat`、`/api/interview/chat`、`/api/interview/complete`）は、`features` が `false` なら 404 を返す。「AIインタビュー受付中」「AIインタビューに協力する」も、`features.aiInterview` が `false` なら DB の設定に関係なく出さない。
- フォントを Google から取り込むのをやめた（上の変更点の表）。ビルドの結果の CSS・JS に `fonts.googleapis.com`・`fonts.gstatic.com` は無い。

**済んだもの（2026-12-13）**

- ~~サイトマップが `VERCEL_URL`（デプロイごとの URL）を使い、会期・一般質問のページが入っていない~~ → 本番の URL（`NEXT_PUBLIC_WEB_URL`）だけを使い、会期の一覧・会期ごとの議案の一覧・一般質問・委員会の一覧（中身があるものだけ）・議案と一般質問の詳細・固定ページを入れた。`published` だけ。開くたびに匿名の鍵で読む（`web/src/app/sitemap.ts`、`web/src/features/sitemap/`）
- ~~`robots.txt` が無い~~ → `web/src/app/robots.ts` を作った。検索エンジンに載せるかは `NEXT_PUBLIC_SEARCH_INDEXING`（`off` のときだけ載せない。robots.txt で全部を断り、メタタグも noindex・nofollow）。載せるときは全部を許し（`/preview`・`/api` は巡回しない）、サイトマップの URL を書く。AI の巡回を名前で止める行は書いていない（`web/src/lib/search-indexing.ts`）。**載せるかどうかは、とまとが公開の日までに決める**
- ~~データを入れ直すあいだの表示~~ → `MAINTENANCE_MODE=on` で、公開側のすべてのページが 503 の短いページになる（`web/src/lib/maintenance.ts`、`web/src/middleware.ts`）。手順は下の「本番のデータを入れ直す手順」
- ~~`pnpm seed` のたびに議案と一般質問の詳細の URL が変わる~~ → id を中身から決まる UUID v5 にした（`takayama/README.md` の「議案と一般質問の id」）

**まだ残っているもの**

- **ソースコードの公開。** 高山市議会事務局の回答（2026-12-11）により、市の資料の PDF の写しは公開のリポジトリに置かない。作業用のリポジトリは履歴に PDF の写しがあるので、公開にしない。公開用のリポジトリ（https://github.com/tomato-hida/mirai-gikai-takayama 、ブランチ `main`）は2026-12-12 に作ってあり、`takayama/scripts/sync_public.py` で作業用から写している（PDF の写しは入っていない）。**いまは非公開。公開の日に公開へ切り替える**（切り替えは、とまとが行う）。フッターの「ソースコード（GitHub）」（`sourceCodeUrl`）は、もう公開用のリポジトリを指している。AGPL-3.0 により、ネットワーク越しに提供するなら改変後のソースコードを公開する必要がある（`FORK_GUIDELINES.md` の 6）ので、サイトを出すより先に切り替える。
- **議案は開発用に `published`（公開）で入れています。** 外部に置く場合は `draft` に戻すか、公開してよいものだけを `published` にすること（`takayama/scripts/convert_sessions.py` の `PUBLISH_STATUS`）。
- 議案データは「公開前に必ず原典と照合すること」という前提の下書きです（`takayama/data/*.json` の `_note`）。
- **`/llms.txt` には Basic 認証がかかりません。** `web/src/middleware.ts` は HTML のページだけを認証するため、文字で返す `/llms.txt` は認証なしで読めます。また Basic 認証は、User-Agent に `Chrome-Lighthouse` などを入れると通り抜けられます（`web/src/lib/basic-auth.ts` の `isPageSpeedInsights`）。Basic 認証で隠して外に置くなら、両方を直すこと。
- **本番の URL。** `NEXT_PUBLIC_WEB_URL` を本番の URL にしないと、OGP 画像などの URL が `http://localhost:3000` を指す（`web/src/lib/env.ts`、`web/src/app/layout.tsx` の `metadataBase`）。
- **検索エンジンに載せるか。** 仕組みは出来た（上の「済んだもの（2026-12-13）」）。載せるかどうかを決めて、`NEXT_PUBLIC_SEARCH_INDEXING` を置く（載せないなら `off`）。
- **本番の DB に `db reset` をしない。** `supabase/seed.sql` が流れ、開発用の初期の管理者ログインが作られる。本番にはマイグレーションだけを当てる（2026-12-09 の調べ）。
- **`pnpm seed --all` は、表を全部消してから入れ直す**（`packages/seed/shared/helper.ts` の `clearAllData`）。本番には、ふだんは `--sessions` で、足した・直した会期だけを入れる（下の「本番のデータを入れ直す手順」）。クラウドに向けて `--sessions` も `--all` も書かないと、何もせずに止まる
- **クラウドの Supabase で、新しい利用者の登録と匿名ログインを無効にする。** `supabase/config.toml` の設定は手元だけに効き、クラウドの既定は登録あり。
- **`REVALIDATE_SECRET` は長い乱数にする**（`.env.example` の見本の文字のままにしない）。
- **正式に公開するなら Basic 認証は使わない。** HTML のページにしか効かず、`/llms.txt`・`/api/*` などは通り抜ける（下の `/llms.txt` の項）。
- **クラウドの Supabase。** 匿名ログイン（`enable_anonymous_sign_ins`）は無効にしておくこと（切ってある機能のためのもの）。
- **公開側（web）は、service role の鍵（`SUPABASE_SERVICE_ROLE_KEY`、RLS を通り越す鍵）が無くても動く**（2026-12-09）。web は匿名の鍵（`NEXT_PUBLIC_SUPABASE_ANON_KEY`）でクッキーを持たない client（`packages/supabase/src/public.ts` の `createPublicClient`）で読み、読めるのは決まり（`supabase/migrations/20261209000002_public_read_policies.sql`）で「読むだけ」を許した表だけ：会期・議案（`published` と `coming_soon`）・議案の中身・タグ・会派と会派の賛否・一般質問（原文の2列は読めない）・委員会の審査（親の議案が `published` のもの）。匿名・ログイン済みからの書き込みの権限は外してある。**service role の鍵が要るのは、プレビュー（`/preview/bills/[id]`。鍵が無いと 404）を使うときと、管理画面・seed だけ。** 公開側を外に置くときは、web に service role の鍵を渡さない。本番の DB に当てたら、`takayama/scripts/verify_db.py` を匿名の鍵で流して中身を確かめる（`takayama/README.md`）。
- 切ってある機能の Server Action（インタビューの作成・評価、報告の公開設定、リアクション、専門家登録、報告の続きの読み込み）は、頭で `features.aiInterview` を見て、切ってあるときは何もせずに断る（2026-12-09。`web/src/features/interview-session/server/utils/interview-feature.ts`）。匿名ログインも無効にしておくこと。
- フッターで「高山市・高山市議会の公式サイトではありません。」（上の注意書き）と「高山市・高山市議会の公式サービスではありません」（下の免責）が2回出る。
- 幅の広い画面のサイドメニューに「みらい議会＠高山市（非公式）」と出る（`web/src/components/layouts/desktop-menu/links.tsx`）。
- 英語の見出し：トップの「About」「Archive」と会期の議案一覧の「Archive」は画像（`web/public/icons/about-typography.svg`、`archive-typography.svg`）。ほかにフッターの「TOP」、絞り込みの「ALL」。
- トップの「About」に、本家「みらい議会」（国会版）へのボタンがある（残す、と決めてある）。
- **Google のフォントを取りに行く所が1つ残っている。** `web/src/app/api/og/report/route.tsx`（インタビューの報告の OG 画像）は、画像を作るときにサーバーから `fonts.googleapis.com` へ Noto Sans JP を取りに行く。ビルドとページの表示では動かない。AI インタビューを切ってあり報告が無いので、いまは呼ばれない。インタビューを使うなら、フォントを同じサイトから読む形に直すこと。

---

## Codespaces で起動する

> [!NOTE]
> いまは Codespaces を使っていません（2026年12月に、手元のパソコンで動かす形に移しました）。この節は、そのときの手順の記録です。コマンドの中のリポジトリの名前とブランチの名前は、当時のものです。

### 前提

- マシンは **4コア（メモリ16GB）以上**を使ってください。Supabase（Docker）と Next.js 2つ（公開側・管理画面）を同時に動かすためです。`.devcontainer/devcontainer.json` でも 4コア以上を求めています。
- **使い終わったら Codespace を停止してください**（下の「終わるとき」）。止め忘れると無料枠（コア時間）を使い切ります。無料枠の量は GitHub の料金ページで確かめてください。
- ポートの公開範囲は **private（既定）のまま**にします。public にはしません。

### なぜ app.github.dev の URL ではなく、パソコンへの転送を使うのか

ブラウザで Codespaces を開くと、アプリの URL は `https://…-3002.app.github.dev` のような転送用のドメインになります。高山市版では、それだと次の2つが動きません。

1. **ブラウザから直接 Supabase に問い合わせる処理がある。** `.env` の `NEXT_PUBLIC_SUPABASE_URL` は `http://127.0.0.1:54421` で、ブラウザはこの URL に接続しようとします。
   - 公開側：すべてのページ（`web/src/app/(main)/layout.tsx` の `AuthGate`）で、匿名ユーザーのサインインをブラウザから行う
   - 管理画面：ログイン・ログアウト（`admin/src/features/auth/client/lib/auth-client.ts`）、サムネイル画像のアップロード（`admin/src/features/bills-edit/client/lib/thumbnail-storage.ts`）
2. **Next.js の Server Actions が、Origin とホストの食い違いで弾かれるおそれがある。** 公開側の「やさしい／くわしい」の切り替えや、管理画面の編集はすべて Server Actions です。`next.config.ts` に `serverActions.allowedOrigins` の設定が無いため、転送用ドメインからの送信は拒否されると考えられます。

パソコンのブラウザから `http://localhost:…` で開けば、どちらも Codespace の中と同じ URL になるので、設定を変えずに動きます。

転送するポート：

| ポート | 何か | 必要な理由 |
|---|---|---|
| 3002 | web（公開側） | 画面を開く |
| 3001 | admin（管理画面） | 画面を開く |
| 54421 | Supabase API | ブラウザから直接使う（匿名サインイン、管理画面ログイン、画像） |
| 54423 | Supabase Studio | 任意。DB の中身を見たいときだけ |

DB（54432）やメール確認用（54424）は、ブラウザから使わないので転送しません。

### 手順

パソコン側のコマンドは PowerShell、Codespace 側のコマンドは Codespace のターミナルで打ちます。
Codespace 側のコマンドは、ブラウザのエディタを開かずに、パソコンから `gh codespace ssh -c <Codespaceの名前> -- '<コマンド>'` でも打てます（devcontainer に SSH サーバーを入れてあります。最初に `cd /workspaces/mirai-gikai-takayama` が必要です）。
ただし、SSH で入ったときは GitHub のログイン情報が無いため、`git pull` / `git push` はエディタのターミナルで打ってください。

**1.（パソコン・初回だけ）GitHub CLI に Codespaces の権限を足す**

```powershell
gh auth refresh -h github.com -s codespace
```

**2.（パソコン）Codespace を作る**（4コアのマシン）

```powershell
gh codespace create -R tomato-hida/mirai-gikai-takayama -b takayama -m standardLinux32gb
```

作成時に `.env` の用意（`.env.example` からコピー）と `pnpm install` が自動で行われます。数分かかります。
Codespace の名前は次で確かめられます。

```powershell
gh codespace list
```

**3.（パソコン）Codespace のエディタをブラウザで開く**（ターミナルを使うため）

```powershell
gh codespace code -c <Codespaceの名前> --web
```

**4.（Codespace のターミナル）Supabase を起動する**（初回は Docker イメージの取得で数分かかります）

```bash
pnpm exec dotenv -e .env -- npx -y supabase@3.1.0 start
```

Supabase CLI は、テンプレートの CI と同じ 3.1.0 に固定しています（最新版だと設定ファイルの互換が切れることがあるため）。

**5.（Codespace のターミナル）DB を作り直して、管理者ユーザーと議案56件（9月33・12月23）（当時の件数）を入れる**

```bash
pnpm exec dotenv -e .env -- npx -y supabase@3.1.0 db reset
```

```bash
pnpm seed
```

`pnpm seed` の最後に `Council Sessions: 2`・`Tags: 8`・`Bills: 56` と出れば、全件が入っています。
（`pnpm db:reset` でも同じことができますが、Supabase CLI の版が固定されないため、上の2つに分けています。）

**6.（Codespace のターミナル）アプリを起動する**（止めるまで動き続けます）

```bash
pnpm dev
```

SSH から起動して、接続を切っても動き続けるようにするときは、次のようにします（ログは `/tmp/pnpm-dev.log`）。

```bash
setsid nohup pnpm dev > /tmp/pnpm-dev.log 2>&1 < /dev/null &
```

> [!IMPORTANT]
> 公開側は DB の読み取り結果を最大10分キャッシュします。**アプリを動かしたまま `pnpm seed` で入れ直したとき**は、次でキャッシュを消してください（消さないと、前のデータや存在しない議案が表示されます）。
>
> ```bash
> set -a && . ./.env && set +a && curl -s -X POST http://localhost:3002/api/revalidate -H "Authorization: Bearer $REVALIDATE_SECRET"
> ```

**7.（パソコン）ポートを転送する**（別の PowerShell で。止めるまで動き続けます）

```powershell
gh codespace ports forward 3002:3002 3001:3001 54421:54421 -c <Codespaceの名前>
```

DB の中身を見たいときは、`54423:54423` も足します。

**8.（パソコンのブラウザ）開く**

- 公開側：http://localhost:3002 （議案の一覧は http://localhost:3002/bills ）
- 管理画面：http://localhost:3001

### 管理画面へのログイン

ローカル用の初期ユーザーが `supabase/seed.sql` で作られます（手順5の `db reset` のとき）。開発用だけの値です。

- メールアドレス：`admin@example.com`
- パスワード：`admin123456`

公開側と管理画面は同じ `localhost` で Supabase のログイン情報（Cookie）を共有します。公開側を開いたあとに管理画面がログイン画面に戻ることがありますが、ログインし直せば使えます。
起動直後の1回目は、「ログイン」を押しても画面が変わらないことがありました（ログイン自体は成功していた）。そのときは http://localhost:3001 を開き直してください。

### 確認すること（2026-12-01 に確認済み。データや設定を変えたら、もう一度）

```bash
python3 takayama/scripts/verify_seed.py
```

```bash
pnpm lint
```

```bash
pnpm typecheck
```

- 公開側の会期ごとの議案一覧に、9月33件・12月23件が出るか（`/sessions` から）
- 議案の詳細で「やさしい／くわしい」が切り替わるか
- フッターに免責文言3つと出典のリンクが出るか
- 管理画面にログインできるか

### 終わるとき

1. `pnpm dev` と `gh codespace ports forward` を Ctrl+C で止める
2. （Codespace のターミナル）Supabase を止める

   ```bash
   npx -y supabase@3.1.0 stop
   ```

3. （パソコン）**Codespace を停止する**

   ```powershell
   gh codespace stop -c <Codespaceの名前>
   ```

---

## 手元の Windows パソコンで起動する

2026-12-01 に、この手順で起動を確認しました（Windows 11 Home、Docker Desktop 4.101.0、WSL 3.0.5、Node.js 24.22.3、pnpm 10.34.9）。

### 入っているもの

| もの | 入れ方 | 外し方 |
|---|---|---|
| WSL（Linux は入れない。Docker 自身の `docker-desktop` だけ） | `winget install --id Microsoft.WSL`（管理者）→ `wsl --install --no-distribution` | `wsl --uninstall` |
| Docker Desktop（パソコン起動時に自動で立ち上がらない設定） | `winget install --id Docker.DockerDesktop`（管理者） | `winget uninstall --id Docker.DockerDesktop` |
| Node.js 24 | `winget install --id OpenJS.NodeJS.24`（管理者） | `winget uninstall --id OpenJS.NodeJS.24` |
| pnpm 10 | `npm install -g pnpm@10` | `npm uninstall -g pnpm` |
| WSL のメモリ上限 16GB | `%USERPROFILE%\.wslconfig` に `[wsl2]` / `memory=16GB` | ファイルを消す |

### 最初の1回だけ

**Git Bash** で、作業フォルダに移って打ちます（下の「PowerShell で打たない理由」）。

```bash
cd /c/DEV/takayama/mirai-gikai-takayama
```

```bash
git config core.autocrlf input
```

```bash
git rm -rq --cached . && git reset -q --hard
```

上の2つで、このリポジトリのファイルを LF で取り出し直します（lint が LF を求めるため。パソコン全体の git 設定は `core.autocrlf true` のまま）。未コミットの変更が無いときに打ってください。

```bash
cp -n .env.example .env
```

`.env` は手元の Supabase の開発用の値だけで動きます（`npx -y supabase@3.1.0 status -o env` が表示する `ANON_KEY`・`SERVICE_ROLE_KEY` と同じ値）。AI 関係のキーは空のままです。公開側（web）は service role の鍵が無くても動きます（プレビューを使うときだけ要ります。上の「外に出す前に」の項）。

```bash
SKIP_INSTALL_SIMPLE_GIT_HOOKS=1 pnpm install --frozen-lockfile
```

`SKIP_INSTALL_SIMPLE_GIT_HOOKS=1` で、コミットのたびに lint を自動で直す git のフックを入れません。

### 起動する（毎回）

1. **Docker Desktop を立ち上げる**（スタートメニューから）。画面の左下が「Engine running」になるまで待つ。
2. **Git Bash** で作業フォルダに移る。

   ```bash
   cd /c/DEV/takayama/mirai-gikai-takayama
   ```

3. Supabase を起動する（初回は Docker イメージの取得で数分かかる）。

   ```bash
   pnpm exec dotenv -e .env -- npx -y supabase@3.1.0 start -x vector
   ```

   `-x vector` で、ログ集め（analytics）の `vector` を外しています。Windows の Docker Desktop では `vector` が起動と停止をくり返すためです（Docker のポート 2375 を開けば動くが、その設定はしない）。アプリには影響しません。

4. **初回と、データを入れ直したいときだけ**：DB を作り直して、議案56件（9月33・12月23）（当時の件数）を入れる。

   ```bash
   pnpm exec dotenv -e .env -- npx -y supabase@3.1.0 db reset
   ```

   ```bash
   pnpm seed
   ```

   ```bash
   python takayama/scripts/verify_seed.py
   ```

   Windows では `python3` ではなく `python` と打ちます（`python3` は Microsoft Store が開くだけ）。
   DB の中身は Supabase を止めても残ります（`supabase stop` は既定でデータを残す）。2回目からはこの手順を飛ばせます。

5. アプリを起動する（このウィンドウは開いたままにする）。

   ```bash
   pnpm dev
   ```

   初めて起動したとき、Windows ファイアウォールの確認画面が出ることがあります。**「キャンセル」で構いません**（パソコンの中の localhost から開くだけなので）。

6. ブラウザで開く。
   - 公開側：http://localhost:3002 （議案の一覧は http://localhost:3002/bills ）
   - 管理画面：http://localhost:3001 （`admin@example.com` / `admin123456`。ローカル専用の値）

アプリを動かしたまま `pnpm seed` で入れ直したときは、Codespaces と同じく公開側のキャッシュを消してください。

```bash
set -a && . ./.env && set +a && curl -s -X POST http://localhost:3002/api/revalidate -H "Authorization: Bearer $REVALIDATE_SECRET"
```

### 止める

1. `pnpm dev` のウィンドウで **Ctrl+C**
2. Supabase を止める（データは残る）

   ```bash
   npx -y supabase@3.1.0 stop
   ```

3. Docker Desktop を終了する（タスクバー右下の Docker のアイコンを右クリック →「Quit Docker Desktop」）
4. （任意）WSL の仮想マシンも止めて、メモリを空ける（PowerShell でも可）

   ```bash
   wsl --shutdown
   ```

### PowerShell で打たない理由

Windows PowerShell 5.1 で `pnpm` を打つと、`pnpm.ps1` という PowerShell のスクリプト経由になり、引数の `--` が消えます。
そのため `pnpm exec dotenv -e .env -- npx ... start` が `npx start` のように崩れて動きません。手順は Git Bash（Git for Windows に付属）で打ってください。
PowerShell での打ち方は確かめていません。

---

## 次の定例会のデータを足す

いま入っている会期は、令和5年第2回臨時会（5月）・第3回定例会（6月）・第4回定例会（9月）・第5回定例会（12月）と、令和6年第1回定例会（3月）・第2回臨時会（5月）・第3回定例会（6月）・第4回定例会（9月）・第5回定例会（12月）と、令和7年第1回臨時会（1月）・第2回定例会（3月）・第3回臨時会（5月）・第4回定例会（6月）・第5回定例会（9月）・第6回定例会（12月）と、令和8年第1回臨時会（1月）・第2回定例会（3月）・第3回臨時会（5月）・第4回定例会（6月）・第5回定例会（9月）・第6回定例会（12月）です。会期ごとの件数は、サイトの「会期の一覧」と各会期のページで見られます。一般質問の答弁の要約が入っているのは、令和5年の6月・9月・12月と、令和6年の3月・6月・9月・12月と、令和7年の3月・6月・9月・12月と、令和8年の3月・6月・9月です（あとから出た訂正の入れ方は [takayama/README.md](takayama/README.md) の「あとから出た訂正」）。件数は、会期21・議案617・一般質問231・委員会の審査359、サイトマップの URL は929（2026-12-19、本番。議員の一覧と24人のページを足した）。
委員会の質疑の数には2つの数え方がある。委員会の審査の一覧と「AI で読む方へ」・`/llms.txt` は、一括審査の質疑をまとまりで1回と数える（18会期で4,173問。令和6年5月の臨時会は委員会の審査が無い）。DB の `exchange_count` を議案の行ごとに足すと、一括審査の質疑がまとまりの議案の数だけ重なる（6,749。令和5年12月の指定管理者の一括審査は、27件に57問、20件に26問が重なる）。
前の年（令和7年以前）の会期の入れ方（軽くする線、記者会見の PDF、特別委員会の付託）は [takayama/README.md](takayama/README.md) の「前の年（令和7年以前）の会期を足すとき」にあります。
変換の決まり（状態・経過の1行・タグ・出典など）は [takayama/README.md](takayama/README.md) にあります。
議員の一覧と議員ごとのページ（`/members`、2026-12-19 から。本番にも出ている）の索引も、同じ変換で作り直されます。会期を足したら、議員の表 `takayama/data/members/members.json` の会派（会期の slug）を足し、`python takayama/scripts/members_tool.py check` を通します（[takayama/README.md](takayama/README.md) の「議員」）。サイトマップの URL は929（904 に議員の一覧と24人）。

手順は Git Bash で打ちます（Windows では `python`、Codespaces では `python3`）。

1. 新しい会期の JSON を `takayama/data/` に置く。中身は書き換えない。ファイル名は、定例会なら `reiwa<年>-<月2けた>-teireikai.json`、臨時会なら `reiwa<年>-<月2けた>-rinjikai.json` にそろえる。
2. seed を生成して、JSON と照合する。

   ```bash
   python takayama/scripts/convert_sessions.py
   ```

   ```bash
   python takayama/scripts/verify_seed.py
   ```

   未対応の状態や区分が出てくると、変換はエラーで止まります（[takayama/README.md](takayama/README.md) の「次の定例会を足すとき」）。

3. DB に入れ直す（Docker Desktop と Supabase が起動していること）。**seed は DB の議案を全部消してから入れ直します**。管理画面で手で直した内容があれば消えます。

   ```bash
   pnpm seed
   ```

   DB の構造から作り直すときは、先に `pnpm exec dotenv -e .env -- npx -y supabase@3.1.0 db reset` を打ちます。

4. アプリが動いているときは、公開側のキャッシュを消す。

   ```bash
   set -a && . ./.env && set +a && curl -s -X POST http://localhost:3002/api/revalidate -H "Authorization: Bearer $REVALIDATE_SECRET"
   ```

   **議案番号は年をまたぐと重なります**（高山市は暦年ごとに1から振り直す。例：令和7年と令和8年の「認第１号」）。DB・変換・照合・seed は「会期と番号の組」で区別するので、そのまま入れられます。
   ただし、**管理画面の次の3つは議案番号だけを鍵にしているので、複数年のデータを入れた状態では使わない**（直していない）：
   - AI 収集の反映（`admin/src/features/ai-collection/server/actions/apply-drafts.ts`）：番号で議案を1件引くため、同じ番号が2件あると失敗するか、別の年の議案を書き換える
   - AI 収集に渡す既存の議案番号の一覧（`admin/src/features/ai-collection/server/loaders/get-existing-bill-names.ts`）：年の区別がない
   - 重複議案の統合（`admin/src/features/bills-merge/server/loaders/get-duplicate-groups.ts`）：別の年の同じ番号を「重複」とまとめてしまう

5. 画面で確かめる：`/sessions` に会期が並ぶ、会期ごとの一覧の件数、議案ページの状態の下の経過の1行、管理画面の議案の件数とタグの絞り込み。
6. 生成された `packages/seed/main/takayama-data.generated.ts` と JSON をコミットする。

---

## 本番に出す手順

web/public/google75a0fe9c6927b1d0.html は Google Search Console の確認用。消すと確認が外れる。

2026-12-13 にコードを読んで書き、同じ日にクラウドの DB（Supabase）に表とデータを入れて確かめた（公開の準備 第4段階）。サイトはまだ出していない（Vercel にはつないでいない）。分からない所は「要確認」と書いた。

### 1. 公開側（web）の環境変数

値はここに書かない。Vercel の画面で置く。**環境変数を変えたら、再デプロイが要る**（Vercel の文書：変えた値は前のデプロイには効かず、次のデプロイから効く。[Environment variables](https://vercel.com/docs/environment-variables)）。`NEXT_PUBLIC_` で始まるものは、ビルドのときに埋め込まれる。

| 区分 | 名前 | 何に使うか |
|---|---|---|
| 要る | `NEXT_PUBLIC_SUPABASE_URL` | クラウドの Supabase の URL。無いと起動しない（`web/src/lib/env.ts`） |
| 要る | `NEXT_PUBLIC_SUPABASE_ANON_KEY` | 匿名の鍵。公開側はこれだけで読む。無いと起動しない。新しい形の鍵（`sb_publishable_` で始まる）で動く（下の「鍵の形」） |
| 要る | `NEXT_PUBLIC_WEB_URL` | 本番の URL。OGP・サイトマップ・robots.txt・ホームの「ご自身の AI に貼る文」に出る。無いと `http://localhost:3000` になる |
| 要る | `REVALIDATE_SECRET` | `/api/revalidate`（キャッシュを消す）の合言葉。長い乱数にする。無いと `/api/revalidate` は 500 |
| **置いてはいけない** | `SUPABASE_SERVICE_ROLE_KEY` | RLS を通り越す鍵。公開側には渡さない（渡すとプレビュー `/preview/bills/[id]` が動くようになる。渡さなければ 404） |
| 任意 | `NEXT_PUBLIC_SEARCH_INDEXING` | `off` のときだけ検索エンジンに載せない |
| 任意 | `MAINTENANCE_MODE` | `on` のとき、メンテナンス中の表示（下の「本番のデータを入れ直す手順」） |
| 任意 | `SUPABASE_URL` | サーバーの側から Supabase を読む URL。無ければ `NEXT_PUBLIC_SUPABASE_URL` を使う（`packages/supabase/src/public.ts`） |
| 置かない | `BASIC_AUTH_USER`・`BASIC_AUTH_PASSWORD` | 正式に公開するなら使わない（上の「外に出すときにやること」） |
| 置かない | `AI_GATEWAY_API_KEY`・`LANGFUSE_*`・`CHAT_*`・`ADMIN_URL` | AI チャット・インタビュー・プレビューのためのもの。切ってあるので要らない |

`VERCEL_ENV` は Vercel が自分で置く（記録の名前に使うだけ）。

**鍵の形**（2026-12-13 に確かめた）：クラウドの鍵は新しい形（匿名 `sb_publishable_…`、service role `sb_secret_…`。JWT ではない）。`@supabase/supabase-js`（2.74.0）は、鍵を `apikey` と `Authorization: Bearer` の両方に同じ値で付ける。Supabase の文書（[API keys](https://supabase.com/docs/guides/api/api-keys)）では、新しい形の鍵は `apikey` に置き、`Authorization` に置けるのは `apikey` と同じ値のときだけ（前の形との互換）。なので web・seed は直さずに動いた。`verify_db.py` は鍵を JWT として読んでいたので、頭の `sb_publishable_`・`sb_secret_` でも見分けるように直し、新しい形の鍵は `apikey` だけに付ける。`sb_secret_` の鍵はブラウザから使うと断られる（同じ文書。`User-Agent` で見分ける）。

### 2. クラウドの DB（Supabase）

- マイグレーション（`supabase/migrations/`）だけを当てる。**`db reset` をしない**（`supabase/seed.sql` が流れ、開発用の管理者ログインが作られる）
- 当て方（2026-12-13 にこれで当てた。`supabase login`・`supabase link` は要らない）：手元だけのファイルに `SUPABASE_DB_URL`（Supabase の画面の Connect にある Session pooler の接続文字列。ポート 5432）を書き、Git Bash で

  ```bash
  pnpm exec dotenv -e <手元だけのファイル> -- sh -c 'npx -y supabase@3.1.0 db push --remote="$SUPABASE_DB_URL" --skip-vault --dry-run'   # 当たるものの一覧だけ
  pnpm exec dotenv -e <手元だけのファイル> -- sh -c 'npx -y supabase@3.1.0 db push --remote="$SUPABASE_DB_URL" --skip-vault --yes'
  ```

  - CLI 3.1.0 には `--db-url` が無い。接続文字列は `--remote=<url>` で渡す（`db push --help`）
  - `seed.sql` は `--include-seed` を付けたときだけ流れる。付けない（出力の `"seeds":[]` で確かめられる）
  - `--skip-vault`：`config.toml` の vault の値を書きに行かない（いまは vault を使っていない）
  - 接続文字列を打つコマンドに直接書かない（パスワードがコマンドの記録に残る）
  - 15本で約4秒。新しいマイグレーションを足したときも同じ打ち方（当たっていないものだけが当たる）
- Authentication の設定で、新しい利用者の登録（sign up）と匿名ログイン（anonymous sign-ins）を無効にする（`supabase/config.toml` は手元だけに効く）。2026-12-13 に、匿名の鍵で登録すると `signup_disabled`、匿名ログインは `anonymous_provider_disabled` で断られることを確かめた
- プロジェクトを作るときの「新しい表に API の権限を自動で付ける」「新しい表の RLS を自動で有効にする」：当てたあとの表ごとの RLS・匿名とログイン済みの権限は、手元の DB と同じだった。クラウドにだけ、RLS を自動で有効にするための関数 `public.rls_auto_enable()` とイベントトリガー `ensure_rls` がある（Supabase が作るもの。この関数は匿名の鍵で呼んでも動かない）

### 3. データを入れる

- 手元から seed で入れる。**service role の鍵は手元の環境にだけ置く**。ルートの `pnpm seed` は `.env`（手元の DB）を読むので使わず、手元だけのファイルを読ませて seed の package を直接流す（2026-12-13 にこれで入れた。2026-12-19 から、打ち方に `--sessions`・`--all` を足す。下の「本番のデータを入れ直す手順」）：

  ```bash
  pnpm exec dotenv -e <手元だけのファイル> -- sh -c 'echo "$SUPABASE_URL"; pnpm --filter @mirai-gikai/seed seed --sessions <会期の slug>'   # 流す前に、出た URL がクラウドのものかを見る。seed の1行目にも「★クラウド★」と出る
  ```

  - 要るのは `SUPABASE_URL` と `SUPABASE_SERVICE_ROLE_KEY` の2つ
  - クラウドの DB へは約5秒（2026-12-13。pnpm と tsx の起動を含む。手元の DB は約1.8秒）
  - 認証の利用者・ストレージには書かない（`packages/seed` は public の表を消して入れるだけ）
- 入れたあと、`verify_db.py` を**匿名の鍵**で流す（`VERIFY_SUPABASE_URL`・`VERIFY_SUPABASE_ANON_KEY`。`takayama/README.md`）。新しい形の鍵（`sb_publishable_`）でも動く
- キャッシュを消す：`curl -X POST https://<本番の URL>/api/revalidate -H "Authorization: Bearer $REVALIDATE_SECRET"`
- 議案は開発用に `published` で入れている。出してよいものだけが `published` になっているかを、入れる前に決める（上の「外に出すときにやること」）

### 4. Vercel

- Vercel が読むのは、**公開用のリポジトリ（tomato-hida/mirai-gikai-takayama）の `main`**。作業用のリポジトリはつながない
- 出すのは公開側（`web`）だけ。**管理画面（`admin`）は外に出さない**
- `web/vercel.json`：git からの自動デプロイは **`main` だけ**（`"deploymentEnabled": { "**": false, "main": true }`）。Vercel の文書（[Git configuration](https://vercel.com/docs/project-configuration/git-configuration)）：枝の名前は minimatch の書き方で、いくつかの決まりに当たるときは、1つでも `true` があれば出す。`**` と `main` を並べた例は文書に無いので、つないだ日に、`main` 以外の枝を push しても出ないことを**要確認**。`admin/vercel.json` は `false` のまま（管理画面は出さない）
- Vercel の画面で入れるもの（2026-12-13 に文書とリポジトリの作りから確かめた）：

  | 項目 | 値 | わけ |
  |---|---|---|
  | Root Directory | `web` | 出すのは `web`。`vercel.json` も `web` にある |
  | Include files outside the root directory in the Build Step | オン（2020年8月より後に作ったプロジェクトは、はじめからオン） | `web` が `packages/*`（`@mirai-gikai/supabase`・`shared`）を読む。`next.config.ts` の `turbopack.root` も `../` |
  | Framework Preset | Next.js | |
  | Install Command | 既定のまま（`pnpm-lock.yaml` を見て pnpm を使う。`lockfileVersion: '9.0'` は pnpm 9・10） | ワークスペースのルートから入れるかは文書に書いていない（**要確認**。最初のビルドの記録で見る）。うまくいかなければ `pnpm install --filter web...` を試す |
  | Build Command | 既定のまま（`web/package.json` の `build` ＝ `next build --turbopack`） | ルートの `build`（`dotenv -e .env`）は使わない。`web` のビルドは `.env` も `dotenv` も読まない（2026-12-13 に、2つの環境変数だけでビルドできた） |
  | Node.js Version | 24.x | `web/package.json` の `engines.node` が `24.x`。文書では `engines` が画面の設定より勝つ。Code Check も Node 24・pnpm 10 |
  | 環境変数 | 上の「1. 公開側（web）の環境変数」 | |

- 関数の置き場所（リージョン）：文書では Hobby（無料）は「1つのリージョン」まで、既定は `iad1`（米国東部）。東京は `hnd1`。Hobby で `hnd1` を選べるかは、文書に書いていない（**要確認**）。入れるなら `web/vercel.json` に `"regions": ["hnd1"]`（まだ入れていない。とまとが決める）。DB が東京にあるので、`iad1` のままだと DB への往復が太平洋を渡る
- テンプレートにあった Vercel へのデプロイの workflow（`.github/_disabled/deploy_web.yml`）は止めたまま。使わない
- 関数の応答は 4.5MB まで（ストリーミングの応答は別。[Functions limitations](https://vercel.com/docs/functions/limitations)）。いちばん大きい議案の詳細は約2.6MB（2026-12-13、`next start` で測った。応答はストリーミング）

### 5. 公開の日の順番

1. 公開用のリポジトリを公開に切り替える（とまとが行う）
2. サイトを出す（Vercel）
3. 高山市議会事務局に知らせる
4. リンク集に申請する

### 6. 本番のページを取って比べる（抜き取り。2026-12-19 運用 第3段階から）

**本番の全ページは、ふだん取らない。** 本番のページを開くと、そのページの読み取りの結果が Vercel の覚える仕組み（Runtime Cache）に書き込まれ、無料の枠（30日で20万単位）を使う（下の「枠の見方」）。2026-12-18〜19 に、全ページの取得と revalidate をくり返して、枠の75%を使った。

`takayama/scripts/capture_site.py`（2026-12-19）。**本番に向けると、ふだんは抜き取り**（決まった40〜60ページ。打つたびに同じページ）。

```bash
python takayama/scripts/capture_site.py capture <スクラッチ>/before                        # 本番：抜き取り（約30ページ）
python takayama/scripts/capture_site.py capture <スクラッチ>/before --sessions <slug>,<slug>  # 入れた会期の一覧・議案（10まで）・一般質問（5まで）を足す
python takayama/scripts/capture_site.py compare <スクラッチ>/before <スクラッチ>/after
python takayama/scripts/capture_site.py capture <スクラッチ>/local --base http://localhost:3002   # 手元の next start：全ページ
```

- 抜き取りで取るもの：ホーム・会期の一覧・議案・一般質問・委員会の審査の一覧・よくある質問・「AI で読む方へ」・`/llms.txt`・`/sitemap.xml`・検索、いちばん大きい議案2つ（令和6年3月の議第39号、令和5年9月の認第1号）、でたらめな id の議案（404）、サイトマップの並びのはじめ・まんなか・おわりの会期の一覧、決まった間隔の議案8つ・一般質問4つ。`--sessions` の分を足しても60ページまで
- **本番の全ページは `--all --use-cache-quota` のときだけ。** とまとさんの了承があるときだけ打つ。`--all` だけだと、ページの数と枠のことを出して、何も取らずに終わる（終了コード2）。打ったら、進行メモの「本番の全ページを取った日と回数（直近30日）」に書く
- 手元（localhost）に向けたときは、いままでどおり全ページ。コードを直したときの「全部同じか」は、手元で見る
- 終わりに「取った回数」を出す（取り直しを含む）。本番から取ったページの数は、報告に書く
- **同時に取るのは2つまで**（道具の中で決めてあり、上げられない。2026-12-19 に同時に6つで取ったあと、本番が遅くなったため）。1ページごとに60秒で時間切れ、時間切れ・5xx は3回まで取り直す。**5xx が続けて3ページで出たら、取るのをやめて「本番の調子がおかしい」と出す**（終了コード3）。そのときは重ねて取りにいかず、下の「本番がおかしいとき」へ
- 取ったものは、リポジトリの外（スクラッチ）に置く
- 比べると、取ったページの増減・サイトマップの URL の増減・状態の番号の違い・字の違うページを、「ホームのランダムなカード」「会期の並び」「数字の幅」「title の場所だけ」「そのほか」に分けて数える。違いが「ホームのランダムなカード」（と「同じ」）だけなら終了コード0
- 時間：手元の `next start` で 906 ページが11〜16秒。本番の抜き取りは1分ほど

### 7. 出すときに、本番を取る・revalidate を呼ぶか

| 出すもの | 本番を取る | revalidate |
|---|---|---|
| README・道具・試しだけ（ページに出ないもの） | 取らない | 呼ばない |
| コード（web）を直した | 手元で全ページを比べてから出す。本番は、出す前と出したあとに抜き取りだけ | 呼ばない（データは変わっていない） |
| データ（seed）を入れた | 抜き取りと、入れた会期（`--sessions`） | **1回だけ**。Vercel のデプロイが終わってから（データだけのときはデプロイが無いので、照合のあとすぐ） |

- **コードを出したあとは、Vercel のデプロイが終わったのを見てから**、本番を取る・revalidate を呼ぶ。終わったかは、公開用のコミットの状態で見る：`gh api repos/tomato-hida/mirai-gikai-takayama/commits/<公開用のコミット>/statuses --jq '.[] | select(.context=="Vercel") | .state'` が `success` になったら終わり（`pending` のあいだは、前のデプロイが出ている）。2026-12-19 に、終わる5秒前に revalidate を呼んで、もう一度呼ぶことになった
- コードを出すと、覚えた中身の一部（直した関数の分）は、revalidate を呼ばなくても、開かれたときに書き直しになる（覚える鍵に、関数の字が入るため）

### 枠の見方（Vercel の Runtime Cache）

- 見る場所：Vercel の画面の Usage（とまとさんが見る。Claude Code は見ない）。**Runtime Cache Writes**（無料は30日で20万単位。1単位は8KB の書き込み）と Runtime Cache Reads（100万単位）
- 数え方：直近30日。2026-12-18〜19 に使った分は、30日たつ **2027-01-17〜18 ごろ**まで残る
- 覚える時間は30日（`web/src/lib/cache-tags.ts` の `DATA_CACHE_REVALIDATE_SECONDS`。`takayama/README.md` の「公開側の覚える時間」）。データは seed でしか変わらず、seed のあとの revalidate で消える
- おおよその数（手元で数えた。2026-12-19）：**全ページを空のところから1回取ると、約3,900単位**（約22MB。直す前は約4,700）。revalidate のあとは、開かれたページから書き直しになる（全部開かれると、同じく約3,900）。抜き取り1回は約400単位まで（大きい議案2つで約100）
- **75% のメール**が来たら：本番の全ページを取らない。revalidate は、データを入れたときの1回だけ。Usage の数を進行メモに書く
- **100% のメール**が来たら：無料のときは、払いにはならず、**残りの期間（多くは30日まで）、覚える仕組みが止まる**（[Vercel の文書：Runtime Cache](https://vercel.com/docs/runtime-cache)・[Hobby](https://vercel.com/docs/plans/hobby)）。止まると、ページを開くたびに DB を読む（遅くなるが、出る）。そのあいだは、データの入れ直しを急がない・本番を取らない。とまとさんが、待つか、プランを変えるかを決める

---

## 本番のデータを入れ直す手順

### いまの手順（2026-12-19 から：足した・直した会期の分だけ入れる）

seed は、**指した会期の行だけ**を生成物のとおりにする（`pnpm seed --sessions <slug>,…`）。ほかの会期の行には触らないので、前からある会期のページは入れ直しのあいだも欠けない。作りは `takayama/README.md` の「seed の作り」。下の `<手元だけのファイル>` は、クラウドの `SUPABASE_URL`・`SUPABASE_SERVICE_ROLE_KEY` を書いた手元だけのファイル（開かない・表示しない。`dotenv -e` で読ませるだけ）。

0. **入れる前の本番を取っておく（抜き取り）**：`python takayama/scripts/capture_site.py capture <スクラッチ>/before --sessions <入れる会期>`（上の「6. 本番のページを取って比べる」。新しく足す会期は、まだサイトマップに無いので `--sessions` に書かない）
1. **違う会期を出す**：進行メモの「本番の DB に入っている生成物」のコミットと、いまの生成物を比べる

   ```bash
   pnpm seed:plan --from <本番の DB に入っている生成物のコミット>
   ```

   最後の行に、そのまま打てる `pnpm seed --sessions …` が出る。「`--all` で入れ直す」と出たとき（会期が消えた・slug が変わった・あるタグの中身が変わった）は、下の「全部入れ直す（`--all`）」へ
2. **`--sessions` で入れる**（出た slug をそのまま）

   ```bash
   pnpm exec dotenv -e <手元だけのファイル> -- sh -c 'echo "$SUPABASE_URL"; pnpm --filter @mirai-gikai/seed seed --sessions <slug>,<slug>'
   ```

   1行目の「向き先：★クラウド★（…）」を見る。終わりに、会期ごとの足した・上書きした・消した行の数、束・やり直しの数、秒数が出る。**途中で止まったら、同じ打ち方でもう一度流す**（DB を読み直して、残りを入れる。何度流しても同じ結果）
3. **verify_db（全体。クラウドに向けて、匿名の鍵で）**：`python takayama/scripts/verify_db.py`（`VERIFY_SUPABASE_URL`・`VERIFY_SUPABASE_ANON_KEY`。1行目に「★★ クラウド ★★」と出ることを見てから読む）。会期を指した確かめ（`--sessions`）は速いが、本番に入れたあとは全体を流す
   - **照合が、指していない会期の違いで NG になったら**（指し漏れ、または前の生成物の控えの誤り）、その会期も `--sessions` で指して流し直し、もう一度全体の照合を流す
   - **照合が、比べる前に読めずに止まったとき**（「照合できず（読めなかった…）」、終了コード3。読み取りは自分で3回まで読み直している）：少しおいて（1分ほど）**1回だけ**流し直す。それでも読めなければ戻す（下の「戻すとき」）
   - **照合が中身の違いで NG のとき**（「照合 NG」、終了コード1）：原因を探す前に、すぐ戻す
4. **revalidate を1回だけ**：`curl -X POST https://<本番の URL>/api/revalidate -H "Authorization: Bearer $REVALIDATE_SECRET"`（覚えた中身が全部消え、開かれたページから書き直しになる。くり返し呼ばない）
5. **本番を比べる（抜き取り）**：`capture_site.py capture <スクラッチ>/after --sessions <入れた会期>` で取り、`capture_site.py compare <スクラッチ>/before <スクラッチ>/after`。変わったのが、ホームのカードと、入れた会期のページ（と `/llms.txt` の数・日付）だけかを見る。**全ページは取らない**
6. **進行メモの「いまの状態」の「本番の DB に入っている生成物：作業用 `…`」を、いま入れた生成物のコミットに書き直す**（次の `seed:plan --from` に使う。本番に入れるたびに書き直す）

**戻すとき**：前の生成物（いまの本番と同じもの。進行メモの控えのコミット）を `packages/seed/main/takayama-data.generated.ts` に一時的に置き、さっき入れた会期を `--sessions` で入れ直す（新しく足した会期は、前の生成物に無いので指せない。`--all` で戻す）。それで駄目なら、前の生成物のまま `--all`。戻したら、前の生成物を置いたまま verify_db（全体）を流し（比べる相手が前の生成物になる）、生成物を元に戻してから `/api/revalidate` を呼ぶ。

**全体を入れ直す（`--all`）**：手元を作り直すとき、`seed:plan` が「`--all` で」と出したとき、戻すとき。`pnpm --filter @mirai-gikai/seed seed --all`（手元は `pnpm seed` だけでも `--all`）。表を全部消してから入れるので、入れ終わるまで（21会期でクラウドに約22秒）本番が半端に見える。下の A・B は、そのときの記録。

**手元の秒数**（2026-12-19、手元の DB。「全体」は pnpm と tsx の起動を含む）：`--all`（21会期）全体3.8秒・束36（消してから入れ終わるまで1.9〜2.1秒）、`--sessions reiwa5-05-rinjikai`（議案12、いちばん小さい）全体1.7秒・束4（seed の中で0.1秒）、`reiwa5-09-teireikai`（認第1号のある会期）2.1秒・束7（0.2〜0.3秒）、`reiwa6-03-teireikai`（議案62・審査46）2.2秒・束7（0.4秒）、`reiwa5-12-teireikai`（議案72・審査69、行の数ではいちばん大きい）2.2秒・束11（0.6秒）。クラウドでの秒数は、まだ測っていない

### 全部入れ直す形の記録（2026-12-13〜2026-12-19）

2026-12-13 に手元で測った数をもとに書いた。**メンテナンス表示を使う形（A）と、使わずに夜にそのまま入れ直す形（B）のどちらにするかは、とまとが決める。**（2026-12-19 からは、上の「いまの手順」で `--sessions` を使う。A・B は `--all` のときのもの）

#### 測った数（手元の DB・`next start`、2026-12-13）

- `pnpm seed`（表を全部消してから入れ直す）は、手元の DB で **約1.8秒**（3回で 1.7〜2.4秒。会期12・議案292・一般質問122・委員会の審査142）。クラウドの DB に手元から入れると **約5秒**（2026-12-13、pnpm と tsx の起動の約0.5秒を含む）。会期13・議案331・一般質問137・委員会の審査175では **約6.8秒**（2026-12-16）。会期14・議案361・一般質問152・委員会の審査198では **約7.8秒**（2026-12-16）。会期15・議案384・一般質問168・委員会の審査210では **約10.7秒**（2026-12-17。始めと終わりの時刻を seed の前後で取ったもので、pnpm と tsx の起動を含む）。会期16・議案397・一般質問168・委員会の審査210では **約7.6秒**（2026-12-17、同じ取り方）。会期17・議案459・一般質問183・委員会の審査256では **約12.3秒**（2026-12-17、同じ取り方）。会期18・議案531・一般質問199・委員会の審査325では **約17.3秒**（2026-12-18、同じ取り方）。会期19・議案568・一般質問215・委員会の審査350では、束に分けて入れる形で **約14.2秒**（2026-12-18、同じ取り方。束34・やり直し0。消してから入れ終わるまで12.9秒）。会期20・議案605・一般質問231・委員会の審査359では **約22.8秒**（2026-12-18、同じ取り方。束35・やり直し0。消してから入れ終わるまで21.2秒。その前に1回で送る形で流したときは、一般質問の所で Cloudflare の Error 524 になり止まった）。会期21・議案617・一般質問231・委員会の審査359では **約23.5秒**（2026-12-19、同じ取り方。束36・やり直し0。消してから入れ終わるまで22.2秒。入れた直後の `verify_db.py` は、1回目が委員会の審査を読む所で 500（statement timeout）になり、約40秒あとの2回目で照合 OK）。入れ直しの途中に崩れたページが出る時間も、そのぶん長くなる
- 入れ直しの途中に開いたときに出るもの：
  - **キャッシュがあるとき**（公開側は DB の読み取りを最大10分持つ）：ホーム・議案の一覧・議案の詳細は、入れ直しの前の中身のまま。`/llms.txt`（キャッシュを持たない）だけ、一瞬「委員会の審査の読み方」の節が無いもの（委員会の審査がまだ0件の間）が出た
  - **キャッシュが無いとき**：一瞬、議案の無いホーム・議案の無い一覧（状態は 200）、議案の詳細の 404、本文と委員会の審査の無い詳細が出た。どれも1秒ほどで、入れ終わると元に戻る
- 議案と一般質問の詳細の URL は、入れ直しの前と後で同じ（2026-12-13 から。`takayama/README.md` の「議案と一般質問の id」）。キャッシュに残った古いページのリンクも切れない
- 入れ直したあとは、必ずキャッシュを消す（`/api/revalidate`）。消さないと、10分まで前の中身が出る。手元では、前の入れ直しのキャッシュが残っていて、会期ごとの委員会の一覧が 404 になったことがある（id が変わる前のキャッシュ）

#### 束に分けて入れる（2026-12-18 から）

- 令和5年9月を足した seed をクラウドに流したとき、一般質問を1回の要求（約8.3MB）で送ったところで、Supabase の前の Cloudflare が時間切れ（Error 524）を返して止まった。そのため seed は、どの表も**束に分けて入れる**（`packages/seed/shared/batch.ts`）
  - 1回の要求が、行を JSON にした大きさで**約1MB を超えない**ように分ける。1行で1MB を超えるものは、その1行で1束（いまいちばん大きい行は、令和7年3月の議第40号の審査で約0.75MB）
  - 束ごとに「表・束の番号・件数・大きさ」をログに出す。終わりに「束の数・やり直しの数・いちばん大きい要求・消してから入れ終わるまでの秒数」を出す（21会期で束36、手元で約2.1秒）
  - 入れる行は、表を消す前に全部組み立てる（消してから入れ終わるまでの時間を短くするため）。`--sessions` のときも、束・やり直しは同じ（やり直しは、同じ upsert をもう一度送る）
  - 入れ終わったら、表ごとに行の数が送った数と同じかを数えて確かめる
- **束が失敗したとき**：2秒・5秒・10秒と間をあけて、3回までやり直す。やり直しは、表のキーで重なりを飛ばす形（upsert の ignoreDuplicates）で送るので、時間切れでも相手の側では入っていた行が2回入ることはない（会期・タグ・委員会の審査の id は seed の側で決める。2026-12-19 から UUID v5）
  - それでも駄目なら、「（表）: 束 N/M が、やり直しても入りませんでした。入ったのは X 件のうち Y 件目まで…」と出して、終了コード1で止まる。**このとき DB は入れかけ**（その表より前の表は入っていて、その表は途中まで、あとの表は空）
- **戻し方**：前の生成物（いまの本番と同じもの）を `packages/seed/main/takayama-data.generated.ts` に一時的に置いて、同じ seed をもう一度流す（表を全部消してから入れ直すので、入れかけの状態からでも戻る）。流し終わったら、前の生成物を置いたまま `verify_db.py` を匿名の鍵で流し（比べる相手が前の生成物になる）、生成物を元に戻してから `/api/revalidate` を呼ぶ

#### A. メンテナンス表示を使う

1. Vercel の環境変数 `MAINTENANCE_MODE` を `on` にして、**再デプロイする**（Vercel の文書：環境変数を変えても、前のデプロイには効かず、次のデプロイから効く。[Environment variables](https://vercel.com/docs/environment-variables)）。公開側のすべてのページ（`/llms.txt`・サイトマップを含む）が 503 と「ただいま、データを入れ替えています。」になる。`/api/revalidate` だけは動く
2. 手元から seed で入れる（上の「本番に出す手順」の 3）
3. `verify_db.py` を匿名の鍵で流す
4. `MAINTENANCE_MODE` を消して（または `on` 以外にして）、もう一度再デプロイする
5. キャッシュを消す（`/api/revalidate`）

再デプロイが2回要るので、表示が出ている時間は、ビルドの時間2回分（手元の `next build` は約26秒。Vercel では**要確認**）と、入れ直しの時間になる。

#### B. メンテナンス表示を使わず、夜にそのまま入れ直す

1. 開く人の少ない時間に、手元から seed で入れる（上の「本番に出す手順」の 3）
2. `verify_db.py` を匿名の鍵で流す
3. キャッシュを消す（`/api/revalidate`）

入れ直しの間（手元の DB では2秒ほど、クラウドでは5秒ほど）は、キャッシュのあるページは前の中身のまま、キャッシュの無いページは上の「キャッシュが無いとき」のものが出ることがある。

---

## 本番がおかしいとき

議案のページが 404 になる・ヘッダーの会期の並びが無い・一覧が空、のとき。次の順に見る。

1. **DB の中身を、匿名の鍵で読む**：`python takayama/scripts/verify_db.py`（クラウドに向けて。「照合 OK」なら DB は正しい）。読めずに止まった（終了コード3）なら、Supabase が遅い・届かない。少しおいて1回だけ流し直す
2. **DB が正しければ、`/api/revalidate` を1回呼ぶ**（覚えた中身を消す）。そのあと、おかしかったページを開き直す。確かめは `capture_site.py` の抜き取りで（全ページは、とまとさんの了承があるときだけ）
3. **それでも駄目なら**：Vercel の関数のログと、Supabase の画面の状態を、とまとが見る（画面の設定は変えない）。DB が正しくないなら、「本番のデータを入れ直す手順」の「戻すとき」

**2026-12-19 の例**：2時40分〜54分、本番が遅くなり（`/llms.txt` が90秒かかって 500）、そのあと議案の詳細ページ503件が 404、すべてのページでヘッダーの会期の並びが欠けた。DB は正しく、revalidate で戻った。読めなかった結果を、データのキャッシュが「無い」として覚えていたため。運用 第2段階で、読めなかった結果は覚えない形に直した（`takayama/README.md` の「公開側の読み取りの決まり」）。いまは、DB を読めないあいだは「いま読み込めません」（500）が出て、Supabase が戻れば revalidate なしで元に戻る（前に覚えた中身があるページは、そのまま出続ける）。

---

## AIチャットを動かしたいとき

高山市版では、APIキーを置かないため AIチャットを無効にしています（`web/src/config/site.config.ts` の `features.aiChat: false`）。動かす場合に必要なものは次のとおりです。**キーの値はこのリポジトリに書かないこと。**

| 用途 | 環境変数 | 必須か |
|---|---|---|
| AIチャット（Vercel AI Gateway 経由。モデルは `openai/gpt-4o`） | `AI_GATEWAY_API_KEY` | 必須 |
| プロンプト管理・LLM の記録（Langfuse） | `LANGFUSE_PUBLIC_KEY`、`LANGFUSE_SECRET_KEY` | 任意（チャットの指示文はコードの中にある） |
| 管理画面の議案サムネイル画像の生成 | `OPENAI_API_KEY` または `GOOGLE_AI_API_KEY` | 任意（注意：dall-e-2 のほかは本文（content）だけを AI に渡すが、高山市版の本文は出典のリンク一覧だけで、議案の説明の文を含まない） |
| チャットの利用額の上限（USD） | `CHAT_DAILY_USER_COST_LIMIT_USD` など | 任意（未設定なら既定値） |

設定する場所は次のどちらかです。

- **Codespaces のシークレット**（おすすめ）：GitHub の Settings → Codespaces → Secrets に登録し、このリポジトリに許可する。Codespace の環境変数として入り、`.env` の空の値より優先されます。
- **`.env`**：Codespace の中の `.env` に書く。`.env` は `.gitignore` でコミット対象から外れています。

キーを置いたら、`features.aiChat` を `true` にします。外部のサービスに送信が発生し、料金がかかることに注意してください。

---

## 止めている自動処理・AI 向けの設定

- GitHub Actions は `code_check.yml`（lint・型チェック・ビルド・単体テスト）だけを残しています。secrets は使わず、Supabase も起動しません。止めたものは [.github/_disabled/README.md](.github/_disabled/README.md) に一覧があります。
- テンプレートにあった AI ツールの設定・スキル・フックは [docs/upstream-ai-tools/](docs/upstream-ai-tools/README.md) に移してあり、読み込まれません。
- Codespaces では、`pnpm install` のときに git の pre-commit フック（`lint:fix` の自動実行）を入れないようにしています（`SKIP_INSTALL_SIMPLE_GIT_HOOKS`）。
- AI エージェント向けのルールは [AGENTS.md](AGENTS.md) です。
