# テンプレートの AI ツール用設定（参考・高山市版では使わない）

テンプレートの `.claude/` と `.gtrconfig` にあったものを、2026-12-01 にここへ移しました。
ここに置いてあるものは、Claude Code などに自動では読み込まれません。

| もの | 元の場所 | 内容 |
|---|---|---|
| `settings.json` | `.claude/settings.json` | フック：ファイル編集のたびに `pnpm lint:fix` を実行、起動時に `scripts/install_pkgs.sh`（リモート環境なら `pnpm install`）を実行 |
| `scripts/` | `.claude/scripts/` | 上のフックから呼ばれるスクリプト |
| `agents/` | `.claude/agents/` | サブエージェント定義（コード品質チェック、テストガイドラインチェック、worktree 作業） |
| `commands/` | `.claude/commands/` | スラッシュコマンド（deploy、review_pr など） |
| `skills/` | `.claude/skills/` | スキル（council-survey、parallel-pr、review、linear、dependabot-triage、db-access、agent-browser） |
| `gtrconfig` | `.gtrconfig` | git worktree 作成ツールの設定（作成時に `pnpm install` を実行） |

高山市版のルールはリポジトリ直下の `AGENTS.md` です。
