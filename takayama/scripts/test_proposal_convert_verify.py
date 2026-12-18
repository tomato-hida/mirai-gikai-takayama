"""
討議をするかを起立で決めた所（shinsa.discussion.proposal。令和5年9月の議第83号・認第1号・認第5号）と、
採決のあとの協議を区切りでない議案に広げた形（令和5年9月の産業建設 議第103号：next_day 無し、conveyed、副委員長の ○）の、
変換（convert_sessions.py）と照合（verify_seed.py）のテスト（高山市版、2026-12-18、令和5年 第7段階 F）。

  python -m unittest takayama/scripts/test_proposal_convert_verify.py

標準ライブラリだけで動く。下書き（takayama/committee/drafts/reiwa5-09-teireikai）と委員会の記録（sources/iinkai）を読む（書かない）。
正しい形が通ること、わざと崩したもので照合（と変換）が止まること、前からの会期の形が変わらないことを確かめる。
"""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import convert_sessions as cs  # noqa: E402
import verify_seed as vs  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DRAFTS = REPO / "takayama" / "committee" / "drafts" / "reiwa5-09-teireikai"
D83 = DRAFTS / "fukushi-bunkyou" / "議第83号.json"
D_NIN5 = DRAFTS / "yosan-kessan" / "認第5号.json"
D_NIN1 = DRAFTS / "yosan-kessan" / "認第1号" / "part00.json"
D103 = DRAFTS / "sangyou-kensetsu" / "議第103号.json"


def load(path: Path) -> tuple[dict, set[str]]:
    d = json.loads(path.read_text(encoding="utf-8"))
    split = json.loads((cs.SPLIT_IINKAI_DIR / d["shinsa"]["file"].replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))
    members = {x["name"].replace("　", "") for x in split["roster"] if x["group"] == "出席議員"}
    return d, members


def verify_proposal(sdis: dict, gdis: dict, f: str, members: set[str]) -> list[str]:
    vs.errors.clear()
    vs.verify_proposal("テスト", "議第0号", sdis, gdis, f, members)
    out = list(vs.errors)
    vs.errors.clear()
    return out


def verify_after_vote(sh: dict, gav: dict, members: set[str]) -> list[str]:
    vs.errors.clear()
    vs.verify_after_vote("テスト", "議第103号", sh["after_vote"], gav, sh, members)
    out = list(vs.errors)
    vs.errors.clear()
    return out


class ProposalTest(unittest.TestCase):
    CASES = {"議第83号": (D83, "held"), "認第5号": (D_NIN5, "not_held"), "認第1号": (D_NIN1, "not_held")}

    def converted(self, d: dict, members: set[str]) -> dict:
        dis = d["shinsa"]["discussion"]
        return {
            "held": bool(dis["held"]),
            "proposal": cs.build_proposal(dis["proposal"], d["shinsa"]["file"], members, bool(dis["held"]), "テスト"),
        }

    def test_ok(self) -> None:
        for name, (path, result) in self.CASES.items():
            with self.subTest(name):
                d, members = load(path)
                gdis = self.converted(d, members)
                pr = gdis["proposal"]
                self.assertEqual(set(pr), vs.CR_PROPOSAL_KEYS)
                self.assertEqual(pr["result"], result)
                self.assertEqual(len(pr["standing"]), 3)
                self.assertIn("〔賛成者起立〕", pr["standing"])
                # 行番号は運ばない
                text = json.dumps(pr, ensure_ascii=False)
                for k in ('"line"', '"lines"', '"file"'):
                    self.assertNotIn(k, text)
                self.assertEqual(verify_proposal(d["shinsa"]["discussion"], gdis, d["shinsa"]["file"], members), [])

    def test_result_words(self) -> None:
        # 討議をしなかった議案の、画面の「委員間討議：」に出す結果の言葉（起立の行の終わり。記録の字のまま）
        d, members = load(D_NIN1)
        self.assertEqual(self.converted(d, members)["proposal"]["standing"][-1], "賛成が少数でありますので、この論点での委員間討議は却下をさせていただきますので、お願いいたします。")
        d, members = load(D_NIN5)
        self.assertEqual(self.converted(d, members)["proposal"]["standing"][-1], "少数ですので、委員間討議を省略させていただきます。")

    def broken(self, mutate_sdis=None, mutate_gdis=None, path: Path = D83) -> list[str]:
        d, members = load(path)
        gdis = self.converted(d, members)
        sdis = copy.deepcopy(d["shinsa"]["discussion"])
        if mutate_sdis:
            mutate_sdis(sdis)
        if mutate_gdis:
            mutate_gdis(gdis)
        return verify_proposal(sdis, gdis, d["shinsa"]["file"], members)

    def test_broken_stop(self) -> None:
        def first_chair(x):
            return next(y for y in x["proposal"]["statements"] if y.get("chair"))

        def first_member(x):
            return next(y for y in x["proposal"]["statements"] if not y.get("chair"))

        cases = {
            "委員長の言葉の字（両方）": dict(
                mutate_sdis=lambda s: first_chair(s).update(text="こちらで書いた言葉。"),
                mutate_gdis=lambda g: first_chair(g).update(text="こちらで書いた言葉。"),
            ),
            "委員長の言葉の字（生成物）": dict(mutate_gdis=lambda g: first_chair(g).update(text=first_chair(g)["text"][:-1])),
            "起立の行の字（生成物）": dict(mutate_gdis=lambda g: g["proposal"]["standing"].__setitem__(2, "起立多数です。")),
            "起立の行の字（両方）": dict(
                mutate_sdis=lambda s: s["proposal"]["standing"][0].update(text=s["proposal"]["standing"][0]["text"][1:]),
                mutate_gdis=lambda g: g["proposal"]["standing"].__setitem__(0, g["proposal"]["standing"][0][1:]),
            ),
            "起立の行を落とす": dict(mutate_gdis=lambda g: g["proposal"]["standing"].pop()),
            "起立の行の順": dict(mutate_sdis=lambda s: s["proposal"]["standing"].reverse(), mutate_gdis=lambda g: g["proposal"]["standing"].reverse()),
            "発言を落とす": dict(
                mutate_sdis=lambda s: s["proposal"]["statements"].remove(first_member(s)),
                mutate_gdis=lambda g: g["proposal"]["statements"].remove(first_member(g)),
            ),
            "発言の要約（生成物）": dict(mutate_gdis=lambda g: first_member(g).update(summary="違う要約。")),
            "発言の順": dict(mutate_sdis=lambda s: s["proposal"]["statements"].reverse(), mutate_gdis=lambda g: g["proposal"]["statements"].reverse()),
            "話し手の肩書を足す": dict(mutate_gdis=lambda g: first_member(g).update(speaker_title="副委員長")),
            "発言に行番号を残す": dict(mutate_gdis=lambda g: first_member(g).update(lines=[118])),
            "result（生成物）": dict(mutate_gdis=lambda g: g["proposal"].update(result="not_held")),
            "result と held の食い違い": dict(mutate_sdis=lambda s: s["proposal"].update(result="not_held"), mutate_gdis=lambda g: g["proposal"].update(result="not_held")),
            "項目を足す": dict(mutate_gdis=lambda g: g["proposal"].update(lines=[118, 148])),
        }
        for name, kw in cases.items():
            with self.subTest(name):
                self.assertNotEqual(self.broken(**kw), [], name)

    def test_convert_stops(self) -> None:
        for name, mutate in {
            "result と held の食い違い": lambda dis: dis["proposal"].update(result="not_held"),
            "result の字": lambda dis: dis["proposal"].update(result="yes"),
            "知らない項目": lambda dis: dis["proposal"].update(extra=1),
            "起立の行が無い": lambda dis: dis["proposal"].update(standing=[]),
            "委員でない話し手": lambda dis: next(x for x in dis["proposal"]["statements"] if not x.get("chair")).update(speaker="だれか"),
            "委員長の行を委員の発言に": lambda dis: next(x for x in dis["proposal"]["statements"] if not x.get("chair")).update(lines=[119]),
        }.items():
            with self.subTest(name):
                d, members = load(D83)
                dis = d["shinsa"]["discussion"]
                mutate(dis)
                with self.assertRaises(SystemExit):
                    cs.build_proposal(dis["proposal"], d["shinsa"]["file"], members, bool(dis["held"]), "テスト")

    def test_review_and_search_text(self) -> None:
        # 討議をした議案（議第83号）：discussion に proposal、search_text は起立の行のあとに委員間討議の発言
        d, _ = load(D83)
        review, search = cs.build_committee_review(d, "テスト")
        pr = review["discussion"]["proposal"]
        self.assertEqual(list(review["discussion"]), ["held", "quotes", "statements", "closing", "proposal"])
        self.assertTrue(review["discussion"]["held"])
        lines = search.split("\n")
        last_standing = lines.index(pr["standing"][-1])
        first_dis = next(x for x in review["discussion"]["statements"] if not x.get("chair"))
        self.assertLess(last_standing, lines.index(first_dis["summary"]))
        # 委員長のまとめの全文のすぐあとに、申出の発言（委員の氏名）
        self.assertEqual(lines.index(pr["statements"][0]["speaker"]), len(review["ronten_sources"]))
        # 委員間討議の発言の数には、申出の発言を数えない
        self.assertEqual(cs.committee_counts(review)["discussion_statement_count"], sum(1 for x in review["discussion"]["statements"] if not x.get("chair")))


class AfterVote103Test(unittest.TestCase):
    def setUp(self) -> None:
        d, self.members = load(D103)
        self.sh = d["shinsa"]
        self.d = d

    def converted(self, sh: dict | None = None) -> dict:
        return cs.build_after_vote((sh or self.sh)["after_vote"], self.members, "テスト")

    def test_shape(self) -> None:
        gav = self.converted()
        self.assertEqual(list(gav), ["announced", "opening", "statements", "decided", "conveyed"])
        self.assertEqual(gav["conveyed"]["date"], "2023-09-19")
        self.assertTrue(gav["conveyed"]["words"][0].startswith("理事者に申し上げます。"))
        titled = [x for x in gav["statements"] if x.get("speaker_title")]
        self.assertEqual([x["speaker_title"] for x in titled], ["副委員長"])
        self.assertTrue(all(x["speaker_is_member"] for x in gav["statements"] if not x.get("chair")))
        text = json.dumps(gav, ensure_ascii=False)
        for k in ('"line"', '"lines"', '"file"', '"range"', "附帯決議"):
            self.assertNotIn(k, text)
        self.assertEqual(verify_after_vote(self.sh, gav, self.members), [])

    def test_review_discussion_vice_chair_and_search(self) -> None:
        review, search = cs.build_committee_review(self.d, "テスト")
        titled = [x for x in review["discussion"]["statements"] if x.get("speaker_title")]
        self.assertEqual([x["speaker_title"] for x in titled], ["副委員長"])
        self.assertIn(review["after_vote"]["conveyed"]["words"][0], search.split("\n"))

    def test_legacy_session_has_no_title(self) -> None:
        # 前からの会期（令和6年3月の議第18号の委員間討議に副委員長の ○ がある）は、speaker_title を付けない（review を変えない）
        raw = json.loads((cs.COMMITTEE_DIR / "reiwa6-03-teireikai.committee.json").read_text(encoding="utf-8"))
        r = next(x for x in raw["reviews"] if x["bill_numbers"] == ["議第18号"])
        review, _ = cs.build_committee_review(r, "テスト")
        self.assertFalse(any("speaker_title" in x for x in review["discussion"]["statements"]))
        self.assertEqual(cs.DISCUSSION_TITLE_LEGACY_SESSIONS, vs.CR_DISCUSSION_TITLE_LEGACY_SESSIONS)

    def broken(self, mutate_sh=None, mutate_gav=None) -> list[str]:
        sh = copy.deepcopy(self.sh)
        gav = self.converted(sh)
        if mutate_sh:
            mutate_sh(sh["after_vote"])
        if mutate_gav:
            mutate_gav(gav)
        return verify_after_vote(sh, gav, self.members)

    def test_broken_stop(self) -> None:
        def vice(x):
            return next(y for y in x["statements"] if y.get("speaker") == "西本泰輝")

        cases = {
            "理事者への言葉の字（生成物）": dict(mutate_gav=lambda g: g["conveyed"]["words"].__setitem__(0, g["conveyed"]["words"][0][:-1])),
            "理事者への言葉の字（両方）": dict(
                mutate_sh=lambda a: a["conveyed"]["words"][0].update(text="理事者に申し上げます。"),
                mutate_gav=lambda g: g["conveyed"]["words"].__setitem__(0, "理事者に申し上げます。"),
            ),
            "理事者への言葉を落とす（生成物）": dict(mutate_gav=lambda g: g.pop("conveyed")),
            "理事者への言葉を決まったことの行に": dict(
                mutate_sh=lambda a: a["conveyed"]["words"].__setitem__(0, dict(a["decided"][-1])),
                mutate_gav=lambda g: g["conveyed"]["words"].__setitem__(0, g["decided"][-1]),
            ),
            "理事者への言葉の日": dict(mutate_gav=lambda g: g["conveyed"].update(date="2023-09-20")),
            "翌日の言葉を足す（生成物）": dict(mutate_gav=lambda g: g.update(next_day={"date": "2023-09-20", "words": []})),
            "副委員長の肩書を落とす": dict(mutate_gav=lambda g: vice(g).pop("speaker_title")),
            "委員に副委員長の肩書": dict(mutate_gav=lambda g: next(y for y in g["statements"] if y.get("speaker") == "中筬博之").update(speaker_title="副委員長")),
            "副委員長の発言を落とす": dict(mutate_sh=lambda a: a["statements"].remove(vice(a)), mutate_gav=lambda g: g["statements"].remove(vice(g))),
        }
        for name, kw in cases.items():
            with self.subTest(name):
                self.assertNotEqual(self.broken(**kw), [], name)

    def test_convert_stops(self) -> None:
        for name, mutate in {
            "conveyed の項目": lambda a: a["conveyed"].update(lines=[369]),
            "conveyed の日": lambda a: a["conveyed"].update(date="2023-09-20"),
            "conveyed の言葉が空": lambda a: a["conveyed"].update(words=[]),
            "副委員長の行を別の委員の名で": lambda a: next(y for y in a["statements"] if y.get("speaker") == "西本泰輝").update(speaker="中筬博之"),
        }.items():
            with self.subTest(name):
                sh = copy.deepcopy(self.sh)
                mutate(sh["after_vote"])
                with self.assertRaises(SystemExit):
                    self.converted(sh)


if __name__ == "__main__":
    unittest.main()
