"""
extract_questions_pdf.py のテスト（高山市版、2026-12-18）。

  python -m unittest takayama/scripts/test_extract_questions_pdf.py

標準ライブラリだけで動く。大項目の番号の読み方（半角の点「３.」を大項目と読み、文の途中の
「３.２％」「３．２％」は大項目と読まない）と、大項目の題に入り込んだふりがなを外して、
組み立て直した文字が取り出した文字と一致することを確かめる。
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import extract_questions_pdf as eq  # noqa: E402


def topics_of(lines: list[str]) -> list[dict]:
    return eq.parse_bodies(["【山田 太郎 議員】", *lines])["山田太郎"]


class TopicNumberTest(unittest.TestCase):
    def test_half_width_dot_is_topic(self) -> None:
        topics = topics_of(["１．題その一", "①小項目", "２．題その二", "①小項目", "３.インバウンドの対応について", "①小項目"])
        self.assertEqual([t["title"] for t in topics], ["題その一", "題その二", "インバウンドの対応について"])
        self.assertEqual(topics[2].get("_sep"), ".")
        self.assertNotIn("_sep", topics[0])

    def test_half_width_decimal_is_not_topic(self) -> None:
        topics = topics_of(["１．題その一", "①上昇率は", "２.２％と、高い", "２．題その二"])
        self.assertEqual(len(topics), 2)
        self.assertEqual(topics[0]["items"][0]["text"], "上昇率は２.２％と、高い")
        self.assertEqual(topics[1]["title"], "題その二")

    def test_half_width_decimal_without_percent_is_not_topic(self) -> None:
        topics = topics_of(["１．題その一", "①倍率は", "２.５倍になった"])
        self.assertEqual(len(topics), 1)
        self.assertEqual(topics[0]["items"][0]["text"], "倍率は２.５倍になった")

    def test_full_width_decimal_is_not_topic(self) -> None:
        # 令和6年9月の「３．２％と、…」と同じ形
        topics = topics_of(["１．題その一", "①上昇率は", "２．２％と、高い"])
        self.assertEqual(len(topics), 1)
        self.assertEqual(topics[0]["items"][0]["text"], "上昇率は２．２％と、高い")


RAW = (
    "令和５年第４回高山市議会定例会\n"
    "月 日 議 員 名 会 派 名 ページ\n"
    "９月８日（金） １．山田 太郎 議員 無 会 派 １\n"
    "\f1\n"
    "【山 田 太 郎 議員】\n"
    "１．観光について\n"
    "①上昇率は\n"
    "２.２％と、高い\n"
    "２.針葉樹のクマ剥\n"
    "は\n"
    "ぎ被害について\n"
    "①伽藍\n"
    "が ら ん\n"
    "跡は\n"
)


class BuildTest(unittest.TestCase):
    def run_build(self, ruby_fixes: list[dict]) -> dict:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "src").mkdir()
            (root / "data").mkdir()
            (root / "src" / "t.raw.txt").write_text(RAW, encoding="utf-8")
            cfg = {
                "year": 2023,
                "raw_txt": "t.raw.txt",
                "pdf": "t.pdf",
                "out_json": "t.questions.json",
                "source_url": "https://example.invalid/t.pdf",
                "session_slug": "t",
                "title": "試し",
                "footer_re": re.compile(r"^(\d+)$"),
                "tsuukoku_txt": None,
                "drafted_on": "2026-12-18",
                "ruby_fixes": ruby_fixes,
                "notice_text_differences": None,
            }
            with (
                mock.patch.object(eq, "REPO_ROOT", root),
                mock.patch.object(eq, "SOURCES_DIR", root / "src"),
                mock.patch.object(eq, "DATA_DIR", root / "data"),
                mock.patch.dict(eq.SESSIONS, {"t": cfg}, clear=True),
                mock.patch("sys.stdout"),
            ):
                eq.build("t")
            return json.loads((root / "data" / "t.questions.json").read_text(encoding="utf-8"))

    def test_title_and_item_ruby_removed_and_rebuilt(self) -> None:
        data = self.run_build(
            [
                {"questioner": "山田太郎", "location": "2", "base": "剥", "reading": "は", "extracted": "剥はぎ", "fixed": "剥ぎ"},
                {"questioner": "山田太郎", "location": "2-①", "base": "伽藍", "reading": "がらん", "extracted": "伽藍が ら ん跡", "fixed": "伽藍跡"},
            ]
        )
        topics = data["questions"][0]["topics"]
        self.assertEqual([t["title"] for t in topics], ["観光について", "針葉樹のクマ剥ぎ被害について"])
        self.assertEqual(topics[0]["items"][0]["text"], "上昇率は２.２％と、高い")
        self.assertEqual(topics[1]["items"][0]["text"], "伽藍跡は")
        self.assertNotIn("_sep", json.dumps(data, ensure_ascii=False))
        self.assertEqual([r["location"] for r in data["_ruby_removed"]], ["2", "2-①"])

    def test_title_ruby_not_found_fails(self) -> None:
        with self.assertRaises(SystemExit):
            self.run_build([{"questioner": "山田太郎", "location": "1", "base": "剥", "reading": "は", "extracted": "剥はぎ", "fixed": "剥ぎ"}])


if __name__ == "__main__":
    unittest.main()
