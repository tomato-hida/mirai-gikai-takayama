"""どの議案についての問いかの札（about_bills。令和5年12月の指定管理者の一括審査2つ。2026-12-18、令和5年 第3段階）の
merge・変換・照合のテスト。

python -m unittest discover -s takayama/scripts -p "test_*.py"
"""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import committee_tool as ct  # noqa: E402
import convert_sessions as cs  # noqa: E402
import verify_seed as vs  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
NUMS = ["議第143号", "議第144号", "議第145号"]
NAMES = {
    "議第143号": "指定管理者の指定について（飛騨たかね工房　ほか2施設）",
    "議第144号": "指定管理者の指定について（道の駅ななもり清見）",
    "議第145号": "指定管理者の指定について（飛驒民俗村）",
}


def ex(no: int, bills: list[str] | None = None, clue: str | None = "「民俗村」（2行）") -> dict:
    e = {"no": no, "question_lines": [no * 10], "answers": [{"lines": [no * 10 + 1]}]}
    if bills is not None:
        e["about_bills"] = {"bills": bills, "clue": clue}
    return e


def review(exchanges: list[dict]) -> dict:
    return {"bill_numbers": list(NUMS), "committee": "産業建設委員会", "shinsa": {"exchanges": exchanges}}


def errors_of(fn) -> list[str]:
    vs.errors.clear()
    fn()
    out = list(vs.errors)
    vs.errors.clear()
    return out


class MergeTest(unittest.TestCase):
    def test_carry(self) -> None:
        es = [
            {"no": 1, "about_bills": {"bills": ["議第145号"], "clue": "「x」（1行）"}},
            {"no": 2, "about_bills": None},
            {"no": 3, "about_bills": {"bills": [], "clue": None}},
            {"no": 4},
        ]
        ct.carry_about_bills(es)
        self.assertEqual(es[0]["about_bills"], {"bills": ["議第145号"], "clue": "「x」（1行）"})
        for e in es[1:]:
            self.assertNotIn("about_bills", e)

    def test_earlier_sessions_have_no_about_bills(self) -> None:
        # 前からの会期のまとめたファイルには、札が1つも無い（merge の形は変わらない）
        for p in sorted((REPO / "takayama" / "committee").glob("*.committee.json")):
            if p.name.startswith("reiwa5-12"):
                continue
            self.assertNotIn('"about_bills"', p.read_text(encoding="utf-8"), p.name)


class ConvertTest(unittest.TestCase):
    def test_tagged_untagged_spanning_and_zero(self) -> None:
        # 札のある・無い・2つにまたがる問い。議第144号は名指しの問いが0
        r = review([ex(1, ["議第145号"]), ex(2), ex(3, ["議第143号", "議第145号"])])
        tags, about = cs.build_about_bills(r, "テスト", NAMES)
        self.assertEqual(tags, [["議第145号"], None, ["議第143号", "議第145号"]])
        self.assertEqual(about["labels"], {"議第143号": "飛騨たかね工房　ほか2施設", "議第144号": "道の駅ななもり清見", "議第145号": "飛驒民俗村"})
        self.assertEqual(list(about["labels"]), NUMS)
        self.assertEqual(about["tagged"], [["議第145号"], ["議第143号", "議第145号"]])
        self.assertFalse(any("議第144号" in x for x in about["tagged"]))

    def test_no_tags_no_field(self) -> None:
        tags, about = cs.build_about_bills(review([ex(1), ex(2)]), "テスト", NAMES)
        self.assertEqual(tags, [None, None])
        self.assertIsNone(about)

    def test_stops(self) -> None:
        cases = {
            "まとまりの外の番号": [ex(1, ["議第146号"])],
            "まとまりの順でない": [ex(1, ["議第145号", "議第143号"])],
            "重なり": [ex(1, ["議第145号", "議第145号"])],
            "bills が空（merge が落とすはず）": [ex(1, [])],
            "clue が無い": [ex(1, ["議第145号"], clue=None)],
        }
        for name, es in cases.items():
            with self.subTest(name), self.assertRaises(SystemExit):
                cs.build_about_bills(review(es), "テスト", NAMES)
        with self.subTest("1件だけの議案"), self.assertRaises(SystemExit):
            r = review([ex(1, ["議第145号"])])
            r["bill_numbers"] = ["議第145号"]
            cs.build_about_bills(r, "テスト", NAMES)
        with self.subTest("件名のかっこが無い"), self.assertRaises(SystemExit):
            cs.build_about_bills(review([ex(1, ["議第145号"])]), "テスト", {**NAMES, "議第144号": "指定管理者の指定について"})

    def test_bill_name_paren(self) -> None:
        self.assertEqual(cs.bill_name_paren("指定管理者の指定について（パスカル清見（道の駅付帯施設））"), "パスカル清見（道の駅付帯施設）")
        self.assertEqual(cs.bill_name_paren("指定管理者の指定について（高山市図書館「煥章館」　ほか9施設）"), "高山市図書館「煥章館」　ほか9施設")
        self.assertIsNone(cs.bill_name_paren("高山市税条例の一部を改正する条例について"))
        # 照合の側の組み方と、どの議案の件名でも同じ
        for p in sorted(cs.DATA_DIR.glob("*.json")):
            if p.name.endswith(cs.QUESTIONS_SUFFIX):
                continue
            for b in json.loads(p.read_text(encoding="utf-8"))["bills"]:
                got = cs.bill_name_paren(b["name"])
                if b["name"].startswith("指定管理者の指定について（"):
                    self.assertEqual(got, vs.bill_paren(b["name"]), b["name"])

    def test_earlier_review_unchanged(self) -> None:
        # 前からの会期の一括審査（令和6年12月の指定管理者の一括審査を含む）は、札を持たない
        for p in sorted((REPO / "takayama" / "committee").glob("*.committee.json")):
            if p.name.startswith("reiwa5-12"):
                continue
            for r in json.loads(p.read_text(encoding="utf-8"))["reviews"]:
                if len(r["bill_numbers"]) > 1 and r["shinsa"].get("exchanges"):
                    tags, about = cs.build_about_bills(r, p.name, None)
                    self.assertIsNone(about)
                    self.assertFalse(any(tags))


class VerifyExchangeTest(unittest.TestCase):
    """verify_seed.verify_about_bills_exchange：記録の行と発言の範囲をこしらえて確かめる"""

    lines = ["", "飛驒民俗村のことですが", "答えます。民俗村は", "", "", "", "", "", "", "問い", "答え"]
    segs = {2: {"start_line": 2, "end_line": 2}, 3: {"start_line": 3, "end_line": 3}}

    def run_case(self, se: dict, ge: dict, nums=NUMS) -> list[str]:
        return errors_of(lambda: vs.verify_about_bills_exchange("やり取り1", se, ge, nums, self.segs, lambda: self.lines))

    def se(self, bills=("議第145号",), clue="「民俗村」（2行）") -> dict:
        return {"no": 1, "question_lines": [2], "answers": [{"lines": [3]}], "about_bills": {"bills": list(bills), "clue": clue}}

    def test_ok(self) -> None:
        self.assertEqual(self.run_case(self.se(), {"about_bills": ["議第145号"]}), [])
        self.assertEqual(self.run_case(self.se(clue="「民俗村は」（3行）"), {"about_bills": ["議第145号"]}), [])
        self.assertEqual(self.run_case({"no": 1}, {}), [])

    def test_broken(self) -> None:
        cases = {
            "生成物の札が違う": (self.se(), {"about_bills": ["議第143号"]}),
            "生成物に札が無い": (self.se(), {}),
            "まとめに札が無いのに生成物にある": ({"no": 1}, {"about_bills": ["議第145号"]}),
            "まとまりの外": (self.se(bills=("議第146号",)), {"about_bills": ["議第146号"]}),
            "まとまりの順でない": (self.se(bills=("議第145号", "議第143号")), {"about_bills": ["議第145号", "議第143号"]}),
            "clue の字が記録の行に無い": (self.se(clue="「高根」（2行）"), {"about_bills": ["議第145号"]}),
            "clue の行がやり取りの外": (self.se(clue="「問い」（10行）"), {"about_bills": ["議第145号"]}),
            "clue の形": (self.se(clue="民俗村"), {"about_bills": ["議第145号"]}),
            "まとめの bills が空": (self.se(bills=()), {}),
        }
        for name, (se, ge) in cases.items():
            with self.subTest(name):
                self.assertNotEqual(self.run_case(se, ge), [], name)


class VerifyReviewTest(unittest.TestCase):
    """verify_seed.verify_about_bills_review：下書きは _drafts_cache にこしらえる"""

    SLUG = "test-about-bills"

    def setUp(self) -> None:
        self.src = review([ex(1, ["議第145号"]), ex(2), ex(3, ["議第143号", "議第145号"])])
        draft = copy.deepcopy(self.src)
        draft["shinsa"]["exchanges"][1]["about_bills"] = {"bills": [], "clue": None}
        vs._drafts_cache[self.SLUG] = [draft]
        self.names = {(self.SLUG, n): v for n, v in NAMES.items()}
        self.rv = {"about_bills": {"labels": {n: cs.bill_name_paren(v) for n, v in NAMES.items()}, "tagged": [["議第145号"], ["議第143号", "議第145号"]]}}
        self.saved = dict(vs.about_bills_totals)

    def tearDown(self) -> None:
        vs._drafts_cache.pop(self.SLUG, None)
        vs.about_bills_totals.update(self.saved)

    def run_case(self, src: dict, rv: dict, bill="議第143号") -> list[str]:
        return errors_of(lambda: vs.verify_about_bills_review("テスト", self.SLUG, src, rv, bill, self.names))

    def test_ok(self) -> None:
        self.assertEqual(self.run_case(self.src, self.rv), [])
        line = vs.verify_about_bills_review("テスト", self.SLUG, self.src, self.rv, "議第143号", self.names)
        self.assertIn("札のあるやり取り 2", line)
        self.assertIn("名指しの問いが無い議案 1", line)
        self.assertIsNone(vs.verify_about_bills_review("テスト", self.SLUG, self.src, self.rv, "議第144号", self.names))

    def test_no_tags(self) -> None:
        src = review([ex(1), ex(2)])
        self.assertEqual(self.run_case(src, {}), [])
        self.assertNotEqual(self.run_case(src, self.rv), [])

    def test_broken(self) -> None:
        def rv_with(**kw) -> dict:
            rv = copy.deepcopy(self.rv)
            rv["about_bills"].update(kw)
            return rv

        cases = {
            "review に about_bills が無い": (self.src, {}),
            "tagged が違う": (self.src, rv_with(tagged=[["議第145号"]])),
            "labels の名前": (self.src, rv_with(labels={**self.rv["about_bills"]["labels"], "議第144号": "道の駅"})),
            "labels の並び": (self.src, rv_with(labels=dict(reversed(list(self.rv["about_bills"]["labels"].items()))))),
            "項目を足す": (self.src, rv_with(clue="x")),
        }
        for name, (src, rv) in cases.items():
            with self.subTest(name):
                self.assertNotEqual(self.run_case(src, rv), [], name)
        with self.subTest("下書きと札が違う"):
            vs._drafts_cache[self.SLUG][0]["shinsa"]["exchanges"][1]["about_bills"] = {"bills": ["議第144号"], "clue": "「x」（1行）"}
            self.assertNotEqual(self.run_case(self.src, self.rv), [])


if __name__ == "__main__":
    unittest.main()
