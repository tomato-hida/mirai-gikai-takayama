"""
answers_tool.py のテスト（高山市版、2026-12-17）。

  python -m unittest takayama/scripts/test_answers_tool.py

標準ライブラリだけで動く。いまは、答弁の下書きの注記の欄（doubts・clue・note・irregular の what・unmatched の reason・_note）の、
理事者・事務局の氏名の確かめを見る。議員の氏名はよい。わざと氏名を入れた下書きで止まること（否定のテスト）を確かめる。
テストの中に実在の氏名は書かない（会議録の名簿から引くか、作った氏名を使う）。
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import answers_tool as at  # noqa: E402

SESSION = "reiwa8-06-teireikai"
SOURCE = "丸山純平.json"


def fake_roster() -> tuple[dict[str, str], dict[str, str], set[str]]:
    """作った氏名の、理事者・事務局の名簿（氏名→役職、氏→役職、役職）。"""
    names = {"甲野太郎": "市長", "丁田次郎": "教育委員会事務局長", "戊井四郎": "事務局長"}
    surnames = {"甲野": "市長", "丁田": "教育委員会事務局長", "戊井": "事務局長"}
    return names, surnames, set(at.OFFICIAL_TITLES) | set(names.values())


class NoteNamesUnitTest(unittest.TestCase):
    def hits(self, text: str) -> list[str]:
        return at.official_name_hits(text, fake_roster())

    def test_full_name(self) -> None:
        self.assertEqual(self.hits("甲野太郎の答弁"), ["理事者・事務局の氏名（市長）が入っています"])

    def test_surname_role(self) -> None:
        self.assertTrue(self.hits("「そこで、甲野市長は」"))
        self.assertTrue(self.hits("甲野さんは"))

    def test_kyokucho_hole(self) -> None:
        # 名簿の役職が「事務局長」でも、「（氏）議会事務局長」「（氏）教育委員会事務局長」に当てる
        self.assertTrue(self.hits("戊井議会事務局長が"))
        self.assertTrue(self.hits("丁田教育委員会事務局長が"))
        self.assertTrue(self.hits("丁田事務局長が"))

    def test_not_person(self) -> None:
        self.assertEqual(self.hits("高山市長と金森氏"), [])

    def test_note_fields(self) -> None:
        d = {"_note": "a", "doubts": ["b"], "items": [{"item": "1-①", "clue": "c", "note": "d"}],
             "irregular": [{"lines": [1], "what": "e"}], "unmatched": [{"lines": [2], "reason": "f"}]}
        self.assertEqual([t for _, t in at.note_fields(d)], list("abcdef"))


class RosterTest(unittest.TestCase):
    def test_long_role_single_space(self) -> None:
        # 役職が長い行（役職と氏名のあいだの全角の空白が1つ）も名簿に入る
        m = at.ROSTER_LINE.fullmatch("　　飛騨高山プロモーション戦略部長　甲野太郎君")
        self.assertEqual((m.group(1), m.group(2)), ("飛騨高山プロモーション戦略部長", "甲野太郎"))
        m = at.ROSTER_LINE.fullmatch("　　農政部長　　　　　　　　　　　　甲　太郎君")
        self.assertEqual((m.group(1), m.group(2)), ("農政部長", "甲　太郎"))

    def test_session_roster(self) -> None:
        at.use_session(SESSION)
        names, surnames, roles = at.official_roster()
        self.assertIn("市長", names.values())
        self.assertIn("事務局長", names.values())
        # 議員は入らない
        self.assertFalse(set(names) & {n.replace("　", "") for n in member_names()})


def member_names() -> set[str]:
    out = set()
    for stem in at.DATE_FILE.values():
        sec = ""
        for line in (at.REPO_ROOT / at.KAIGI_DIR / f"{stem}.txt").read_bytes().decode("utf-8").split("\r\n"):
            if line.startswith("◯"):
                sec = line
            elif sec.startswith("◯出席議員"):
                m = at.ROSTER_LINE.fullmatch(line)
                if m:
                    out.add(m.group(2))
    return out


class NoteNamesInCheckTest(unittest.TestCase):
    """check_draft：前の会期の下書きを写し、注記の欄に、会議録の名簿の理事者・事務局の氏名を入れると止まる（否定のテスト）。"""

    def setUp(self) -> None:
        at.use_session(SESSION)
        names, surnames, _ = at.official_roster()
        self.mayor = next(n for n, r in names.items() if r == "市長")
        self.mayor_sur = next(s for s, r in surnames.items() if r == "市長")
        self.kyoku_sur = next(s for s, r in surnames.items() if r == "事務局長")

    def run_with(self, edit) -> list[str]:
        src = at.SESSIONS[SESSION]["drafts"] / SOURCE
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / SOURCE
            shutil.copy(src, dst)
            d = json.loads(dst.read_text(encoding="utf-8"))
            edit(d)
            dst.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            return at.check_draft(dst, quiet=True)

    def test_as_is(self) -> None:
        self.assertEqual(self.run_with(lambda d: None), [])

    def test_doubts_full_name(self) -> None:
        errs = self.run_with(lambda d: d.setdefault("doubts", []).append(f"{self.mayor}の答弁"))
        self.assertTrue(any(e.startswith("doubts[") and "理事者・事務局の氏名（市長）" in e for e in errs), errs)

    def test_clue_quote(self) -> None:
        # 記録の引用（「」の中）でも、clue では止まる
        def edit(d: dict) -> None:
            it = next(x for x in d["items"] if x.get("clue"))
            it["clue"] += f"「{self.mayor_sur}市長に伺います」"
        errs = self.run_with(edit)
        self.assertTrue(any(".clue:" in e and "「氏＋役職」" in e for e in errs), errs)

    def test_note_irregular_unmatched(self) -> None:
        def edit(d: dict) -> None:
            it = next(x for x in d["items"])
            it["note"] = f"{self.kyoku_sur}議会事務局長が"
            d.setdefault("irregular", []).append({"lines": [1], "what": f"{self.mayor_sur}さんが"})
        errs = self.run_with(edit)
        self.assertTrue(any(".note:" in e for e in errs), errs)
        self.assertTrue(any(e.startswith("irregular[") for e in errs), errs)

    def test_summary_kyokucho_hole(self) -> None:
        # 要約の確かめも「（氏）議会事務局長」に当たる
        def edit(d: dict) -> None:
            for it in d["items"]:
                for ex in it.get("exchanges") or []:
                    a = ex["answers"][0]
                    a["summary"] = a["summary"][:-1] + f"と{self.kyoku_sur}議会事務局長が述べた。"
                    return
        errs = self.run_with(edit)
        self.assertTrue(any("＋役職」の形の名前" in e for e in errs), errs)

    def test_member_ok(self) -> None:
        member = sorted(member_names())[0].replace("　", "")
        self.assertEqual(self.run_with(lambda d: d.setdefault("doubts", []).append(f"{member}議員の問い")), [])


if __name__ == "__main__":
    unittest.main()
