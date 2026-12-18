"""
verify_db.py の読み取り（小分け・やり直し・読めないときの止まり方）のテスト（高山市版、2026-12-19）。

  python -m unittest takayama/scripts/test_verify_db_read.py

DB にはつながない（Api.request を差しかえる）。標準ライブラリだけで動く。
"""

from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import verify_db as vdb  # noqa: E402


class FakeApi(vdb.Api):
    """表の行を持っていて、Range の頭と尻で切って返す。answers に返事を積んでおくと、先にそれを返す"""

    def __init__(self, rows: list[dict], answers: list[tuple[int, object]] | None = None) -> None:
        super().__init__("http://127.0.0.1:54421", "sb_publishable_test")
        self.rows = rows
        self.answers = list(answers or [])
        self.calls: list[tuple[str, str]] = []

    def request(self, method, path, body=None, headers=None):
        rng = (headers or {}).get("Range", "")
        self.calls.append((path, rng))
        if self.answers:
            return self.answers.pop(0)
        lo, hi = (int(x) for x in rng.split("-"))
        return 206, self.rows[lo:hi + 1]


class SelectAllTest(unittest.TestCase):
    def setUp(self) -> None:
        self.p = mock.patch.object(vdb, "RETRY_WAITS", [0, 0, 0])
        self.p.start()

    def tearDown(self) -> None:
        self.p.stop()

    def test_reviews_are_read_50_rows_at_a_time(self) -> None:
        rows = [{"id": f"{i:04d}"} for i in range(123)]
        api = FakeApi(rows)
        got = api.select_all("bill_committee_reviews", "id")
        self.assertEqual(got, rows)  # つないだものは、1回で読んだときと同じ
        self.assertEqual([c[1] for c in api.calls], ["0-49", "50-99", "100-149"])

    def test_other_tables_500_rows(self) -> None:
        rows = [{"id": i} for i in range(501)]
        api = FakeApi(rows)
        self.assertEqual(api.select_all("bills", "id"), rows)
        self.assertEqual([c[1] for c in api.calls], ["0-499", "500-999"])

    def test_filter_is_added(self) -> None:
        api = FakeApi([{"id": 1}])
        api.select_all("bills", "id", flt="council_session_id=in.(x)")
        self.assertIn("&council_session_id=in.(x)", api.calls[0][0])

    def test_select_in_splits_values(self) -> None:
        api = FakeApi([])
        api.select_in("bill_contents", "id", "bill_id", [f"b{i}" for i in range(85)])
        self.assertEqual(len(api.calls), 3)  # 40・40・5
        self.assertIn("bill_id=in.(b80,b81,b82,b83,b84)", api.calls[2][0])

    def test_statement_timeout_is_retried(self) -> None:
        rows = [{"id": 1}, {"id": 2}]
        timeout = (500, {"code": "57014", "message": "canceling statement due to statement timeout"})
        api = FakeApi(rows, answers=[timeout, (524, {"message": "cloudflare"})])
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(api.select_all("bill_committee_reviews", "id"), rows)
        self.assertIn("読み直し 2 回目", out.getvalue())

    def test_unreachable_is_retried(self) -> None:
        api = FakeApi([{"id": 1}], answers=[(-1, {"message": "timed out"})])
        with redirect_stdout(io.StringIO()):
            self.assertEqual(api.select_all("tags", "id"), [{"id": 1}])

    def test_gives_up_after_3_retries(self) -> None:
        timeout = (500, {"code": "57014", "message": "statement timeout"})
        api = FakeApi([], answers=[timeout] * 4)
        with redirect_stdout(io.StringIO()), self.assertRaises(vdb.ReadFailed) as cm:
            api.select_all("bill_committee_reviews", "id")
        self.assertEqual(len(api.calls), 4)  # はじめ + やり直し3回
        self.assertIn("57014", str(cm.exception))

    def test_permanent_error_is_not_retried(self) -> None:
        api = FakeApi([], answers=[(400, {"code": "42703", "message": "column does not exist"})])
        with self.assertRaises(vdb.ReadFailed):
            api.select_all("bills", "nope")
        self.assertEqual(len(api.calls), 1)


class MainExitTest(unittest.TestCase):
    """読めなかったときは「照合できず」で 3。照合 NG（1）と区別がつく"""

    def test_unreadable_exits_3(self) -> None:
        class Broken(vdb.Api):
            def request(self, method, path, body=None, headers=None):
                return 500, {"code": "57014", "message": "statement timeout"}

        with (
            mock.patch.object(vdb, "RETRY_WAITS", [0, 0, 0]),
            mock.patch.object(vdb, "target", return_value=("http://127.0.0.1:54421", "sb_publishable_x", "試し")),
            mock.patch.object(vdb, "Api", Broken),
            redirect_stdout(io.StringIO()) as out,
            self.assertRaises(SystemExit) as cm,
        ):
            vdb.main([])
        self.assertEqual(cm.exception.code, vdb.EXIT_UNREADABLE)
        self.assertNotEqual(vdb.EXIT_UNREADABLE, vdb.EXIT_NG)
        self.assertIn("照合できず（読めなかった", out.getvalue())
        self.assertNotIn("照合 NG", out.getvalue())

    def test_target_label(self) -> None:
        self.assertTrue(vdb.target_label("127.0.0.1").startswith("【手元】"))
        self.assertIn("クラウド", vdb.target_label("abcdefgh.supabase.co"))

    def test_parse_sessions(self) -> None:
        self.assertIsNone(vdb.parse_args([]))
        self.assertEqual(vdb.parse_args(["--sessions", "a, b"]), ["a", "b"])

    def test_only_sessions(self) -> None:
        gen = {
            "sessions": [{"slug": "a"}, {"slug": "b"}],
            "tags": [{"label": "t"}],
            "bills": [{"session_slug": "a"}, {"session_slug": "b"}],
            "generalQuestions": [{"session_slug": "b"}],
            "committeeReviews": [{"session_slug": "a"}],
        }
        g = vdb.only_sessions(gen, ["a"])
        self.assertEqual([len(g[k]) for k in ("sessions", "tags", "bills", "generalQuestions", "committeeReviews")], [1, 1, 1, 0, 1])


if __name__ == "__main__":
    unittest.main()
