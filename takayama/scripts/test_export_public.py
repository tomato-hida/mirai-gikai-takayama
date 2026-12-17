"""
export_public.py のテスト（高山市版、2026-12-17）。

  python -m unittest takayama/scripts/test_export_public.py

標準ライブラリと git だけで動く。一時フォルダに小さなリポジトリを作り、export() が
最後まで自分で終わること（git archive の出す埋め草を読み切ること）と、外す一覧が当たることを確かめる。
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import export_public as ep  # noqa: E402


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True)
    return r.stdout.decode("utf-8").strip()


class ExportTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="test_export_public_")
        root = Path(self.tmp.name)
        self.repo = root / "repo"
        self.out = root / "out"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "test@example.invalid")
        git(self.repo, "config", "user.name", "test")
        git(self.repo, "config", "core.autocrlf", "false")
        (self.repo / "a.txt").write_bytes(b"a\n")
        (self.repo / "sub").mkdir()
        (self.repo / "sub" / "b.txt").write_bytes(b"b" * 3000 + b"\n")
        (self.repo / "sub" / "skip.txt").write_bytes(b"skip\n")
        (self.repo / "takayama").mkdir()
        (self.repo / "takayama" / "public-export.exclude").write_bytes(b"# test\nsub/skip.txt\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "init")
        self.commit = git(self.repo, "rev-parse", "HEAD")
        self.saved_root = ep.REPO_ROOT
        ep.REPO_ROOT = self.repo

    def tearDown(self) -> None:
        ep.REPO_ROOT = self.saved_root
        self.tmp.cleanup()

    def test_export_finishes_and_excludes(self) -> None:
        rules = ep.read_exclude(self.commit, None)
        result: dict = {}

        def run() -> None:
            result["value"] = ep.export(self.commit, self.out, rules)

        t = threading.Thread(target=run, daemon=True)
        t.start()
        t.join(60)
        self.assertFalse(t.is_alive(), "export() が60秒で終わらない（git archive のパイプを読み切っていない）")
        written, excluded, errors = result["value"]
        self.assertEqual(errors, [])
        self.assertEqual(sorted(written), ["a.txt", "sub/b.txt", "takayama/public-export.exclude"])
        self.assertEqual([n for n, _ in excluded["sub/skip.txt"]], ["sub/skip.txt"])
        self.assertEqual((self.out / "sub" / "b.txt").read_bytes(), b"b" * 3000 + b"\n")
        self.assertFalse((self.out / "sub" / "skip.txt").exists())


if __name__ == "__main__":
    unittest.main()
