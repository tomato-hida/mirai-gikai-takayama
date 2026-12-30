"""議員の表（members_tool.py check）と、議員ごとの索引（convert_sessions.py の build_members_index）の試し。

  python -m unittest takayama/scripts/test_members.py
"""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import convert_sessions  # noqa: E402
import members_tool  # noqa: E402

GENERATED = convert_sessions.OUT_FILE


def load_seed() -> dict:
    t = GENERATED.read_text(encoding="utf-8")
    a, b = convert_sessions.BEGIN_MARK, convert_sessions.END_MARK
    return json.loads(t[t.index(a) + len(a) : t.index(b)])


class MembersTableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(members_tool.MEMBERS_FILE.read_text(encoding="utf-8"))

    def test_real_table_ok(self) -> None:
        self.assertEqual(members_tool.check(self.data), [])

    def test_name_not_on_seat_line(self) -> None:
        d = copy.deepcopy(self.data)
        d["members"][7]["name"] = "水野千恵子"  # 惠 → 恵
        errs = members_tool.check(d)
        self.assertTrue(any("8番水野千恵子議員" in e for e in errs), errs)

    def test_wrong_line_for_presiding(self) -> None:
        d = copy.deepcopy(self.data)
        d["presiding"][0]["source"]["line"] += 1
        self.assertTrue(any("議長に当選" in e for e in members_tool.check(d)))

    def test_resigned(self) -> None:
        # 辞職（議員 第3段階）：諸般の報告の行・欠員の行・辞職のあとの通告
        resigned = [m["name"] for m in self.data["members"] if m.get("resigned")]
        self.assertEqual(resigned, ["益田大輔"])
        i = next(i for i, m in enumerate(self.data["members"]) if m.get("resigned"))
        d = copy.deepcopy(self.data)
        d["members"][i]["resigned"]["date"] = "2026-08-18"  # 日がちがう
        self.assertTrue(any("8月18日、益田大輔議員から" in e for e in members_tool.check(d)))
        d = copy.deepcopy(self.data)
        d["members"][i]["resigned"]["source"]["line"] += 1
        self.assertTrue(any("辞職 益田大輔" in e for e in members_tool.check(d)))
        d = copy.deepcopy(self.data)
        d["members"][i]["resigned"]["vacancy_source"]["line"] -= 1
        self.assertTrue(any("欠員" in e for e in members_tool.check(d)))
        d = copy.deepcopy(self.data)
        d["members"][i]["resigned"]["date"] = "2026-05-01"  # 辞職のあとの会期（6月）に通告がある形
        errs = members_tool.check(d)
        self.assertTrue(any("辞職のあとの会期 reiwa8-06-teireikai" in e for e in errs), errs)

    def test_current_party_from_roster(self) -> None:
        # いまの会派（市の会派別名簿。2026-12-30）
        d = copy.deepcopy(self.data)
        self.assertEqual(sum(1 for m in d["members"] if m.get("party")), 23)
        i = next(i for i, m in enumerate(d["members"]) if m["name"] == "石原正裕")
        del d["members"][i]["party"]
        self.assertTrue(any("いまの会派 石原正裕：party がありません" in e for e in members_tool.check(d)))
        d = copy.deepcopy(self.data)
        j = next(i for i, m in enumerate(d["members"]) if m.get("resigned"))
        d["members"][j]["party"] = "無会派"
        self.assertTrue(any("辞職した議員が party" in e for e in members_tool.check(d)))
        d = copy.deepcopy(self.data)
        d["party_roster"]["pdf_url"] = "https://example.com/x.pdf"
        self.assertTrue(any("pdf_url" in e for e in members_tool.check(d)))
        # 名簿のあとの会期（12月）の通告の会派と違えば、名簿が古いので止める
        d = copy.deepcopy(self.data)
        k = next(i for i, m in enumerate(d["members"]) if m["name"] == "倉田博之")
        d["members"][k]["party"] = "未来"
        errs = members_tool.check(d)
        self.assertTrue(any("会派別名簿を見直す" in e and "reiwa8-12-teireikai" in e for e in errs), errs)
        # 名簿の日を前にずらすと、9月の通告（中村匠郎のあかつき）も照らす。どれも同じなので違いは出ない
        d = copy.deepcopy(self.data)
        d["party_roster"]["as_of"] = "2026-08-01"
        self.assertEqual(members_tool.check(d), [])

    def test_parse_roster(self) -> None:
        # pdftotext -raw の字の形（会派・構成人数・1人目が1行、続く人が1行ずつ。代表者は◎）
        text = (
            "高山市議会議員 会派別名簿 （令和8年10月14日現在)\n会 派 名 構成人数 代表者 構 成 員\n"
            "あかつき ５名 中村匠郎\n戸田柳平\n◎ 水野千惠子\n石原正裕\n西本泰輝\n"
            "新政たかやま ３名 伊東寿充\n西田　稔\n◎ 水門義昭\n"
            "無会派 １名 榎　隆司（議長）\n\f"
        )
        as_of, groups, spaced = members_tool.parse_roster(text)
        self.assertEqual(as_of, "2026-10-14")
        self.assertEqual(
            groups,
            [
                ("あかつき", 5, ["中村匠郎", "戸田柳平", "水野千惠子", "石原正裕", "西本泰輝"]),
                ("新政たかやま", 3, ["伊東寿充", "西田稔", "水門義昭"]),
                ("無会派", 1, ["榎隆司"]),
            ],
        )
        self.assertEqual(len(spaced), 2)
        errs, rows = members_tool.roster_compare(self.data, text)
        # この字には一部の会派しかないので、名簿に無い人が出る。名簿にある人の会派は表と同じ
        self.assertFalse(any("違います" in e and "名簿の会派" in e for e in errs), errs)
        self.assertTrue(any("倉田博之 が名簿にありません" in e for e in errs))
        bad = text.replace("あかつき ５名", "あかつき ４名")
        errs, _ = members_tool.roster_compare(self.data, bad)
        self.assertTrue(any("構成人数 4名" in e for e in errs), errs)
        bad = text.replace("石原正裕", "XX").replace("伊東寿充", "石原正裕")
        errs, _ = members_tool.roster_compare(self.data, bad)
        self.assertTrue(any("石原正裕 の名簿の会派「新政たかやま」と表「あかつき」" in e for e in errs), errs)

    def test_until_must_be_next_election(self) -> None:
        d = copy.deepcopy(self.data)
        d["presiding"][0]["until"] = None
        self.assertTrue(any("until" in e for e in members_tool.check(d)))

    def test_committee_member_order_and_chair(self) -> None:
        d = copy.deepcopy(self.data)
        ms = d["standing_committees"][0]["committees"]["総務環境委員会"]
        ms[0], ms[1] = ms[1], ms[0]
        self.assertTrue(any("記録の並び" in e for e in members_tool.check(d)))
        d = copy.deepcopy(self.data)
        d["committee_chairs"][0]["committees"]["総務環境委員会"]["委員長"] = "倉田博之"
        errs = members_tool.check(d)
        self.assertTrue(any("同副委員長" in e for e in errs))
        self.assertTrue(any("そのときの委員にいません" in e for e in errs))

    def test_party_must_match_notice(self) -> None:
        d = copy.deepcopy(self.data)
        d["members"][18]["parties"][0]["party"] = "創政クラブ"
        errs = members_tool.check(d)
        self.assertTrue(any("通告の字" in e for e in errs), errs)
        d = copy.deepcopy(self.data)
        d["members"][18]["parties"][0]["sessions"].pop()
        self.assertTrue(any("抜け" in e for e in members_tool.check(d)))

    def test_unknown_names(self) -> None:
        errs = members_tool.check(self.data, committee_names={"だれか"})
        self.assertTrue(any("委員会の問いをした人「だれか」" in e for e in errs))


class MembersIndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.seed = load_seed()
        cls.index = convert_sessions.build_members_index(cls.seed["sessions"], cls.seed["bills"], cls.seed["committeeReviews"], cls.seed["generalQuestions"])

    def test_total_matches_exchange_count(self) -> None:
        total = sum(e["questions"] for m in self.index["members"] for e in m["reviews"])
        self.assertEqual(total, 4787)
        self.assertEqual(self.index["exchange_total"], 4787)

    def test_joint_review_once(self) -> None:
        joint = [e for m in self.index["members"] for e in m["reviews"] if len(e["bills"]) > 1]
        self.assertTrue(joint)
        keys = [(m["name"], e["session"], e["committee"], tuple(b["number"] for b in e["bills"])) for m in self.index["members"] for e in m["reviews"]]
        self.assertEqual(len(keys), len(set(keys)))
        # まとまりの議案のどれでも、同じ人の行は1つだけ
        for m in self.index["members"]:
            seen = [(e["session"], e["committee"], b["number"]) for e in m["reviews"] for b in e["bills"]]
            self.assertEqual(len(seen), len(set(seen)), m["name"])

    def test_chair_question_and_hearing(self) -> None:
        # 委員長の問い（令和5年6月の総務環境 議第55号）も、問いをした人として数える
        chair = [x["questioner"] for r in self.seed["committeeReviews"] for x in r["review"]["exchanges"] if x["questioner_title"] == "委員長"]
        self.assertEqual(len(chair), 1)
        hearing = sum(e["hearing_questions"] for m in self.index["members"] for e in m["reviews"])
        self.assertEqual(hearing, 15)

    def test_bill_ids_are_seed_ids(self) -> None:
        ids = {(b["session_slug"], b["bill_number"]): b["id"] for b in self.seed["bills"]}
        for m in self.index["members"]:
            for e in m["reviews"]:
                for b in e["bills"]:
                    self.assertEqual(ids[(e["session"], b["number"])], b["id"])

    def test_no_names_of_others(self) -> None:
        # 索引に入る人の名前は、議員の表の24人だけ（職員・請願者などの氏名は入らない）
        text = json.dumps(self.index, ensure_ascii=False)
        names = {m["name"] for m in self.index["members"]}
        for r in self.seed["committeeReviews"]:
            for a in (x for e in r["review"]["exchanges"] for x in e["answers"]):
                if a.get("speaker") and a["speaker"] not in names:
                    self.assertNotIn(a["speaker"], text)

    def test_order_newest_session_first(self) -> None:
        start = {s["slug"]: s["start_date"] for s in self.seed["sessions"]}
        for m in self.index["members"]:
            dates = [start[e["session"]] for e in m["reviews"]]
            self.assertEqual(dates, sorted(dates, reverse=True), m["name"])


    def test_discussion_only_rows(self) -> None:
        # 問いが0でも、委員間討議で発言した議案は入る（56組）。問いをした議案の組は953のまま
        zero = [e for m in self.index["members"] for e in m["reviews"] if e["questions"] == 0 and e["hearing_questions"] == 0]
        self.assertEqual(len(zero), 56)
        self.assertTrue(all(e["discussion"] for e in zero))
        self.assertEqual(sum(len(m["reviews"]) for m in self.index["members"]) - len(zero), 953)

    def test_chair_general_questions(self) -> None:
        # 断り書きの案B：議長の間の一般質問は0。議長の期間に一般質問を1つ足すと数える
        self.assertEqual(self.index["chair_general_questions"], 0)
        gq = copy.deepcopy(self.seed["generalQuestions"])
        q = next(x for x in gq if x["questioner_name"] == "榎隆司")
        q["question_date"] = "2026-06-10"  # 榎隆司は 2026-05-11 から議長
        idx = convert_sessions.build_members_index(self.seed["sessions"], self.seed["bills"], self.seed["committeeReviews"], gq)
        self.assertEqual(idx["chair_general_questions"], 1)

if __name__ == "__main__":
    unittest.main()
