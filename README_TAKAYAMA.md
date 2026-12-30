# みらい議会＠高山市：動かす人・運用する人のための文書

この文書は、手元で動かす人と、データを足す・本番に出す人のためのものです。サイトの説明は [README.md](README.md) にあります。

最終更新：2026-12-26

## 目次

- [これは何か（リポジトリの形）](#これは何かリポジトリの形)
- [作り（2本の道）](#作り2本の道)
- [いまテンプレートと違う所](#いまテンプレートと違う所)
- [手元の Windows パソコンで起動する](#手元の-windows-パソコンで起動する)
- [次の会期のデータを足す](#次の会期のデータを足す)
- [議員のページの作り](#議員のページの作り)
- [本番に出す手順](#本番に出す手順)
- [本番のデータを入れ直す手順](#本番のデータを入れ直す手順)
- [本番がおかしいとき](#本番がおかしいとき)
- [守っていること](#守っていること)
- [AIチャットを動かしたいとき](#aiチャットを動かしたいとき)
- [止めている自動処理・AI 向けの設定](#止めている自動処理ai-向けの設定)
- [前の記録](#前の記録)

---

## これは何か（リポジトリの形）

- サイトの説明、公式のものでないこと、ライセンスは [README.md](README.md) にあります。
- リポジトリは2つあります。
  - 作業用：`tomato-hida/mirai-gikai-takayama-work`（非公開、ブランチ `takayama`）。市の資料の PDF の写しと、作業の履歴を持ちます。
  - 公開用：`tomato-hida/mirai-gikai-takayama`（ブランチ `main`）。作業用のコミットから `takayama/scripts/sync_public.py` で写したもので、履歴は持ちません。外すものは `takayama/public-export.exclude` に書いてあります（[takayama/README.md](takayama/README.md) の「公開用の写し」）。
- 公開用を分けているのは、市の資料の PDF の写しを公開の場所に置かないためです（高山市議会事務局の回答、2026年12月11日）。作業用は履歴に PDF の写しがあるので、公開にしません。
- テンプレート [bakumon-mirai/local-mirai-gikai](https://github.com/bakumon-mirai/local-mirai-gikai)（`main`、コミット `9ad44f3`）を `git clone` で取り込んで作りました。GitHub の Fork ではありません。
- 直すのは作業用だけです。公開用のフォルダで直接ファイルを直しません（次に写すときに消えます）。

## 作り（2本の道）

- **コード**：パソコン → GitHub（作業用の `takayama` → 写して公開用の `main`）→ Vercel。Vercel は公開用の `main` を読み、push で出し直します（`web/vercel.json` で、git からの自動の出し直しは `main` だけ）。出すのは公開側（`web`）だけで、管理画面（`admin`）は出しません。
- **データ**：パソコン → Supabase。`takayama/data/` などのデータを `takayama/scripts/convert_sessions.py` で `packages/seed/main/takayama-data.generated.ts` に変換し、`pnpm seed` で DB に入れます。
- サイトは、ページが開かれたときに Supabase を匿名の鍵で読み、読んだものを覚えます。覚える時間は30日です（`web/src/lib/cache-tags.ts` の `DATA_CACHE_REVALIDATE_SECONDS`）。データは seed でしか変わらないので、seed のあとに `/api/revalidate` を1回呼んで、覚えたものを消します。
- DB を読めなかったときは、「無い」として覚えず、「いま読み込めません」（500）を出します（[takayama/README.md](takayama/README.md) の「公開側の読み取りの決まり」）。
- 公開側（web）の環境変数の名前：`NEXT_PUBLIC_SUPABASE_URL`・`NEXT_PUBLIC_SUPABASE_ANON_KEY`・`NEXT_PUBLIC_WEB_URL`・`REVALIDATE_SECRET`（ほかは下の「本番に出す手順」の 1）。値はリポジトリに書きません。

## いまテンプレートと違う所

| 何 | いまの形 | 主な場所 |
|---|---|---|
| 名前・配色・ロゴ・免責の文 | 高山市版の名前と焦茶の配色。フッターに免責の文と、もとにしたもの（みらい議会・テンプレート）へのリンク | `web/src/config/site.config.ts`、`web/src/app/globals.css`、`web/src/components/layouts/footer/` |
| 議案 | 会期と議案番号の組で一意（高山市は暦年ごとに番号を1から振り直す）。状態の札の下に、上程・付託・結果の1行。「やさしい版」と「くわしい版」 | `takayama/data/*.json`、`takayama/scripts/convert_sessions.py` |
| 一般質問 | 通告の項目は原文のまま、答弁は会議録をもとにした要約。原文の列は匿名の鍵では読めない | `takayama/data/*.questions.json`、`takayama/answers/` |
| 委員会の審査 | 議案ごとの表 `bill_committee_reviews`（論点・問いと答弁の要約・委員間討議・採決）。議案のページの欄と、会期ごとの一覧 `/sessions/<slug>/committee-reviews`。テンプレートの委員会の機能（`/committees`）は切ったまま | `takayama/committee/`、`web/src/features/bill-committee-review/` |
| 議員のページ | 一覧 `/members` と `/members/<氏名>`。DB の表は足していない（下の「議員のページの作り」） | `takayama/data/members/`、`web/src/features/members/` |
| 「AI で読む方へ」と `/llms.txt` | 同じ文言を1か所に持ち、会期名・最終更新日・会期ごとと議員ごとの入口の数を DB から出す | `web/src/features/ai-readers/` |
| 読めなかったときの扱い | DB を読めなかった結果を覚えない。ページは「いま読み込めません」（500） | `packages/supabase/src/read-guard.ts` |
| 覚える時間 | 30日。seed のあとの `/api/revalidate` で消す | `web/src/lib/cache-tags.ts` |
| seed の形 | 変換で作った生成物を入れる。会期を指して入れる `--sessions` と、全部入れ直す `--all`。議案と一般質問の id は中身から決まる UUID v5（入れ直しても URL が変わらない） | `packages/seed/main/run.ts`、[takayama/README.md](takayama/README.md) の「seed の作り」 |
| 公開側の読み取り | 匿名の鍵だけで読む。読めるのは、決まり（RLS）で読むだけを許した表だけ | `packages/supabase/src/public.ts`、`supabase/migrations/` |
| 切ってある機能 | AI チャット・AI インタビュー・記者会見・テンプレートの委員会・チームみらいの紹介（`features` の `aiChat`・`aiInterview`・`pressConferences`・`committeeMinutes`・`showTeamMiraiSection` が `false`）。切ってある機能の API と Server Action は断る | `web/src/config/site.config.ts` |
| 外部のスクリプト・フォント | 外部のスクリプトは読み込まない。フォントは Fontsource のパッケージから、同じサイトで配る | `web/src/app/layout.tsx` |

これまでの変更の、日付つきの記録は [docs/20261219_高山版の記録_テンプレートからの変更点と外に出す前の確かめ.md](docs/20261219_高山版の記録_テンプレートからの変更点と外に出す前の確かめ.md) に移しました。

---

## 手元の Windows パソコンで起動する

2026-12-01 にこの手順で起動を確かめ、2026-12-19 にも同じ打ち方で Supabase の起動・`next build`・`next start` を動かしました（Windows 11 Home、Node.js 24.22.3、pnpm 10.34.9）。

### 入っているもの

| もの | 入れ方 | 外し方 |
|---|---|---|
| WSL（Linux は入れない。Docker 自身の `docker-desktop` だけ） | `winget install --id Microsoft.WSL`（管理者）→ `wsl --install --no-distribution` | `wsl --uninstall` |
| Docker Desktop（パソコン起動時に自動で立ち上がらない設定） | `winget install --id Docker.DockerDesktop`（管理者） | `winget uninstall --id Docker.DockerDesktop` |
| Node.js 24（`web/package.json` の `engines.node` が `24.x`） | `winget install --id OpenJS.NodeJS.24`（管理者） | `winget uninstall --id OpenJS.NodeJS.24` |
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

`.env` は手元の Supabase の開発用の値だけで動きます（`npx -y supabase@3.1.0 status -o env` が表示する `ANON_KEY`・`SERVICE_ROLE_KEY` と同じ値）。AI 関係のキーは空のままです。公開側（web）は service role の鍵が無くても動きます（プレビューを使うときだけ要ります）。

```bash
SKIP_INSTALL_SIMPLE_GIT_HOOKS=1 pnpm install --frozen-lockfile
```

`SKIP_INSTALL_SIMPLE_GIT_HOOKS=1` で、コミットのたびに lint を自動で直す git のフックを入れません（入れたときは、コミットのときに `lint-staged` が `lint:fix` を流します）。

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

   Supabase CLI は、テンプレートの CI と同じ 3.1.0 に固定しています。`-x vector` で、ログ集め（analytics）の `vector` を外しています。Windows の Docker Desktop では `vector` が起動と停止をくり返すためです。アプリには影響しません。

4. **初回と、データを入れ直したいときだけ**：DB を作り直して、全部の会期を入れる（手元では、`pnpm seed` に何も書かなければ `--all`。表を全部消してから入れます）。

   ```bash
   pnpm exec dotenv -e .env -- npx -y supabase@3.1.0 db reset
   ```

   ```bash
   pnpm seed
   ```

   ```bash
   python takayama/scripts/verify_seed.py
   ```

   ```bash
   python takayama/scripts/verify_db.py
   ```

   Windows では `python3` ではなく `python` と打ちます（`python3` は Microsoft Store が開くだけ）。`verify_db.py` は、向き先を書かなければ手元の DB を読みます（1行目に「【手元】」と出ます）。
   DB の中身は Supabase を止めても残ります（`supabase stop` は既定でデータを残す）。2回目からはこの手順を飛ばせます。

5. アプリを起動する（このウィンドウは開いたままにする）。

   ```bash
   pnpm dev
   ```

   初めて起動したとき、Windows ファイアウォールの確認画面が出ることがあります。**「キャンセル」で構いません**（パソコンの中の localhost から開くだけなので）。

6. ブラウザで開く。
   - 公開側：http://localhost:3002 （ポートは `.env` の `WEB_PORT`、無ければ 3002）
   - 管理画面：http://localhost:3001 （`ADMIN_PORT`、無ければ 3001。ログインは `supabase/seed.sql` が作る開発用の利用者 `admin@example.com` / `admin123456`。手元だけの値）

アプリを動かしたまま `pnpm seed` で入れ直したときは、公開側の覚えたものを消してください（消さないと、30日まで前の中身が出ます）。

```bash
set -a && . ./.env && set +a && curl -s -X POST http://localhost:3002/api/revalidate -H "Authorization: Bearer $REVALIDATE_SECRET"
```

### 本番に近い形で確かめる（`next build`・`next start`）

コード（web）を直したときは、本番と同じ作りで動かして、全ページを直す前と後で比べます（本番の全ページは取らないため。下の「本番に出す手順」の 5）。

```bash
cd web && ../node_modules/.bin/dotenv -e ../.env -- npx next build
```

```bash
../node_modules/.bin/dotenv -e ../.env -- npx next start --port 3002
```

```bash
python takayama/scripts/capture_site.py capture <スクラッチ>/before --base http://localhost:3002   # リポジトリの直下で。手元に向けると全ページ
```

直したあとに、ビルドし直して `<スクラッチ>/after` に取り、`python takayama/scripts/capture_site.py compare <スクラッチ>/before <スクラッチ>/after` で比べます。`web/.next` は、そのとき向けた DB の URL と鍵を埋め込んだビルドになります。

### 止める

1. `pnpm dev`（または `next start`）のウィンドウで **Ctrl+C**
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

Codespaces での起動は、12月に確かめた手順を [docs/20261219_高山版の記録_Codespacesで起動する.md](docs/20261219_高山版の記録_Codespacesで起動する.md) に残してあります。いまは手元で動かしています。

---

## 次の会期のデータを足す

いま入っている会期と件数は、サイトの「AI で読む方へ」と「会期の一覧」にあります。データの決まり（変換・照合・一般質問・委員会の質疑・議員）は [takayama/README.md](takayama/README.md) にあります。

### 進め方（4つの段階）

1. **取り込みと議案の下書き**：市が公表した議案の資料・上程議案一覧・会議録・委員会記録を保存し（会議録検索システムには機械で読みに行かず、ブラウザで保存する）、会議録・委員会記録を発言ごとに切り分ける。議案の JSON（`takayama/data/`）を下書きする。
2. **議案を手元の DB に、通告・答弁と委員会の下書き**：一般質問の通告（`takayama/data/*.questions.json`）、答弁の要約の下書き（`takayama/answers/`）、委員会の質疑の下書き（`takayama/committee/`）を作る。
3. **確かめと直し、変換・画面・手元の DB**：別の AI（Codex）が下書きを記録と並べて読み、指摘を決まり（[takayama/README.md](takayama/README.md) の「Codex の指摘の扱い」）で直す。変換・照合を通し、手元の DB に入れて画面を見る。
4. **公開用へ写す・本番の DB に入れる**：作業用に push し、公開用へ写して push する（下の「本番に出す手順」）。本番の DB には、足した会期を `--sessions` で入れる（下の「本番のデータを入れ直す手順」）。

段階ごとの指示と報告は、リポジトリの外の作業フォルダに置いています。

### 変換と手元の DB（Git Bash で）

1. 新しい会期の JSON を `takayama/data/` に置く。ファイル名は、定例会なら `reiwa<年>-<月2けた>-teireikai.json`、臨時会なら `reiwa<年>-<月2けた>-rinjikai.json` にそろえる。
2. seed を生成して、JSON と照合する。

   ```bash
   python takayama/scripts/convert_sessions.py
   ```

   ```bash
   python takayama/scripts/verify_seed.py
   ```

   未対応の状態や区分が出てくると、変換はエラーで止まります（[takayama/README.md](takayama/README.md) の「次の会期（定例会・臨時会）を足すとき」）。会期を足したら、議員の表 `takayama/data/members/members.json` の会派（会期の slug）も足し、市の会派別名簿が新しくなっていないかも見て（[takayama/README.md](takayama/README.md) の「次の会期を足すとき」の5）、`python takayama/scripts/members_tool.py check` を通します（下の「議員のページの作り」）。

3. 手元の DB に入れる（Docker Desktop と Supabase が起動していること）。手元では `pnpm seed` に何も書かなければ `--all`（表を全部消してから入れる。管理画面で手で直した内容があれば消える）。会期を指すなら `pnpm seed --sessions <slug>`。

   ```bash
   pnpm seed
   ```

4. アプリが動いているときは、公開側の覚えたものを消す（上の「起動する（毎回）」の終わりの `curl`）。
5. 画面で確かめる：`/sessions` に会期が並ぶ、会期ごとの一覧の件数、議案ページの状態の下の経過の1行。
6. 生成された `packages/seed/main/takayama-data.generated.ts`・`web/src/features/members/shared/members-data.generated.ts` と JSON をコミットする。

**議案番号は年をまたぐと重なります**（高山市は暦年ごとに1から振り直す。例：令和7年と令和8年の「認第１号」）。DB・変換・照合・seed は「会期と番号の組」で区別するので、そのまま入れられます。
ただし、**管理画面の次の3つは議案番号だけを鍵にしているので、複数年のデータを入れた状態では使わない**（直していない）：

- AI 収集の反映（`admin/src/features/ai-collection/server/actions/apply-drafts.ts`）：番号で議案を1件引くため、同じ番号が2件あると失敗するか、別の年の議案を書き換える
- AI 収集に渡す既存の議案番号の一覧（`admin/src/features/ai-collection/server/loaders/get-existing-bill-names.ts`）：年の区別がない
- 重複議案の統合（`admin/src/features/bills-merge/server/loaders/get-duplicate-groups.ts`）：別の年の同じ番号を「重複」とまとめてしまう

---

## 議員のページの作り

- 一覧 `/members` と、議員ごとのページ `/members/<氏名>`。DB の表は足していません。
- **一般質問**は、ページが DB から引きます（`questioner_name`）。
- **委員会での問い**は、変換（`convert_sessions.py`）が作る索引 `web/src/features/members/shared/members-data.generated.ts` から出します（手で編集しない）。
- **議員の表** `takayama/data/members/members.json` は手で書いた表です。議席は、令和5年5月の臨時会の本会議の記録（`takayama/sources/kaigiroku/2023-05-11_dai1gou.txt`）の行から取っています。いまの会派は、市の「会派別名簿」（PDF。リポジトリには入れず、出典はリンク）の字で、名簿の日付つきで持ちます。会期ごとの「通告のときの会派」は、一般質問の通告の会派を書いたものです。確かめは `python takayama/scripts/members_tool.py check`。
- くわしい決まりは [takayama/README.md](takayama/README.md) の「議員」にあります。

### 次の選挙のあとに直す所

いまの任期（令和5年5月〜）が終わり、新しい任期の議員が決まったあとに、次の所を直します。

- ホームのキャッチコピーの下の「いまの議員の任期（令和5年5月〜）の分を載せています。」（`web/src/components/top/hero.tsx`）
- 議員の一覧の頭の文。任期は `members.json` の `term_label` から出ます（`web/src/features/members/shared/members.ts` の `membersIntro`）
- 「AI で読む方へ」の「令和7年以前の会期について」の「いまの議員の任期（令和5年5月から）」（`web/src/features/ai-readers/shared/ai-readers-content.ts`）
- 議員の表を、任期ごとに持てる形にする（いまの `members.json` は1つの任期だけを持つ）

---

## 本番に出す手順

web/public/google75a0fe9c6927b1d0.html は Google Search Console の確認用。消すと確認が外れる。

2026-12-13 にコードを読んで書き、同じ日にクラウドの DB（Supabase）に表とデータを入れて確かめた（公開の準備 第4段階）。サイトは 2026-12-16 から出している（Vercel は公開用の `main` を読む）。そのとき分からなかった所は「要確認」と書いてあり、この文書を書き直したとき（2026-12-19）にも確かめていない（Vercel の画面は見ていない）。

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
| 置かない | `BASIC_AUTH_USER`・`BASIC_AUTH_PASSWORD` | 使わない（HTML のページにしか効かず、`/llms.txt`・`/api/*` などは通り抜ける。下の「前の記録」の「外に出すときにやること」） |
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
- 議案は `published` で入れる（`takayama/scripts/convert_sessions.py` の `PUBLISH_STATUS`）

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

- 関数の置き場所（リージョン）：**東京（`hnd1`）**。`web/vercel.json` の `"regions": ["hnd1"]` で決めている（2026-12-22 から。画面の設定より勝つ）。DB が東京にあるので、近くに置く。その前は既定の `iad1`（米国東部）で、DB への往復が太平洋を渡っていた。Hobby（無料）でも、1か所なら選べる（文書：[vercel.json の regions](https://vercel.com/docs/project-configuration/vercel-json#regions)）。覚える仕組み（Runtime Cache）は置き場所ごとに別なので、置き場所を変えると、はじめは空から覚え直す（その分、枠への書き込みが増える）。どこで動いたかは、応答の `x-vercel-id` の2つ目（`hnd1::hnd1::…`）で見る
- テンプレートにあった Vercel へのデプロイの workflow（`.github/_disabled/deploy_web.yml`）は止めたまま。使わない
- 関数の応答は 4.5MB まで（ストリーミングの応答は別。[Functions limitations](https://vercel.com/docs/functions/limitations)）。いちばん大きい議案の詳細は約2.6MB（2026-12-13、`next start` で測った。応答はストリーミング）


### 5. 本番のページを取って比べる（抜き取り。2026-12-19 運用 第3段階から）

**本番の全ページは、ふだん取らない。** 本番のページを開くと、そのページの読み取りの結果が Vercel の覚える仕組み（Runtime Cache）に書き込まれ、無料の枠（30日で20万単位）を使う（下の「枠の見方」）。2026-12-18〜19 に、全ページの取得と revalidate をくり返して、枠の75%を使った。

`takayama/scripts/capture_site.py`（2026-12-19）。**本番に向けると、ふだんは抜き取り**（決まった約30ページ。`--sessions` を足しても60ページまで。打つたびに同じページ）。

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

### 6. 出すときに、本番を取る・revalidate を呼ぶか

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

0. **入れる前の本番を取っておく（抜き取り）**：`python takayama/scripts/capture_site.py capture <スクラッチ>/before --sessions <入れる会期>`（上の「5. 本番のページを取って比べる」。新しく足す会期は、まだサイトマップに無いので `--sessions` に書かない）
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

**全体を入れ直す（`--all`）**：手元を作り直すとき、`seed:plan` が「`--all` で」と出したとき、戻すとき。`pnpm --filter @mirai-gikai/seed seed --all`（手元は `pnpm seed` だけでも `--all`）。表を全部消してから入れるので、入れ終わるまで（21会期でクラウドに約22秒。2026-12-19）本番が半端に見える。そのときの形（メンテナンス表示を使う・使わない）は、下の記録にある。

**手元の秒数**（2026-12-19、手元の DB。「全体」は pnpm と tsx の起動を含む）：`--all`（21会期）全体3.8秒・束36（消してから入れ終わるまで1.9〜2.1秒）、`--sessions reiwa5-05-rinjikai`（議案12、いちばん小さい）全体1.7秒・束4（seed の中で0.1秒）、`reiwa5-09-teireikai`（認第1号のある会期）2.1秒・束7（0.2〜0.3秒）、`reiwa6-03-teireikai`（議案62・審査46）2.2秒・束7（0.4秒）、`reiwa5-12-teireikai`（議案72・審査69、行の数ではいちばん大きい）2.2秒・束11（0.6秒）。クラウドでは、`reiwa5-05-rinjikai` が約3.5秒・束4、`reiwa5-06-teireikai` が約3.6秒・束6（2026-12-19）

全部入れ直す形で測った数、束に分けて入れる形、メンテナンス表示を使う形・使わない形の記録は、[docs/20261219_高山版の記録_本番のデータを全部入れ直す形.md](docs/20261219_高山版の記録_本番のデータを全部入れ直す形.md) に移しました（2026-12-13〜12-19。いまの手順ではありません）。

---

## 本番がおかしいとき

議案のページが 404 になる・ヘッダーの会期の並びが無い・一覧が空、のとき。次の順に見る。

1. **DB の中身を、匿名の鍵で読む**：`python takayama/scripts/verify_db.py`（クラウドに向けて。「照合 OK」なら DB は正しい）。読めずに止まった（終了コード3）なら、Supabase が遅い・届かない。少しおいて1回だけ流し直す
2. **DB が正しければ、`/api/revalidate` を1回呼ぶ**（覚えた中身を消す）。そのあと、おかしかったページを開き直す。確かめは `capture_site.py` の抜き取りで（全ページは、とまとさんの了承があるときだけ）
3. **それでも駄目なら**：Vercel の関数のログと、Supabase の画面の状態を、とまとが見る（画面の設定は変えない）。DB が正しくないなら、「本番のデータを入れ直す手順」の「戻すとき」

**2026-12-19 の例**：2時40分〜54分、本番が遅くなり（`/llms.txt` が90秒かかって 500）、そのあと議案の詳細ページ503件が 404、すべてのページでヘッダーの会期の並びが欠けた。DB は正しく、revalidate で戻った。読めなかった結果を、データのキャッシュが「無い」として覚えていたため。運用 第2段階で、読めなかった結果は覚えない形に直した（`takayama/README.md` の「公開側の読み取りの決まり」）。いまは、DB を読めないあいだは「いま読み込めません」（500）が出て、Supabase が戻れば revalidate なしで元に戻る（前に覚えた中身があるページは、そのまま出続ける）。

---

## 守っていること

- 鍵（API キー・service role の鍵・DB の接続文字列）を、リポジトリに置かない・コミットしない。`.env` はコミットの外（`.gitignore`）。公開側（web）には service role の鍵を渡さない。
- 市の資料の PDF の写しと、PDF から取り出した通告の文字を、公開用に出さない（`takayama/public-export.exclude`。高山市議会事務局の回答、2026年12月11日）。
- 請願の審査の記録に出る、請願者など市の外の個人の氏名は、公開用の記録の写しで「●」に置きかえる（`takayama/scripts/public_redact.py`）。答弁した職員の氏名は、要約に書かない。
- 会議録検索システムには、機械で読みに行かない（ブラウザで保存する）。
- クラウドの DB に `db reset` をしない（`supabase/seed.sql` が流れ、開発用の管理者ログインが作られる）。本番にはマイグレーションだけを当てる。
- 本番の全ページは、ふだん取らない。revalidate は、データを入れたときの1回だけ（上の「本番に出す手順」の 5・6）。
- テンプレートの元のリポジトリ（`upstream`）には何も送らない（[AGENTS.md](AGENTS.md)）。

---

## AIチャットを動かしたいとき

高山市版では、APIキーを置かないため AIチャットを無効にしています（`web/src/config/site.config.ts` の `features.aiChat: false`）。動かす場合に必要なものは次のとおりです。**キーの値はこのリポジトリに書かないこと。**

| 用途 | 環境変数 | 必須か |
|---|---|---|
| AIチャット（Vercel AI Gateway 経由。モデルは `openai/gpt-4o`） | `AI_GATEWAY_API_KEY` | 必須 |
| プロンプト管理・LLM の記録（Langfuse） | `LANGFUSE_PUBLIC_KEY`、`LANGFUSE_SECRET_KEY` | 任意（チャットの指示文はコードの中にある） |
| 管理画面の議案サムネイル画像の生成 | `OPENAI_API_KEY` または `GOOGLE_AI_API_KEY` | 任意（注意：dall-e-2 のほかは本文（content）だけを AI に渡すが、高山市版の本文は出典のリンク一覧だけで、議案の説明の文を含まない） |
| チャットの利用額の上限（USD） | `CHAT_DAILY_USER_COST_LIMIT_USD` など | 任意（未設定なら既定値） |

設定する場所は `.env` です（`.env` は `.gitignore` でコミット対象から外れています）。

キーを置いたら、`features.aiChat` を `true` にします。外部のサービスに送信が発生し、料金がかかることに注意してください。

---

## 止めている自動処理・AI 向けの設定

- GitHub Actions は `code_check.yml`（lint・型チェック・ビルド・単体テスト）だけを残しています。secrets は使わず、Supabase も起動しません。止めたものは [.github/_disabled/README.md](.github/_disabled/README.md) に一覧があります。
- 作業用のリポジトリにだけ、市のサイトへのリンクが開けるかを決まった時刻に確かめる `link.yml` を足してあります（2026-12-26）。公開用の写しには入れていません。
- テンプレートにあった AI ツールの設定・スキル・フックは [docs/upstream-ai-tools/](docs/upstream-ai-tools/README.md) に移してあり、読み込まれません。
- AI エージェント向けのルールは [AGENTS.md](AGENTS.md) です。

---

## 前の記録

この文書を書き直したとき（2026-12-19）に、いまの手順でなくなった節を `docs/` に移しました。

- [docs/20261219_高山版の記録_テンプレートからの変更点と外に出す前の確かめ.md](docs/20261219_高山版の記録_テンプレートからの変更点と外に出す前の確かめ.md)：テンプレートからの変更点の日付つきの表（2026-12-01〜12-18）、外に出すときにやること（2026-12-04・12-13）、公開の日の順番
- [docs/20261219_高山版の記録_Codespacesで起動する.md](docs/20261219_高山版の記録_Codespacesで起動する.md)：Codespaces での起動の手順（2026-12-01）
- [docs/20261219_高山版の記録_本番のデータを全部入れ直す形.md](docs/20261219_高山版の記録_本番のデータを全部入れ直す形.md)：全部入れ直す形で測った数、束に分けて入れる形、メンテナンス表示を使う形・使わない形（2026-12-13〜12-19）
- [docs/upstream-README.md](docs/upstream-README.md)：テンプレートの README
