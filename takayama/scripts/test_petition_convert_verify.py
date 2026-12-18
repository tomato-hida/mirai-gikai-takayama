"""
請願の審査（shinsa.petition。令和5年6月の福祉文教 請願第1号）と委員長の問い（chair_question。令和5年6月の総務環境 議第55号の262行）の、
変換（convert_sessions.py）と照合（verify_seed.py）のテスト（高山市版、2026-12-18、令和5年 第11段階 F）。

  python -m unittest takayama/scripts/test_petition_convert_verify.py

標準ライブラリだけで動く。下書き（takayama/committee/drafts/reiwa5-06-teireikai）を一時のファイルにまとめ（merge）、委員会の記録を読む（書かない）。
このファイルには、請願者・医師・病院長の氏名を書かない。氏名が要るテストは、表の hidden_names から実行時に記録の字を取り出して使う。
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import committee_tool as ct  # noqa: E402
import convert_sessions as cs  # noqa: E402
import verify_seed as vs  # noqa: E402

# 公開用の写し（記録の氏名は●に置きかえ済み。public_redact.py）の中で流しているか。そこでは本物の氏名の試験を飛ばす
RECORD_REDACTED = not ct.hidden_names(ct.SESSIONS["reiwa5-06-teireikai"]["fukushi-bunkyou"])[0]
ct.HIDDEN_REDACTED.clear()

SESSION = "reiwa5-06-teireikai"
_MERGED: dict | None = None


def merged() -> dict:
    """下書きを一時のファイルにまとめる（テストの中で1回）。"""
    global _MERGED
    if _MERGED is None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "m.json"
            with contextlib.redirect_stdout(io.StringIO()):
                ct.cmd_merge(SESSION, out)
            _MERGED = json.loads(out.read_text(encoding="utf-8"))
    return copy.deepcopy(_MERGED)


def review_of(num: str) -> dict:
    m = merged()
    r = next(x for x in m["reviews"] if x["bill_numbers"] == [num])
    r["session"] = SESSION
    return r


def hidden_words() -> set[str]:
    out: set[str] = set()
    for c in ct.SESSIONS[SESSION].values():
        got, errs = ct.hidden_names(c)
        assert not errs, errs
        for ws in got.values():
            out |= ws
    return out


def verify_petition(r: dict, rv: dict) -> list[str]:
    vs.errors.clear()
    for k in vs.petition_totals:
        vs.petition_totals[k] = 0
    vs.verify_petition("テスト", r, rv, cs.committee_members(r))
    out = list(vs.errors)
    vs.errors.clear()
    return out


class PetitionConvertTest(unittest.TestCase):
    def setUp(self) -> None:
        self.r = review_of("請願第1号")
        self.rv, self.search = cs.build_committee_review(self.r, "テスト")
        self.pt = self.rv["petition"]

    def test_shape_and_counts(self) -> None:
        pt = self.pt
        self.assertEqual(list(pt), ["result", "introducers", "hearing", "ronten_more_statements", "opening", "unanswered", "close"])
        self.assertEqual(pt["result"], "不採択")
        hx = pt["hearing"]["exchanges"]
        self.assertEqual(len(hx), 15)
        kinds = [a["role"] for e in hx for a in e["answers"]]
        self.assertEqual((kinds.count("請願者（参考人）"), kinds.count("紹介議員")), (14, 1))
        # 紹介議員だけ氏名を持つ。請願者は名前を持たない
        for e in hx:
            for a in e["answers"]:
                self.assertEqual("speaker" in a, a["role"] == "紹介議員")
        self.assertEqual(len(pt["hearing"]["unanswered"]), 2)
        self.assertEqual(len(pt["ronten_more_statements"]), 3)
        # 審査の日の質疑：答えのあるもの 10、答えの無い問い 2 → exchange_count 12
        self.assertEqual(len(self.rv["exchanges"]), 10)
        self.assertEqual(len(pt["unanswered"]), 2)
        self.assertEqual(cs.committee_counts(self.rv)["exchange_count"], 12)
        self.assertTrue(all(a["role"] == "紹介議員" and a["speaker"] for e in self.rv["exchanges"] for a in e["answers"]))
        # 行番号・ファイル・挨拶の欄は運ばない
        text = json.dumps(pt, ensure_ascii=False)
        for k in ('"line"', '"lines"', '"file"', '"range"', '"greetings"', '"reason"'):
            self.assertNotIn(k, text)

    @unittest.skipIf(RECORD_REDACTED, "公開用の写し（記録の氏名は●に置きかえ済み）の中では、本物の氏名の試験は流さない")
    def test_no_hidden_names(self) -> None:
        words = hidden_words()
        self.assertTrue(words)
        text = json.dumps(self.rv, ensure_ascii=False) + self.search
        self.assertFalse(any(w in text for w in words))

    def test_search_text_has_petition_parts(self) -> None:
        lines = self.search.split("\n")
        self.assertIn(self.pt["hearing"]["explanation"]["summary"], lines)
        self.assertIn(self.pt["close"], lines)
        self.assertLess(lines.index(self.pt["hearing"]["explanation"]["summary"]), lines.index(self.rv["exchanges"][0]["question"]))

    def test_verify_ok(self) -> None:
        self.assertEqual(verify_petition(self.r, self.rv), [])

    def test_verify_stops(self) -> None:
        def ex(rv):
            return rv["petition"]["hearing"]["exchanges"]

        cases = {
            "結果の字": lambda r, rv: rv["petition"].update(result="採択"),
            "答えた人の種類（理事者の役職に）": lambda r, rv: ex(rv)[0]["answers"][0].update(role="総務課長"),
            "請願者の答えに名前を足す": lambda r, rv: ex(rv)[0]["answers"][0].update(speaker="だれか"),
            "紹介議員の名前を落とす": lambda r, rv: next(a for e in ex(rv) for a in e["answers"] if a["role"] == "紹介議員").pop("speaker"),
            "やり取りを落とす": lambda r, rv: ex(rv).pop(),
            "答えの無い発言を落とす": lambda r, rv: rv["petition"]["hearing"]["unanswered"].pop(),
            "始めの言葉の字（両方）": lambda r, rv: (
                r["shinsa"]["petition"]["hearing"]["opening"][0].update(text="こちらで書いた言葉。"),
                rv["petition"]["hearing"]["opening"].__setitem__(0, "こちらで書いた言葉。"),
            ),
            "挨拶の欄に長い発言（両方は数えない）": lambda r, rv: r["shinsa"]["petition"]["hearing"]["greetings"][0].update(
                lines=list(r["shinsa"]["petition"]["hearing"]["explanation"]["lines"])
            ),
            "質疑を終える言葉": lambda r, rv: rv["petition"].update(close=rv["petition"]["close"][:-1]),
            "項目を足す": lambda r, rv: rv["petition"].update(lines=[1]),
        }
        for name, mutate in cases.items():
            with self.subTest(name):
                r = copy.deepcopy(self.r)
                rv = copy.deepcopy(self.rv)
                mutate(r, rv)
                self.assertNotEqual(verify_petition(r, rv), [], name)

    def test_convert_stops(self) -> None:
        def first_answer(sh):
            return sh["petition"]["hearing"]["exchanges"][0]["answers"][0]

        for name, mutate in {
            "答えた人の種類の字": lambda sh: first_answer(sh).update(role="理事者"),
            "紹介議員でない議員を紹介議員に": lambda sh: next(
                a for e in sh["exchanges"] for a in e["answers"]
            ).update(role="紹介議員（益田大輔委員）"),
            "知らない項目": lambda sh: sh["petition"].update(extra=1),
            "結果が採決の行に無い": lambda sh: sh["petition"].update(result="採択"),
        }.items():
            with self.subTest(name):
                r = copy.deepcopy(self.r)
                mutate(r["shinsa"])
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                    cs.build_committee_review(r, "テスト")


class HiddenNamesTest(unittest.TestCase):
    def gen(self) -> dict:
        r = review_of("請願第1号")
        rv, search = cs.build_committee_review(r, "テスト")
        row = {"session_slug": SESSION, "bill_number": "請願第1号", "review": rv, "search_text": search}
        return {"bills": [], "generalQuestions": [], "committeeReviews": [row]}

    def run_hidden(self, gen: dict) -> list[str]:
        vs.errors.clear()
        vs.hidden_totals["sessions"].clear()
        vs.hidden_totals["names"] = vs.hidden_totals["rows"] = 0
        vs.verify_hidden_names(gen)
        out = list(vs.errors)
        vs.errors.clear()
        return out

    def test_ok(self) -> None:
        self.assertEqual(self.run_hidden(self.gen()), [])

    @unittest.skipIf(RECORD_REDACTED, "公開用の写し（記録の氏名は●に置きかえ済み）の中では、本物の氏名の試験は流さない")
    def test_planted_name_stops_without_echo(self) -> None:
        words = hidden_words()
        name = min(words, key=len)
        for where in ("review", "bill", "question"):
            with self.subTest(where):
                g = self.gen()
                if where == "review":
                    g["committeeReviews"][0]["review"]["petition"]["hearing"]["explanation"]["summary"] += name
                elif where == "bill":
                    g["bills"].append({"session_slug": SESSION, "bill_number": "議第1号", "summary": name})
                else:
                    g["generalQuestions"].append({"session_slug": SESSION, "questioner_name": "x", "answer": name})
                errs = self.run_hidden(g)
                self.assertTrue(errs)
                self.assertFalse(any(w in e for e in errs for w in words))

    @unittest.skipIf(RECORD_REDACTED, "公開用の写し（記録の氏名は●に置きかえ済み）の中では、本物の氏名の試験は流さない")
    def test_other_session_not_checked(self) -> None:
        # ほかの会期の行は見ない（同じ氏の別の話で止まらないように）
        name = min(hidden_words(), key=len)
        g = self.gen()
        g["bills"].append({"session_slug": "reiwa8-09-teireikai", "bill_number": "請願第1号", "summary": name})
        self.assertEqual(self.run_hidden(g), [])


class ChairQuestionTest(unittest.TestCase):
    def test_marked_and_title(self) -> None:
        r = review_of("議第55号")
        marked = [e for e in r["shinsa"]["exchanges"] if e.get("chair_question")]
        self.assertEqual([e["question_lines"] for e in marked], [[262]])
        rv, _ = cs.build_committee_review(r, "テスト")
        titled = [e for e in rv["exchanges"] if e["questioner_title"] == "委員長"]
        self.assertEqual(len(titled), 1)
        self.assertNotIn("chair_question", json.dumps(rv, ensure_ascii=False))

    def test_chair_title_without_mark_stops(self) -> None:
        r = review_of("議第55号")
        next(e for e in r["shinsa"]["exchanges"] if e.get("chair_question")).pop("chair_question")
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            cs.build_committee_review(r, "テスト")

    def test_mark_on_member_question_stops(self) -> None:
        r = review_of("議第55号")
        next(e for e in r["shinsa"]["exchanges"] if not e.get("chair_question")).update(chair_question=True)
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            cs.build_committee_review(r, "テスト")

    def test_mark_chair_questions_only_table_lines(self) -> None:
        r = review_of("議第55号")
        for e in r["shinsa"]["exchanges"]:
            e.pop("chair_question", None)
        ct.mark_chair_questions(r, ct.SESSIONS[SESSION])
        self.assertEqual([e["question_lines"] for e in r["shinsa"]["exchanges"] if e.get("chair_question")], [[262]])
        other = review_of("議第54号")
        before = copy.deepcopy(other)
        ct.mark_chair_questions(other, ct.SESSIONS[SESSION])
        self.assertEqual(other, before)


if __name__ == "__main__":
    unittest.main()
