"""市長の答弁の索引（convert_sessions.py の build_mayor_index）の試し。

  python -m unittest takayama/scripts/test_mayor.py
"""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import convert_sessions  # noqa: E402


def load_seed() -> dict:
    t = convert_sessions.OUT_FILE.read_text(encoding="utf-8")
    a, b = convert_sessions.BEGIN_MARK, convert_sessions.END_MARK
    return json.loads(t[t.index(a) + len(a) : t.index(b)])


def build(seed: dict, referrals: dict) -> dict:
    return convert_sessions.build_mayor_index(seed["sessions"], seed["bills"], seed["committeeReviews"], seed["generalQuestions"], referrals)


class MayorIndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.seed = load_seed()
        cls.referrals = convert_sessions.load_referrals()
        cls.index = build(cls.seed, cls.referrals)
        cls.by = {s["slug"]: s for s in cls.index["sessions"]}

    def test_totals(self) -> None:
        self.assertEqual(sum(s["question_answers"] for s in self.index["sessions"]), 276)
        self.assertEqual(sum(s["committee_answers"] for s in self.index["sessions"]), 104)

    def test_committee_answers_have_question(self) -> None:
        # 委員会の答弁は、全部に問いと委員の名前がある。問いの字は seed のまま
        seen = {(r["session_slug"], r["committee_name"], e["question"]) for r in self.seed["committeeReviews"] for e in r["review"]["exchanges"]}
        for s in self.index["sessions"]:
            for r in s["reviews"]:
                for e in r["exchanges"]:
                    self.assertTrue(e["questioner"] and e["question"] and e["answers"])
                    self.assertIn((s["slug"], r["committee"], e["question"]), seen)

    def test_others(self) -> None:
        # 同じ問いに、市長のほかの人も答えた印。小項目が同じでも、別の再質問への答弁は「同じ問い」にしない
        q = [a for s in self.index["sessions"] for x in s["questions"] for t in x["topics"] for a in t["answers"]]
        c = [e for s in self.index["sessions"] for r in s["reviews"] for e in r["exchanges"]]
        self.assertEqual((sum(a["others"] for a in q), sum(e["others"] for e in c)), (43, 28))
        same_item = {"exchanges": [{"answers": [{"answer_summary": x, "answerer_role": r, "kind": k} for x, r, k in (("a", "部長", "main"), ("b", "市長", "re"), ("c", "部長", "re"), ("d", "市長", "re"))]}]}
        raw = {
            "items": [
                {
                    "exchanges": [
                        {"answers": [{"answerer_role": "部長", "summary": "a"}]},
                        {"answers": [{"answerer_role": "市長", "summary": "b"}]},
                        {"answers": [{"answerer_role": "部長", "summary": "c"}, {"answerer_role": "市長", "summary": "d"}]},
                    ]
                }
            ]
        }
        self.assertEqual([(a["summary"], a["others"]) for a in convert_sessions.mayor_topic_answers(same_item, raw, "t")], [("b", False), ("d", True)])

    def test_newest_first(self) -> None:
        start = {s["slug"]: s["start_date"] for s in self.seed["sessions"]}
        dates = [start[s["slug"]] for s in self.index["sessions"]]
        self.assertEqual(dates, sorted(dates, reverse=True))
        self.assertEqual(len(dates), len(self.seed["sessions"]))

    def test_states(self) -> None:
        # 0（確かめた）・一部だけ・まだ・無い を分ける
        s = self.by["reiwa8-06-teireikai"]
        self.assertEqual((s["committee_state"], s["committee_answers"]), ("loaded", 0))
        s = self.by["reiwa8-09-teireikai"]
        self.assertEqual((s["committee_state"], s["referred_bills"], s["reviewed_bills"]), ("partial", 19, 1))
        s = self.by["reiwa8-12-teireikai"]
        self.assertEqual((s["question_state"], s["committee_state"]), ("pending", "pending"))
        s = self.by["reiwa8-01-rinjikai"]
        self.assertEqual((s["question_state"], s["committee_state"]), ("none", "none"))

    def test_joint_review_once(self) -> None:
        # 一括審査は、まとまりで1つ（議案の名前を並べる）
        joint = [r for s in self.index["sessions"] for r in s["reviews"] if len(r["bills"]) > 1]
        self.assertTrue(joint)
        for s in self.index["sessions"]:
            keys = [(r["committee"], b["number"]) for r in s["reviews"] for b in r["bills"]]
            self.assertEqual(len(keys), len(set(keys)), s["slug"])

    def test_only_exact_role(self) -> None:
        seed = copy.deepcopy(self.seed)
        # 「市長」1つを「副市長」に変えると、1つ減る
        a = next(a for q in seed["generalQuestions"] for t in q["topics"] for e in t.get("exchanges", []) for a in e["answers"] if a["answerer_role"] == "市長")
        a["answerer_role"] = "副市長"
        idx = build(seed, self.referrals)
        self.assertEqual(sum(s["question_answers"] for s in idx["sessions"]), 275)

    def test_stops_on_other_day_answer(self) -> None:
        # 別の日の委員会での市長の答弁が出てきたら、日付の出し方を決めるまで止まる
        seed = copy.deepcopy(self.seed)
        a = next(a for r in seed["committeeReviews"] for e in r["review"]["exchanges"] for a in e["answers"] if a["role"] == "市長")
        a["date"] = "2025-12-17"
        with self.assertRaises(SystemExit):
            build(seed, self.referrals)


if __name__ == "__main__":
    unittest.main()
