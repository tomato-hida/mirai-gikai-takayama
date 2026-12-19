# 高山版の記録：Codespaces で起動する（2026-12-01〜）

> [!NOTE]
> この文書は、2026-12-19 に README_TAKAYAMA.md の「Codespaces で起動する」と頭の囲み から移した記録です（README の書き直し）。中身は移したときのままで、いまの手順や状態ではありません。いまの文書は [README.md](../README.md) と [README_TAKAYAMA.md](../README_TAKAYAMA.md) です。

> [!NOTE]
> **2026-12-01 に、Codespaces で起動を確認しました**（手順は下のとおり。パソコンから `gh codespace ssh` で実行）。
> 確認したこと：seed で会期1・議案23・タグ4が入る／公開側の一覧に23件が出る／23件すべての詳細で、やさしい版・くわしい版の本文と出典リンクが出る／
> 「説明をもっと詳しく」の切り替え（Server Action）が動く／フッターに免責文言と出典が出る／管理画面にログインでき、議案23件が一覧に出る。
> 2026-12-02 に9月定例会の33件を足し、手元で会期2・議案56・タグ8が入ること、9月の議案ページに経過の1行（上程・付託・結果）が出ることを確認しました。
> lint・型チェック・ビルド・単体テストは GitHub Actions の `code_check.yml` で通っています。
> 同じ日に、**手元の Windows パソコン（Docker Desktop + Node.js 24）でも起動を確認しました**（下の「手元の Windows パソコンで起動する」）。同じ項目を確かめ、`pnpm lint` も手元で通りました。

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
