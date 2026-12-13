"""
議案・一般質問の id（UUID v5）のテスト（高山市版、2026-12-13）。

  python -m unittest takayama/scripts/test_stable_ids.py

標準ライブラリだけで動く。
"""

from __future__ import annotations

import sys
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import convert_sessions as cs  # noqa: E402


class StableIdTest(unittest.TestCase):
    def test_same_name_same_id(self) -> None:
        a = cs.stable_id(cs.bill_id_name("reiwa8-03-teireikai", "議第28号"))
        b = cs.stable_id(cs.bill_id_name("reiwa8-03-teireikai", "議第28号"))
        self.assertEqual(a, b)

    def test_different_name_different_id(self) -> None:
        ids = {
            cs.stable_id(cs.bill_id_name("reiwa8-03-teireikai", "議第28号")),
            cs.stable_id(cs.bill_id_name("reiwa8-03-teireikai", "議第29号")),
            # 年が違えば同じ番号でも別の議案（高山市は暦年ごとに番号を振り直す）
            cs.stable_id(cs.bill_id_name("reiwa7-03-teireikai", "議第28号")),
            cs.stable_id(cs.question_id_name("reiwa8-03-teireikai", 1)),
            cs.stable_id(cs.question_id_name("reiwa8-03-teireikai", 2)),
            cs.stable_id(cs.question_id_name("reiwa7-03-teireikai", 1)),
        }
        self.assertEqual(len(ids), 6)

    def test_uuid_v5(self) -> None:
        u = uuid.UUID(cs.stable_id(cs.bill_id_name("reiwa8-03-teireikai", "議第28号")))
        self.assertEqual(u.version, 5)

    def test_namespace_is_fixed(self) -> None:
        # 名前空間を変えると、公開したあとの URL が全部変わる。変えたらこのテストが落ちる
        self.assertEqual(str(cs.ID_NAMESPACE), "07f0ced4-7b34-445a-9221-e8f80482045e")
        self.assertEqual(
            cs.stable_id("bill:reiwa8-03-teireikai:議第28号"),
            str(uuid.uuid5(uuid.UUID("07f0ced4-7b34-445a-9221-e8f80482045e"), "bill:reiwa8-03-teireikai:議第28号")),
        )


if __name__ == "__main__":
    unittest.main()
