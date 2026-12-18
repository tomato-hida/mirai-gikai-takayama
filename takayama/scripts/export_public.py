"""
公開用の写し（履歴なし）を作る（高山市版、2026-12-12）。

  python takayama/scripts/export_public.py --out <リポジトリの外のフォルダ> [--commit <コミット>] [--exclude <一覧のファイル>]

- 作業用のリポジトリの1つのコミット（付けなければ HEAD）の中身を `git archive` で取り出し、
  `takayama/public-export.exclude`（そのコミットの中のもの）に当たるものを除いて、--out に書き出す。
  公開用は「作業用のコミット − 一覧に当たるもの」で作る。差し替えは1つだけ：記録の原文のうち public_redact.py の表 REDACT の
  ファイルは、市の外の個人（請願者・参考人など）の氏名の字を「●」に置きかえて書き出す（2026-12-18。作業用は原文のまま）。
- --exclude を付けると、コミットの中の一覧の代わりに、そのファイルを読む（一覧の直しを、コミットする前に試すとき）。
- 標準ライブラリと git だけで書いてある。

止まるとき（何も書き出さない。終了コード 1）：
- 作業用のリポジトリに、コミットしていない変更がある（まだ git に入れていないファイルも含む）
- 出力先がリポジトリの中にある
- 出力先がすでにあって、空のフォルダでない（上書きも削除もしない）

書き出したあとの確かめ（1つでも当たれば、終了コード 1。書き出したものは消さない）：
- 名前が .pdf で終わるファイル（大文字・小文字を問わない）、頭が %PDF- のファイル
- シンボリックリンク（一覧で外したもののほかに、リンクが残っていないこと）
- .env という名前のファイル（.env.local なども。.env.example などの見本はよい）
- 一覧のどの行にも、当たるファイルが1つ以上あること（当たらない行は、一覧が古い印）
- 書き出したファイルの名前の集合が、「git ls-tree -r の名前 − 外したもの」と同じこと
- 書き出したファイルの中身が、git の blob と同じこと（表 REDACT のファイルだけは、blob を置きかえたものと同じこと）
- 表 REDACT のファイルが、どれも書き出されていて、取り出した氏名の字が0であること（氏名は出力に出さない）

一覧（public-export.exclude）の読み方：
- 1行に1つ。# で始まる行と空の行は読み飛ばす。
- リポジトリ直下からのパスで、区切りは /。大文字と小文字は区別する。
- * は / を越えない任意の文字の並び、? は / 以外の1文字、**/ は0個以上のフォルダ。
- * も ? も無い行は、そのファイル（フォルダなら、その下のすべて）に当たる。

終わりに、もとのコミット、書き出した数と合計の大きさ、外した数と大きさ（一覧の行ごと）を出す。
出力先のフォルダの中には、記録のファイルを足さない。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import public_redact  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
EXCLUDE_PATH = "takayama/public-export.exclude"


def fail(message: str) -> None:
    print(f"エラー: {message}", file=sys.stderr)
    sys.exit(1)


def git(*args: str, binary: bool = False) -> bytes | str:
    r = subprocess.run(["git", "-C", str(REPO_ROOT), *args], capture_output=True)
    if r.returncode != 0:
        fail(f"git {' '.join(args)} が失敗しました: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout if binary else r.stdout.decode("utf-8")


# ---- 一覧 -------------------------------------------------------------------


def pattern_to_regex(pattern: str) -> re.Pattern[str]:
    if "*" not in pattern and "?" not in pattern:
        p = pattern.rstrip("/")
        return re.compile(re.escape(p) + r"(?:/.*)?")
    out = []
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append(r"(?:[^/]+/)*")
            i += 3
        elif pattern[i] == "*":
            out.append(r"[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append(r"[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(out))


def read_exclude(commit: str, exclude_file: str | None) -> list[tuple[str, re.Pattern[str]]]:
    if exclude_file:
        try:
            text = Path(exclude_file).read_bytes().decode("utf-8")
        except OSError as e:
            fail(f"一覧のファイルが読めません: {exclude_file}（{e}）")
    else:
        r = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "show", f"{commit}:{EXCLUDE_PATH}"], capture_output=True
        )
        if r.returncode != 0:
            fail(f"コミット {commit[:8]} に {EXCLUDE_PATH} がありません")
        text = r.stdout.decode("utf-8")
    rules = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("/") or "\\" in line or ".." in PurePosixPath(line).parts:
            fail(f"一覧の行の形が違います: {line}")
        rules.append((line, pattern_to_regex(line)))
    if not rules:
        fail("一覧に行がありません")
    return rules


def matched_rule(path: str, rules: list[tuple[str, re.Pattern[str]]]) -> str | None:
    for line, rx in rules:
        if rx.fullmatch(path):
            return line
    return None


# ---- 始める前の確かめ ----------------------------------------------------------


def check_before(out: Path) -> None:
    status = git("status", "--porcelain", "--untracked-files=all")
    if status.strip():
        n = len(status.strip().splitlines())
        fail(f"作業用のリポジトリに、コミットしていない変更があります（{n}件）。コミットしてから動かしてください")
    root = REPO_ROOT.resolve()
    if out == root or root in out.parents:
        fail(f"出力先がリポジトリの中にあります: {out}")
    if out.exists():
        if not out.is_dir():
            fail(f"出力先がフォルダではありません: {out}")
        if any(out.iterdir()):
            fail(f"出力先が空ではありません（上書きも削除もしません）: {out}")


# ---- 書き出し -----------------------------------------------------------------


def blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def ls_tree(commit: str) -> dict[str, tuple[str, str]]:
    raw = git("ls-tree", "-r", "-z", "--full-tree", commit, binary=True)
    entries: dict[str, tuple[str, str]] = {}
    for rec in raw.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, kind, sha = meta.decode("ascii").split(" ")
        entries[path.decode("utf-8")] = (mode, sha)
    return entries


def export(commit: str, out: Path, rules) -> tuple[dict, dict, list[str]]:
    written: dict[str, int] = {}
    excluded: dict[str, list[tuple[str, int]]] = {line: [] for line, _ in rules}
    errors: list[str] = []
    proc = subprocess.Popen(
        ["git", "-C", str(REPO_ROOT), "archive", "--format=tar", commit], stdout=subprocess.PIPE
    )
    out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=proc.stdout, mode="r|", encoding="utf-8") as tar:
        for m in tar:
            name = m.name
            if m.isdir() or m.type == tarfile.XGLTYPE or name == "pax_global_header":
                continue
            rule = matched_rule(name, rules)
            if rule is not None:
                excluded[rule].append((name, m.size))
                continue
            parts = PurePosixPath(name).parts
            if name.startswith("/") or ".." in parts:
                errors.append(f"名前の形が違うので書き出していません: {name}")
                continue
            if m.issym() or m.islnk():
                errors.append(f"シンボリックリンクが残っています（書き出していません）: {name}")
                continue
            if not m.isfile():
                errors.append(f"ふつうのファイルではありません（書き出していません）: {name}")
                continue
            data = tar.extractfile(m).read()
            dest = out.joinpath(*parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with open(dest, "xb") as f:
                f.write(data)
            written[name] = len(data)
    # tar の終わりの印のあとにも、git archive は埋め草を出す。読み捨てないとパイプが詰まり、
    # git archive が終わらず wait() で止まる（2026-12-17。Windows で約23分止まった）
    while proc.stdout.read(65536):
        pass
    proc.stdout.close()
    if proc.wait() != 0:
        fail("git archive が失敗しました")
    return written, excluded, errors


# ---- 書き出したあとの確かめ -------------------------------------------------------


def is_env_file(name: str) -> bool:
    if name != ".env" and not name.startswith(".env."):
        return False
    return not (name.endswith(".example") or name.endswith(".sample"))


def redact_out(commit: str, out: Path, written: dict, errors: list[str]) -> tuple[dict, dict]:
    """表 REDACT のファイルを、書き出したもので置きかえる。返すのは（置きかえたあとの中身、ファイルごとの {行, 回数}）。
    氏名は、作業用の原文（作業中の変更が無いことは check_before で確かめた）から取り出す。--commit が HEAD と違って、
    その記録の中身が作業用の手元と違うときは止める（取り出す位置がずれるので）"""
    expected: dict[str, bytes] = {}
    counts: dict[str, tuple[int, int]] = {}
    forms = public_redact.name_forms()
    for path in public_redact.REDACT:
        if path not in written:
            errors.append(f"氏名を置きかえるファイルが書き出されていません: {path}")
            continue
        blob = git("show", f"{commit}:{path}", binary=True)
        if blob != Path(REPO_ROOT, *PurePosixPath(path).parts).read_bytes():
            errors.append(f"氏名を置きかえるファイルが、もとのコミットと手元とで違います: {path}")
            continue
        new, n_lines, n_hits, errs = public_redact.redact(path, blob, forms)
        errors.extend(errs)
        dest = Path(out, *PurePosixPath(path).parts)
        dest.write_bytes(new)
        expected[path] = new
        counts[path] = (n_lines, n_hits)
    # 書き出したものの中の、置きかえた8ファイルに、取り出した氏名の字が残っていないこと（もう一度、ディスクから読んで）
    for path in public_redact.REDACT:
        dest = Path(out, *PurePosixPath(path).parts)
        if dest.exists():
            left = public_redact.remaining(dest.read_bytes(), forms)
            if left:
                errors.append(f"置きかえたあとに氏名の字が残っています: {path}（{sum(left.values())} か所）")
    return expected, counts


def check_after(out: Path, tree: dict, rules, excluded: dict, errors: list[str], redacted: dict | None = None) -> None:
    on_disk: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(out):
        for d in dirnames:
            p = Path(dirpath, d)
            if p.is_symlink():
                errors.append(f"シンボリックリンクがあります: {p.relative_to(out).as_posix()}")
        for fn in filenames:
            p = Path(dirpath, fn)
            rel = p.relative_to(out).as_posix()
            if p.is_symlink():
                errors.append(f"シンボリックリンクがあります: {rel}")
                continue
            on_disk.add(rel)
            if fn.lower().endswith(".pdf"):
                errors.append(f"PDF の名前のファイルがあります: {rel}")
            with open(p, "rb") as f:
                head = f.read(5)
            if head == b"%PDF-":
                errors.append(f"中身が PDF のファイルがあります: {rel}")
            if is_env_file(fn):
                errors.append(f".env のファイルがあります: {rel}")

    for line, _ in rules:
        if not excluded[line]:
            errors.append(f"一覧の行に当たるファイルがありません（一覧が古い印）: {line}")

    excluded_names = {n for items in excluded.values() for n, _ in items}
    expected = set(tree) - excluded_names
    missing = sorted(expected - on_disk)
    extra = sorted(on_disk - expected)
    for n in missing[:20]:
        errors.append(f"書き出されていないファイルがあります: {n}")
    for n in extra[:20]:
        errors.append(f"もとのコミットに無いファイルがあります: {n}")
    if len(missing) > 20 or len(extra) > 20:
        errors.append(f"（名前の違いは全部で 足りない {len(missing)}・多い {len(extra)}）")

    for n in sorted(expected & on_disk):
        mode, sha = tree[n]
        data = Path(out, *PurePosixPath(n).parts).read_bytes()
        if redacted is not None and n in public_redact.REDACT:
            if n in redacted and data != redacted[n]:
                errors.append(f"中身が、blob を置きかえたものと違います: {n}")
            continue
        if blob_sha1(data) != sha:
            errors.append(f"中身が git の blob と違います: {n}")


def main() -> None:
    ap = argparse.ArgumentParser(description="公開用の写し（履歴なし）を作る")
    ap.add_argument("--out", required=True, help="出力先（リポジトリの外。無いか、空のフォルダ）")
    ap.add_argument("--commit", default="HEAD", help="もとのコミット（既定は HEAD）")
    ap.add_argument("--exclude", help=f"一覧のファイル（既定はコミットの中の {EXCLUDE_PATH}）")
    args = ap.parse_args()

    out = Path(args.out).resolve()
    check_before(out)
    commit = git("rev-parse", "--verify", f"{args.commit}^{{commit}}").strip()
    rules = read_exclude(commit, args.exclude)
    tree = ls_tree(commit)

    written, excluded, errors = export(commit, out, rules)
    redacted, counts = redact_out(commit, out, written, errors)
    check_after(out, tree, rules, excluded, errors, redacted)

    print(f"もとのコミット: {commit}")
    print(f"一覧: {args.exclude or EXCLUDE_PATH + '（コミットの中のもの）'}")
    print(f"出力先: {out}")
    print(f"書き出した: {len(written):,} 個・{sum(written.values()):,} バイト")
    total_n = sum(len(v) for v in excluded.values())
    total_b = sum(s for v in excluded.values() for _, s in v)
    print(f"外した: {total_n:,} 個・{total_b:,} バイト")
    for line, _ in rules:
        items = excluded[line]
        print(f"  {line}: {len(items):,} 個・{sum(s for _, s in items):,} バイト")
    print(f"氏名を●に置きかえた: {len(counts)} ファイル・{sum(a for a, _ in counts.values())} 行・{sum(b for _, b in counts.values())} か所（残った氏名の字 0 を確かめた）")
    for path, (a, b) in counts.items():
        print(f"  {path}: {a} 行・{b} か所")

    if errors:
        print(f"\n確かめで {len(errors)} 件の問題がありました（書き出したものは消していません）:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)
    print("確かめ: OK（PDF・シンボリックリンク・.env なし、一覧の行はどれも当たった、名前と中身は git と同じ。置きかえた記録は、blob を置きかえたものと同じで、氏名の字は0）")


if __name__ == "__main__":
    main()
