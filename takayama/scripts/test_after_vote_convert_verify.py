"""
採決のあとの協議（shinsa.after_vote。令和6年3月の予算決算 議第39号）の、変換（convert_sessions.py）と照合（verify_seed.py）の
テスト（高山市版、2026-12-17）。

  python -m unittest takayama/scripts/test_after_vote_convert_verify.py

標準ライブラリだけで動く。下書き（part00.json）と委員会の記録（sources/iinkai）を読む。
正しい形が通ること、採決の前の委員長の言葉（announced。3月21日 1552・1553行）があってもなくても通ること、
わざと崩したもので照合（と変換）が止まることを確かめる。
同じ日の記録の答弁（late_sources）と、late の答弁の前の「答弁のあとの委員長の言葉」の変換も見る。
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
PART00 = REPO / "takayama" / "committee" / "drafts" / "reiwa6-03-teireikai" / "yosan-kessan" / "議第39号" / "part00.json"
ANNOUNCED_LINES = (1552, 1553)


def load() -> tuple[dict, set[str]]:
    sh = json.loads(PART00.read_text(encoding="utf-8"))["shinsa"]
    split = json.loads((cs.SPLIT_IINKAI_DIR / sh["file"].replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))
    members = {x["name"].replace("　", "") for x in split["roster"] if x["group"] == "出席議員"}
    return sh, members


def with_announced(sh: dict) -> dict:
    sh = copy.deepcopy(sh)
    rows = vs.record_rows(sh["file"])
    sh["after_vote"]["announced"] = [{"line": ln, "text": rows[ln - 1]} for ln in ANNOUNCED_LINES]
    return sh


def verify(sh: dict, gav: dict, members: set[str]) -> list[str]:
    vs.errors.clear()
    vs.verify_after_vote("テスト", "議第39号", sh["after_vote"], gav, sh, members)
    out = list(vs.errors)
    vs.errors.clear()
    return out


class AfterVoteTest(unittest.TestCase):
    def setUp(self) -> None:
        self.sh, self.members = load()
        self.assertIn("after_vote", self.sh)

    def converted(self, sh: dict | None = None) -> dict:
        return cs.build_after_vote((sh or self.sh)["after_vote"], self.members, "テスト")

    def test_ok_without_announced(self) -> None:
        sh = copy.deepcopy(self.sh)
        sh["after_vote"].pop("announced", None)
        gav = self.converted(sh)
        self.assertEqual(gav["announced"], [])
        self.assertEqual(verify(sh, gav, self.members), [])

    def test_ok_with_announced(self) -> None:
        sh = with_announced(self.sh)
        gav = self.converted(sh)
        self.assertEqual(len(gav["announced"]), 2)
        self.assertTrue(gav["announced"][1].startswith("決議につきましては"))
        self.assertEqual(verify(sh, gav, self.members), [])

    def test_shape(self) -> None:
        gav = self.converted()
        # next_day は無くてよい項目（2026-12-18）。議第39号は持ち、並びは前のまま（生成物を変えない）
        self.assertEqual(list(gav), ["announced", "opening", "statements", "decided", "next_day"])
        self.assertEqual(set(gav), vs.CR_AFTER_VOTE_KEYS | {"next_day"})
        self.assertFalse(any("speaker_title" in x for x in gav["statements"]))
        members = [x for x in gav["statements"] if not x.get("chair")]
        self.assertEqual(len(members), 19)
        self.assertEqual(sum(1 for x in members if not x["speaker_is_member"]), 8)
        self.assertTrue(all(x["speaker"] == "議会事務局長" for x in members if not x["speaker_is_member"]))
        self.assertEqual(set(gav["next_day"]), {"date", "words"})
        # 行番号・ファイルの名前・_note は運ばない
        text = json.dumps(gav, ensure_ascii=False)
        for k in ('"line"', '"lines"', '"file"', '"_note"', '"range"'):
            self.assertNotIn(k, text)

    def broken(self, mutate_sh=None, mutate_gav=None, announced: bool = True) -> list[str]:
        sh = with_announced(self.sh) if announced else copy.deepcopy(self.sh)
        gav = self.converted(sh)
        if mutate_sh:
            mutate_sh(sh["after_vote"])
        if mutate_gav:
            mutate_gav(gav)
        return verify(sh, gav, self.members)

    def test_broken_stop(self) -> None:
        def first_chair(av):
            return next(x for x in av["statements"] if x.get("chair"))

        def first_staff(av):
            return next(x for x in av["statements"] if x.get("speaker") == "議会事務局長")

        cases = {
            "始めの言葉の字（生成物）": dict(mutate_gav=lambda g: g.update(opening=g["opening"] + "。")),
            "始めの言葉の字（まとめたファイルと生成物）": dict(
                mutate_sh=lambda a: a["opening"].update(text=a["opening"]["text"][1:]),
                mutate_gav=lambda g: g.update(opening=g["opening"][1:]),
            ),
            "採決の前の言葉の字": dict(mutate_gav=lambda g: g["announced"].__setitem__(0, g["announced"][0][:-1])),
            "採決の前の言葉の行を採決のあとに": dict(mutate_sh=lambda a: a["announced"][0].update(line=1572)),
            "採決の前の言葉を落とす": dict(mutate_gav=lambda g: g["announced"].pop()),
            "委員長の言葉の字": dict(
                mutate_sh=lambda a: first_chair(a).update(text="こちらで書いた言葉。"),
                mutate_gav=lambda g: first_chair(g).update(text="こちらで書いた言葉。"),
            ),
            "決まったことの字": dict(mutate_gav=lambda g: g["decided"].__setitem__(2, "〔異議なし〕")),
            "決まったことを1行落とす": dict(mutate_gav=lambda g: g["decided"].pop()),
            "翌日の言葉の字": dict(
                mutate_sh=lambda a: a["next_day"]["words"][2].update(text="おはようございます！"),
                mutate_gav=lambda g: g["next_day"]["words"][2].update(text="おはようございます！"),
            ),
            "翌日の言葉の役職": dict(
                mutate_sh=lambda a: a["next_day"]["words"][3].update(role="副市長"),
                mutate_gav=lambda g: g["next_day"]["words"][3].update(role="副市長"),
            ),
            "翌日の言葉を途中で切る（読点）": dict(
                mutate_sh=lambda a: a["next_day"]["words"][0].update(text=a["next_day"]["words"][0]["text"][:20]),
                mutate_gav=lambda g: g["next_day"]["words"][0].update(text=g["next_day"]["words"][0]["text"][:20]),
            ),
            "翌日の言葉の頭を除く（読点のあとから）": dict(
                mutate_sh=lambda a: a["next_day"]["words"][1].update(text=a["next_day"]["words"][1]["text"].split("、", 1)[1]),
                mutate_gav=lambda g: g["next_day"]["words"][1].update(text=g["next_day"]["words"][1]["text"].split("、", 1)[1]),
            ),
            "翌日の日": dict(mutate_gav=lambda g: g["next_day"].update(date="2024-03-21")),
            "発言の要約（生成物）": dict(mutate_gav=lambda g: g["statements"][0].update(summary="違う要約。")),
            "発言を落とす": dict(mutate_sh=lambda a: a["statements"].pop(0), mutate_gav=lambda g: g["statements"].pop(0)),
            "speaker_is_member": dict(mutate_gav=lambda g: first_staff(g).update(speaker_is_member=True)),
            "事務局の発言の役職": dict(
                mutate_sh=lambda a: first_staff(a).update(speaker="総務部長"),
                mutate_gav=lambda g: first_staff(g).update(speaker="総務部長"),
            ),
            "発言に行番号を残す": dict(mutate_gav=lambda g: g["statements"][0].update(lines=[1574])),
            "項目を足す": dict(mutate_gav=lambda g: g.update(range=[1571, 1645])),
        }
        for name, kw in cases.items():
            with self.subTest(name):
                self.assertNotEqual(self.broken(**kw), [], name)

    def test_convert_stops(self) -> None:
        for name, mutate in {
            "委員でも役職でもない話し手": lambda a: next(x for x in a["statements"] if x.get("speaker") == "議会事務局長").update(speaker="事務局"),
            "知らない項目": lambda a: a.update(extra=1),
            "委員長の言葉の項目": lambda a: next(x for x in a["statements"] if x.get("chair")).update(no=1),
            "next_day の項目": lambda a: a["next_day"].update(lines=[89]),
            "next_day の _note": lambda a: a["next_day"].update(_note="90行は行の字のまま。"),
        }.items():
            with self.subTest(name):
                sh = copy.deepcopy(self.sh)
                mutate(sh["after_vote"])
                with self.assertRaises(SystemExit):
                    self.converted(sh)


class VerbatimNamesTest(unittest.TestCase):
    """記録の字のままの欄（翌日の言葉 90行など）は、市長・副市長・教育長の氏が入っていても照合で止めない。
    こちらが書く文（要約）や、職員の氏名は止める（チャットの側の決定、2026-12-17）。テストの中に実在の氏名は書かない。"""

    def setUp(self) -> None:
        self.sh, self.members = load()
        self.gav = cs.build_after_vote(self.sh["after_vote"], self.members, "テスト")
        split = json.loads((cs.SPLIT_IINKAI_DIR / self.sh["after_vote"]["next_day"]["file"].replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))
        self.staff = [x for x in split["roster"] if x["group"] != "出席議員"]
        self.mayor = next(x for x in self.staff if x["role"] == "市長")
        self.form = self.mayor["name"].split("　")[0] + "市長"

    def test_part00_90_is_whole_line(self) -> None:
        w90 = next(x for x in self.sh["after_vote"]["next_day"]["words"] if x["line"] == 90)
        self.assertEqual(w90["text"], vs.record_rows(self.sh["after_vote"]["next_day"]["file"])[89])
        self.assertTrue(w90["text"].startswith(self.form))
        self.assertNotIn("_note", self.sh["after_vote"]["next_day"])

    def test_verbatim_passes(self) -> None:
        texts = vs.all_strings(self.gav)
        self.assertEqual(vs.staff_name_hits(texts, self.staff, vs.after_vote_verbatim(self.gav)), [])

    def test_without_exemption_stops(self) -> None:
        # 記録の字のままの欄として扱わなければ、90行の「（市長の氏）市長」で止まる（確かめが効いていること）
        texts = vs.all_strings(self.gav)
        self.assertIn("市長", vs.staff_name_hits(texts, self.staff, set()))

    def test_name_in_summary_stops(self) -> None:
        gav = copy.deepcopy(self.gav)
        st = next(x for x in gav["statements"] if not x.get("chair"))
        st["summary"] = self.form + "に意見を伝えることを述べた。"
        self.assertIn("市長", vs.staff_name_hits(vs.all_strings(gav), self.staff, vs.after_vote_verbatim(gav)))

    def test_staff_name_in_verbatim_stops(self) -> None:
        # 記録の字のままの欄でも、職員の氏名は止める
        gav = copy.deepcopy(self.gav)
        clerk = next(x for x in self.staff if x["role"].endswith("課長"))
        gav["next_day"]["words"][0]["text"] += clerk["name"].replace("　", "")
        self.assertIn(clerk["role"], vs.staff_name_hits(vs.all_strings(gav), self.staff, vs.after_vote_verbatim(gav)))


class ChairAfterBeforeLateTest(unittest.TestCase):
    """late の答弁の前の「答弁のあとの委員長の言葉」（令和6年3月の議第40号 やり取り10 の234・238行）は between になる"""

    def exchange(self) -> dict:
        return {
            "question_lines": [232],
            "chair": [{"line": 234, "text": "a", "position": "after"}, {"line": 238, "text": "b", "position": "after"}],
            "answers": [{"lines": [233]}, {"lines": [241], "late": True}],
        }

    def test_between(self) -> None:
        self.assertEqual(
            cs.chair_of(self.exchange(), "テスト"),
            [{"position": "between", "after_answer": 1, "text": "a"}, {"position": "between", "after_answer": 1, "text": "b"}],
        )

    def test_after_still_after(self) -> None:
        e = self.exchange()
        e["chair"] = [{"line": 245, "text": "c", "position": "after"}]
        self.assertEqual(cs.chair_of(e, "テスト"), [{"position": "after", "text": "c"}])

    def test_before_on_time_answer_stops(self) -> None:
        e = self.exchange()
        e["answers"] = [{"lines": [233, 236]}, {"lines": [241], "late": True}]
        with self.assertRaises(SystemExit):
            cs.chair_of(e, "テスト")


if __name__ == "__main__":
    unittest.main()
