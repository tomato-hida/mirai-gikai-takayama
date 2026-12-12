# 止めている自動処理（高山市版）

ここに置いたファイルは、GitHub や外部サービスに読み込まれない場所に移したものです（2026-12-01）。
テンプレートから受け継いだもので、高山市版では使いません。

| ファイル | 元の場所 | 止めた理由 |
|---|---|---|
| `deploy_web.yml` | `.github/workflows/` | Supabase クラウドへのマイグレーションと Vercel へのデプロイ（手動実行） |
| `integration_test.yml` | `.github/workflows/` | main への push・PR で結合テスト。結果を Codecov（外部サービス）に送る |
| `pinact_check.yml` | `.github/workflows/` | workflow 変更時に外部 action を実行（書き込み権限つき） |
| `dependabot.yml` | `.github/` | 依存関係の更新 PR を自動作成 |
| `CODEOWNERS` | `.github/` | テンプレート作者（@bakumon-mirai）をレビュー担当に指定 |
| `.coderabbit.yml` | リポジトリ直下 | CodeRabbit（外部の AI レビュー）の設定 |
| `codecov.yml` | リポジトリ直下 | Codecov（外部のカバレッジ集計）の設定 |
| `.pinact.yaml` | リポジトリ直下 | pinact の設定 |

元に戻すときは、元の場所に移し直します。
