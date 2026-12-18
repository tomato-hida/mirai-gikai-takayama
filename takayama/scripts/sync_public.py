"""
作業用のコミットを、公開用のリポジトリの手元のフォルダへ写す（高山市版、2026-12-12）。

  python takayama/scripts/sync_public.py --repo <公開用の手元のフォルダ> [--commit <コミット>]

流れ：作業用で直してコミットし、作業用へ push したあと、これで公開用へ写す。
写したあとの push は、人が公開用のフォルダで行う（この道具は push しない）。

止まるとき（何も変えない。終了コード 1）：
- --repo が git のリポジトリ（の直下）でない、または作業用のリポジトリ自身か、その中
- --repo の origin が、ちょうど tomato-hida/mirai-gikai-takayama でない（-work や upstream なら止まる）
- --repo に、コミットしていない変更がある（まだ git に入れていないファイルも含む）
- --repo の core.autocrlf（効いている値）が false でない。input や true だと、git add のときに CRLF のファイル
  （テンプレートの packages/seed/csv/data/*.csv など）が LF に変わり、作業用の blob と違ってしまう

すること：
1. export_public.py を呼んで、一時フォルダ（どちらのリポジトリの外）に写しを作る。その確かめが全部通ること
2. --repo の中の、git が追っているファイルをすべて外し（git rm -r -q .。初めの空のリポジトリでは飛ばす）、
   写しの中身を入れて、git add -A する
3. 入れたあとに確かめる：追っているファイルの名前の集合が写しと同じ／.pdf が0／シンボリックリンクが0／
   .env が0／中身（blob）が作業用のコミットの同じファイルと同じ（改行が変わっていないこと）。
   ただし public_redact.py の表 REDACT のファイル（記録の原文で、市の外の個人の氏名を「●」に置きかえるもの。2026-12-18）は、
   作業用の blob を置きかえたものと同じこと。あわせて、そのファイルに、取り出した氏名の字が0であること（氏名は出力に出さない）。
   1つでも違えば、コミットせずに止まる（入れかけた状態は、そのまま残す。戻すときは --repo で git reset --hard）
4. 変わった所が無ければ「変わりなし」と出して終わる。あれば、コミットする。
   題は「作業用 <短いハッシュ> の写し（<日付>）」。作者は --repo の git の設定のもの
5. 終わりに、入れた数、足した・消した・変えたファイルの数を出す

標準ライブラリと git と、同じフォルダの public_redact.py（とそれが読む committee_tool.py）だけで書いてある。
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import public_redact  # noqa: E402

WORK_ROOT = Path(__file__).resolve().parents[2]
EXPORT = WORK_ROOT / "takayama" / "scripts" / "export_public.py"
PUBLIC_ORIGINS = {
    "https://github.com/tomato-hida/mirai-gikai-takayama.git",
    "https://github.com/tomato-hida/mirai-gikai-takayama",
    "git@github.com:tomato-hida/mirai-gikai-takayama.git",
    "ssh://git@github.com/tomato-hida/mirai-gikai-takayama.git",
}


def fail(message: str) -> None:
    print(f"エラー: {message}", file=sys.stderr)
    sys.exit(1)


def run(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True)
    if check and r.returncode != 0:
        fail(f"git {' '.join(args)}（{cwd}）が失敗しました: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r


def out(cwd: Path, *args: str) -> str:
    return run(cwd, *args).stdout.decode("utf-8")


def is_env_file(name: str) -> bool:
    if name != ".env" and not name.startswith(".env."):
        return False
    return not (name.endswith(".example") or name.endswith(".sample"))


def blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def check_repo(repo: Path) -> bool:
    """止まる条件を見る。返り値は、まだコミットが1つも無いか。"""
    r = run(repo, "rev-parse", "--show-toplevel", check=False)
    if not repo.is_dir() or r.returncode != 0:
        fail(f"--repo が git のリポジトリではありません: {repo}")
    top = Path(r.stdout.decode("utf-8").strip()).resolve()
    if top != repo:
        fail(f"--repo は、リポジトリの直下を渡してください（いまは {top} の中）")
    work = WORK_ROOT.resolve()
    if top == work or work in top.parents:
        fail(f"--repo が作業用のリポジトリです: {top}")
    o = run(repo, "remote", "get-url", "origin", check=False)
    p = run(repo, "remote", "get-url", "--push", "origin", check=False)
    fetch_url = o.stdout.decode("utf-8").strip() if o.returncode == 0 else ""
    push_url = p.stdout.decode("utf-8").strip() if p.returncode == 0 else ""
    if fetch_url not in PUBLIC_ORIGINS or push_url not in PUBLIC_ORIGINS:
        fail(f"--repo の origin が公開用（tomato-hida/mirai-gikai-takayama）ではありません: {fetch_url or '（無い）'} / {push_url or '（無い）'}")
    c = run(repo, "config", "--get", "core.autocrlf", check=False)
    autocrlf = c.stdout.decode("utf-8").strip() if c.returncode == 0 else "（無い）"
    if autocrlf.lower() != "false":
        fail(
            f"--repo の core.autocrlf が false ではありません（いまは {autocrlf}）。"
            "--repo で git config --local core.autocrlf false にしてください"
        )
    status = out(repo, "status", "--porcelain", "--untracked-files=all")
    if status.strip():
        fail(f"--repo に、コミットしていない変更があります（{len(status.strip().splitlines())}件）")
    return run(repo, "rev-parse", "--verify", "-q", "HEAD", check=False).returncode != 0


def ls_files(repo: Path) -> dict[str, tuple[str, str]]:
    raw = run(repo, "ls-files", "-s", "-z").stdout
    files: dict[str, tuple[str, str]] = {}
    for rec in raw.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, sha, _stage = meta.decode("ascii").split(" ")
        files[path.decode("utf-8")] = (mode, sha)
    return files


def work_tree(commit: str) -> dict[str, str]:
    raw = run(WORK_ROOT, "ls-tree", "-r", "-z", "--full-tree", commit).stdout
    tree: dict[str, str] = {}
    for rec in raw.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        tree[path.decode("utf-8")] = meta.decode("ascii").split(" ")[2]
    return tree


def main() -> None:
    ap = argparse.ArgumentParser(description="作業用のコミットを、公開用の手元のフォルダへ写す")
    ap.add_argument("--repo", required=True, help="公開用のリポジトリの手元のフォルダ")
    ap.add_argument("--commit", default="HEAD", help="作業用のコミット（既定は HEAD）")
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    initial = check_repo(repo)
    commit = out(WORK_ROOT, "rev-parse", "--verify", f"{args.commit}^{{commit}}").strip()
    short = commit[:8]

    with tempfile.TemporaryDirectory(prefix="sync_public_") as tmp:
        snap = Path(tmp) / "out"
        r = subprocess.run(
            [sys.executable, str(EXPORT), "--out", str(snap), "--commit", commit],
            cwd=str(WORK_ROOT),
            capture_output=True,
        )
        sys.stdout.write(r.stdout.decode("utf-8", "replace"))
        if r.returncode != 0:
            sys.stderr.write(r.stderr.decode("utf-8", "replace"))
            fail("export_public.py が失敗しました。--repo は変えていません")

        snap_files = sorted(p.relative_to(snap).as_posix() for p in snap.rglob("*") if p.is_file())

        # 2. 入れ替える
        if not initial:
            run(repo, "rm", "-r", "-q", ".")
        for rel in snap_files:
            dest = repo.joinpath(*PurePosixPath(rel).parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(snap.joinpath(*PurePosixPath(rel).parts), dest)
        run(repo, "add", "-A")

    # 3. 確かめ
    errors: list[str] = []
    tracked = ls_files(repo)
    names = set(tracked)
    want = set(snap_files)
    for n in sorted(want - names)[:20]:
        errors.append(f"入っていないファイル: {n}")
    for n in sorted(names - want)[:20]:
        errors.append(f"写しに無いファイル: {n}")
    tree = work_tree(commit)
    # 氏名を置きかえるファイル：作業用の blob を置きかえたものが、入れたものと同じこと。氏名の字が0であること
    forms = public_redact.name_forms()
    for n in public_redact.REDACT:
        if n not in tracked:
            errors.append(f"氏名を置きかえるファイルが入っていません: {n}")
            continue
        blob = run(WORK_ROOT, "show", f"{commit}:{n}").stdout
        new, _l, _h, errs = public_redact.redact(n, blob, forms)
        errors.extend(errs)
        tree[n] = blob_sha1(new)
        left = public_redact.remaining(repo.joinpath(*PurePosixPath(n).parts).read_bytes(), forms)
        if left:
            errors.append(f"氏名の字が残っています: {n}（{sum(left.values())} か所）")
    print(f"氏名を置きかえたファイル {len(public_redact.REDACT)} 個：入れたものは作業用の blob を置きかえたものと同じ、氏名の字は0" if not errors else "")
    for n, (mode, sha) in sorted(tracked.items()):
        base = n.rsplit("/", 1)[-1]
        if n.lower().endswith(".pdf"):
            errors.append(f".pdf のファイル: {n}")
        if mode == "120000":
            errors.append(f"シンボリックリンク: {n}")
        if is_env_file(base):
            errors.append(f".env のファイル: {n}")
        if n in tree and tree[n] != sha:
            errors.append(f"中身が作業用の blob と違う（改行などが変わった）: {n}")
    if errors:
        print(f"\n確かめで {len(errors)} 件の問題がありました。コミットしていません。", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        print("入れかけた状態は --repo にそのまま残っています（戻すときは git reset --hard）。", file=sys.stderr)
        sys.exit(1)

    # 4. コミット
    raw = run(repo, "diff", "--cached", "--name-status", "--no-renames", "-z").stdout.decode("utf-8")
    parts = [x for x in raw.split("\0") if x]
    counts = {"A": 0, "D": 0, "M": 0}
    for i in range(0, len(parts), 2):
        counts[parts[i][0]] = counts.get(parts[i][0], 0) + 1
    print(f"\n作業用のコミット: {commit}")
    print(f"入れた: {len(tracked):,} 個")
    if not parts:
        print("変わりなし（コミットしていません）")
        return
    title = f"作業用 {short} の写し（{datetime.date.today().isoformat()}）"
    run(repo, "commit", "-q", "-m", title)
    print(f"足した {counts['A']:,}・消した {counts['D']:,}・変えた {counts['M']:,}")
    print(f"コミット: {out(repo, 'rev-parse', '--short=8', 'HEAD').strip()} {title}")
    print("push はしていません。公開用のフォルダで確かめてから push してください。")


if __name__ == "__main__":
    main()
