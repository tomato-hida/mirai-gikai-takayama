"""
committee_tool.py のテスト（高山市版、2026-12-17）。

  python -m unittest takayama/scripts/test_committee_tool.py

標準ライブラリだけで動く。いまは、採決のあとの協議（shinsa.after_vote。令和6年3月の予算決算 議第39号）の確かめと、
令和6年3月定例会の表（reiwa6-03-teireikai）を見る。after_vote は、正しい形の下書き（記録から組み立てる）が通ることと、
わざと崩した下書きで止まること（否定のテスト）を確かめる。注記の欄（doubts など）の理事者・事務局の氏名の確かめも見る
（テストの中に実在の氏名は書かない。名簿から引くか、作った氏名を使う）。
"""

from __future__ import annotations

import copy
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import committee_tool as ct  # noqa: E402

SESSION = "reiwa6-03-teireikai"


def table_39() -> tuple[dict, dict]:
    c = ct.SESSIONS[SESSION]["yosan-kessan"]
    b = next(x for x in c["bills"] if x["bill_numbers"] == ["議第39号"])
    return c, b


def checkers(errs: list[str]):
    """check_draft の中の check_numbers・check_names と同じ確かめ（3月21日の記録の名簿と見出しから）。"""
    names, surnames, roles = ct.name_patterns(ct.load_split(ct.YK6_0321["file"]))
    role_alt = "|".join(sorted((re.escape(r) for r in roles), key=len, reverse=True))

    def check_numbers(where: str, text: str, src: str) -> None:
        for tok in ct.NUM_TOKEN.findall(text):
            if tok not in src and not ct.polite_aru_ok(tok, src):
                errs.append(f"{where}: 数字「{tok}」が原文にありません")
        for q in ct.QUOTE_ANY.findall(text):
            if q not in src:
                errs.append(f"{where}: 「{q}」が原文にありません")

    def check_names(where: str, text: str) -> None:
        for nm in names:
            if nm in text:
                errs.append(f"{where}: 氏名「{nm}」が入っています")
        for sur in surnames:
            if re.search(re.escape(sur) + ct.OFFICE_PREFIX + "(" + role_alt + "|" + ct.HONORIFIC + ")", text):
                errs.append(f"{where}: 「{sur}＋役職」の形の名前が入っている可能性")

    return check_numbers, check_names


def good_after_vote() -> tuple[dict, list]:
    """記録から組み立てた、決まりどおりの after_vote と irregular。要約は数字も名前も無い短い文。"""
    _, b = table_39()
    tav = b["after_vote"]
    lines = ct.load_lines(tav["shinsa"]["file"])
    split = ct.load_split(tav["shinsa"]["file"])
    a, z = tav["range"]
    sts: list[dict] = []
    no = 0
    for s in ct.speeches(split):
        if not (a <= s["start_line"] <= z):
            continue
        if s["start_line"] == 1575:
            # 委員長の言葉（協議の決め方。1576行の中の文）
            sts.append({"chair": True, "line": 1576, "text": "最終的には、全会一致でないと決議も出せませんので、皆様方の採決を後で取りたいと思っております。"})
        if s["marker"] in ("◆", "◎"):
            no += 1
            sts.append({
                "no": no,
                "lines": [s["start_line"]],
                "speaker": s["speaker"] if s["marker"] == "◆" else s["role"],
                "summary": "協議の進め方について述べた。",
            })
    n_lines = ct.load_lines(tav["next_day"]["shinsa"]["file"])
    words = []
    for ln, role in ((89, "委員長"), (90, "委員長"), (91, "市長"), (92, "市長")):
        body = ct.line_body(n_lines[ln - 1])
        if ln == 92:
            body = body[: body.index("。") + 1]  # 文の切れ目で止めて引く
        words.append({"line": ln, "role": role, "text": body})
    av = {
        "announced": [{"line": ln, "text": ct.line_body(lines[ln - 1])} for ln in tav["announced_lines"]],
        "date": tav["shinsa"]["date"],
        "file": tav["shinsa"]["file"],
        "range": tav["range"],
        "opening": {"line": 1572, "text": ct.line_body(lines[1571])},
        "statements": sts,
        "decided": [{"line": ln, "text": ct.line_body(lines[ln - 1])} for ln in tav["decided_lines"]],
        "next_day": {"date": tav["next_day"]["shinsa"]["date"], "file": tav["next_day"]["shinsa"]["file"], "words": words},
    }
    irregular = [{"lines": [1602, 1623, 1628], "what": "〔発言する者あり〕〔「何を言っているのや」と呼ぶ者あり〕（だれの声か分からない）"}]
    return av, irregular


def good_shinsa() -> dict:
    """下書きの shinsa のうち、announced の二重を見るのに使う所（委員間討議の quotes・closing と、採決の結果）。記録から組み立てる。"""
    lines = ct.load_lines(ct.YK6_0321["file"])
    lb = lambda ln: {"line": ln, "text": ct.line_body(lines[ln - 1])}  # noqa: E731
    return {
        "discussion": {"held": True, "quotes": [lb(1449)], "statements": [], "closing": lb(1546)},
        "results": [lb(1561), lb(1564)],
    }


def run(av, irregular, tav: dict | None = None, disc: dict | None = None, sh: dict | None = None) -> list[str]:
    c, b = table_39()
    errs: list[str] = []
    cn, cm = checkers(errs)
    ct.check_after_vote(tav or b["after_vote"], av, c, b["result_shinsa"], b["result_lines"], irregular, errs, cn, cm,
                        disc=disc or b["discussion"], sh=sh or good_shinsa())
    return errs


class AfterVoteTableTest(unittest.TestCase):
    def test_table_shape(self) -> None:
        _, b = table_39()
        tav = b["after_vote"]
        self.assertEqual(tav["range"], [1571, 1645])
        self.assertEqual(tav["opening_line"], 1572)
        lines = ct.load_lines(tav["shinsa"]["file"])
        self.assertIn("決議についてを議題とします", lines[1571])
        # ◆11（倉田8・車戸2・益田1）、◎8（議会事務局長）
        split = ct.load_split(tav["shinsa"]["file"])
        sp = [s for s in ct.speeches(split) if 1571 <= s["start_line"] <= 1645]
        q = [s["speaker"] for s in sp if s["marker"] == "◆"]
        self.assertEqual((len(q), q.count("倉田博之"), q.count("車戸明良"), q.count("益田大輔")), (11, 8, 2, 1))
        self.assertEqual([s["role"] for s in sp if s["marker"] == "◎"], ["議会事務局長"] * 8)


class AfterVoteGoodTest(unittest.TestCase):
    def test_good_passes(self) -> None:
        av, irr = good_after_vote()
        self.assertEqual(run(av, irr), [])

    def test_verbatim_with_mayor_name_passes(self) -> None:
        # 90行は頭の市長への呼びかけ（市長の氏＋市長）も含めて記録の字のまま。この字には氏名の確かめをかけない
        # （同じ字を要約に書けば止まる：test_mayor_name_in_summary）
        av, irr = good_after_vote()
        n_lines = ct.load_lines(ct.YK6_0322["file"])
        self.assertEqual(av["next_day"]["words"][1]["text"], ct.line_body(n_lines[89]))
        errs: list[str] = []
        _, cn = checkers(errs)
        cn("x", av["next_day"]["words"][1]["text"])
        self.assertTrue(errs, "90行の字に、市長の氏＋役職が当たらない（名簿を確かめる）")
        self.assertEqual(run(av, irr), [])

    def test_full_mayor_line_passes(self) -> None:
        av, irr = good_after_vote()
        n_lines = ct.load_lines(ct.YK6_0322["file"])
        av["next_day"]["words"][3]["text"] = ct.line_body(n_lines[91])
        self.assertEqual(run(av, irr), [])


class AfterVoteNegativeTest(unittest.TestCase):
    """わざと崩した下書きで止まる。"""

    def assertStops(self, av, irr, needle: str, tav: dict | None = None, disc: dict | None = None, sh: dict | None = None) -> None:
        errs = run(av, irr, tav, disc, sh)
        self.assertTrue(errs, "止まらなかった")
        self.assertTrue(any(needle in e for e in errs), f"「{needle}」の誤りが無い: {errs}")

    def test_missing(self) -> None:
        _, irr = good_after_vote()
        self.assertStops(None, irr, "after_vote（date・file")

    def test_extra_key(self) -> None:
        av, irr = good_after_vote()
        av["title"] = "附帯決議の協議"
        self.assertStops(av, irr, "が持つのは")

    def test_wrong_range(self) -> None:
        av, irr = good_after_vote()
        av["range"] = [1565, 1645]
        self.assertStops(av, irr, "after_vote.range")

    def test_opening_changed(self) -> None:
        av, irr = good_after_vote()
        av["opening"]["text"] = "附帯決議について協議します。"
        self.assertStops(av, irr, "after_vote.opening: text が 1572 行")

    def test_opening_wrong_line(self) -> None:
        av, irr = good_after_vote()
        av["opening"] = {"line": 1573, "text": ct.line_body(ct.load_lines(ct.YK6_0321["file"])[1572])}
        self.assertStops(av, irr, "after_vote.opening の行は [1572]")

    def test_member_dropped(self) -> None:
        av, irr = good_after_vote()
        av["statements"] = [x for x in av["statements"] if x.get("lines") != [1604]]
        for i, x in enumerate([x for x in av["statements"] if not x.get("chair")], 1):
            x["no"] = i
        self.assertStops(av, irr, "statements に入っていない ◆・◎: [1604]")

    def test_member_twice(self) -> None:
        av, irr = good_after_vote()
        st = next(x for x in av["statements"] if x.get("lines") == [1586])
        st["lines"] = [1586, 1604]
        av["statements"] = [x for x in av["statements"] if x.get("lines") != [1604]]
        for i, x in enumerate([x for x in av["statements"] if not x.get("chair")], 1):
            x["no"] = i
        st2 = next(x for x in av["statements"] if x.get("lines") == [1574])
        st2["lines"] = [1574, 1577]
        self.assertStops(av, irr, "同じ ◆・◎ が2回")

    def test_secretary_with_name(self) -> None:
        av, irr = good_after_vote()
        st = next(x for x in av["statements"] if x.get("lines") == [1587])
        st["speaker"] = "川田秀文"
        self.assertStops(av, irr, "speaker「川田秀文」")

    def test_name_in_summary(self) -> None:
        av, irr = good_after_vote()
        st = next(x for x in av["statements"] if x.get("lines") == [1587])
        st["summary"] = "川田議会事務局長が、附帯決議と附帯意見と決議の違いを説明した。"
        self.assertStops(av, irr, "氏「川田」")

    def test_mayor_name_in_summary(self) -> None:
        # 記録の字のままの欄（90行）にある市長の氏＋役職も、こちらが書く要約に写せば止まる
        av, irr = good_after_vote()
        head = av["next_day"]["words"][1]["text"]
        head = head[: head.index("市長") + 2]
        st = next(x for x in av["statements"] if x.get("lines") == [1587])
        st["summary"] = head + "に伝える意見の形を説明した。"
        self.assertStops(av, irr, "＋役職」の形の名前")

    def test_number_not_in_source(self) -> None:
        av, irr = good_after_vote()
        st = next(x for x in av["statements"] if x.get("lines") == [1618])
        st["summary"] = "述べる場は３パターンではなく４パターンあると述べた。"
        self.assertStops(av, irr, "数字「４パタ")

    def test_too_many_sentences(self) -> None:
        av, irr = good_after_vote()
        st = next(x for x in av["statements"] if x.get("lines") == [1574])
        st["summary"] = "一。二。三。四。"
        self.assertStops(av, irr, "要約は1〜3文")

    def test_irregular_as_statement(self) -> None:
        av, irr = good_after_vote()
        av["statements"].append({"no": 20, "lines": [1628], "speaker": "不明", "summary": "何を言っているのかと言った。"})
        self.assertStops(av, irr, "lines 1628 は協議の範囲の中の ◆・◎ の開始行ではありません")

    def test_irregular_missing(self) -> None:
        av, _ = good_after_vote()
        self.assertStops(av, [{"lines": [1602, 1623], "what": "発言する者あり"}], "1628 行（不規則発言）が irregular にありません")

    def test_chair_paraphrased(self) -> None:
        av, irr = good_after_vote()
        ch = next(x for x in av["statements"] if x.get("chair"))
        ch["text"] = "全会一致でないと決議は出せないと述べた。"
        self.assertStops(av, irr, "text がその行にそのままありません")

    def test_chair_not_chair_line(self) -> None:
        av, irr = good_after_vote()
        ch = next(x for x in av["statements"] if x.get("chair"))
        ch["line"] = 1574
        ch["text"] = "皆さんとの議論"
        self.assertStops(av, irr, "委員長の発言の中の行ではありません")

    def test_chair_same_as_decided(self) -> None:
        av, irr = good_after_vote()
        lines = ct.load_lines(ct.YK6_0321["file"])
        av["statements"].append({"chair": True, "line": 1640, "text": ct.line_body(lines[1639])})
        self.assertStops(av, irr, "opening・decided の行と同じ行")

    def test_out_of_order(self) -> None:
        av, irr = good_after_vote()
        av["statements"][0], av["statements"][1] = av["statements"][1], av["statements"][0]
        self.assertStops(av, irr, "記録の順")

    def test_decided_summarized(self) -> None:
        av, irr = good_after_vote()
        av["decided"][6]["text"] = "全員一致で、委員長が意見を述べることに決めた。"
        self.assertStops(av, irr, "after_vote.decided: text が 1640 行")

    def test_decided_line_dropped(self) -> None:
        av, irr = good_after_vote()
        av["decided"] = av["decided"][:-1]
        self.assertStops(av, irr, "after_vote.decided の行は")

    def test_next_day_chair_cut(self) -> None:
        av, irr = good_after_vote()
        av["next_day"]["words"][1]["text"] = "ふるさと納税には相当な覚悟を持って取り組んでいただきたいと存じます。"
        self.assertStops(av, irr, "next_day 90行: text")

    def test_next_day_chair_head_cut(self) -> None:
        # 90行を、頭の市長への呼びかけ（読点まで）を除いて書いたもの（記録の字と違う。head_cut はやめた）
        av, irr = good_after_vote()
        n_lines = ct.load_lines(ct.YK6_0322["file"])
        body = ct.line_body(n_lines[89])
        av["next_day"]["words"][1]["text"] = body[body.index("、") + 1:]
        self.assertStops(av, irr, "next_day 90行: text がその行と一字も同じではありません")

    def test_next_day_chair_name_only_cut(self) -> None:
        # 90行の頭の氏名と役職だけを除いたもの
        av, irr = good_after_vote()
        n_lines = ct.load_lines(ct.YK6_0322["file"])
        body = ct.line_body(n_lines[89])
        av["next_day"]["words"][1]["text"] = body[body.index("市長") + 2:]
        self.assertStops(av, irr, "next_day 90行: text")

    def test_next_day_chair_cut_middle(self) -> None:
        # 途中の字を削ったもの
        av, irr = good_after_vote()
        av["next_day"]["words"][1]["text"] = av["next_day"]["words"][1]["text"].replace("相当な", "")
        self.assertStops(av, irr, "next_day 90行: text")

    def test_next_day_chair_stop_at_period(self) -> None:
        # 90行は cut_ok_lines ではないので、行の頭から「。」までで止めたものも止まる
        av, irr = good_after_vote()
        t = av["next_day"]["words"][1]["text"]
        av["next_day"]["words"][1]["text"] = t[: t.index("。") + 1]
        self.assertStops(av, irr, "next_day 90行: text")

    def test_next_day_note(self) -> None:
        # next_day は _note を持たない
        av, irr = good_after_vote()
        av["next_day"]["_note"] = "90行は、行の字のまま引いた。"
        self.assertStops(av, irr, "next_day は {date, file, words}")

    def test_next_day_mayor_cut_mid_sentence(self) -> None:
        av, irr = good_after_vote()
        av["next_day"]["words"][3]["text"] = "今回のふるさと納税の件につきましては"
        self.assertStops(av, irr, "next_day 92行: text")

    def test_next_day_role(self) -> None:
        av, irr = good_after_vote()
        av["next_day"]["words"][2]["role"] = "委員長"
        self.assertStops(av, irr, "next_day 91行: role")

    def test_next_day_missing_line(self) -> None:
        av, irr = good_after_vote()
        av["next_day"]["words"] = av["next_day"]["words"][:3]
        self.assertStops(av, irr, "next_day.words の行は [89, 90, 91, 92]")

    def test_next_day_wrong_date(self) -> None:
        av, irr = good_after_vote()
        av["next_day"]["date"] = "2024-03-21"
        self.assertStops(av, irr, "next_day の date・file")

    def test_table_range_before_vote(self) -> None:
        av, irr = good_after_vote()
        _, b = table_39()
        tav = copy.deepcopy(b["after_vote"])
        tav["range"] = [1560, 1645]
        self.assertStops(av, irr, "採決の結果", tav)

    def test_table_next_day_inside_bill(self) -> None:
        av, irr = good_after_vote()
        _, b = table_39()
        tav = copy.deepcopy(b["after_vote"])
        tav["next_day"]["lines"] = [89, 90, 91, 92, 93]
        self.assertStops(av, irr, "その日の最初の議案の範囲", tav)


class AnnouncedTest(unittest.TestCase):
    """採決の前の委員長の言葉（after_vote.announced。表の announced_lines。3月21日 1552〜1553行）。"""

    def assertStops(self, av, irr, needle: str, tav: dict | None = None, disc: dict | None = None, sh: dict | None = None) -> None:
        errs = run(av, irr, tav, disc, sh)
        self.assertTrue(errs, "止まらなかった")
        self.assertTrue(any(needle in e for e in errs), f"「{needle}」の誤りが無い: {errs}")

    def tav(self, **kw) -> dict:
        _, b = table_39()
        t = copy.deepcopy(b["after_vote"])
        t.update(kw)
        return t

    def test_table_lines(self) -> None:
        _, b = table_39()
        self.assertEqual(b["after_vote"]["announced_lines"], [1552, 1553])
        lines = ct.load_lines(ct.YK6_0321["file"])
        self.assertIn("決議を行うべきとの意見がありました", lines[1551])
        self.assertIn("議案の採決の後、改めて協議を行います", lines[1552])
        # 委員間討議の終わり（1546）より後、採決の結果（1561・1564）より前
        self.assertTrue(b["discussion"]["closing_line"] < 1552 < 1553 < min(b["result_lines"]))

    def test_good_has_announced(self) -> None:
        av, irr = good_after_vote()
        self.assertEqual([x["line"] for x in av["announced"]], [1552, 1553])
        self.assertEqual(run(av, irr), [])

    def test_missing(self) -> None:
        av, irr = good_after_vote()
        del av["announced"]
        self.assertStops(av, irr, "が持つのは announced・")

    def test_text_changed(self) -> None:
        av, irr = good_after_vote()
        av["announced"][0]["text"] = "委員間討議で、決議を行うべきとの意見があった。"
        self.assertStops(av, irr, "after_vote.announced: text が 1552 行と一字も同じではありません")

    def test_text_with_head_space(self) -> None:
        av, irr = good_after_vote()
        lines = ct.load_lines(ct.YK6_0321["file"])
        av["announced"][1]["text"] = lines[1552]  # 行の頭の全角の空白を残したまま
        self.assertStops(av, irr, "text が 1553 行と一字も同じではありません")

    def test_line_dropped(self) -> None:
        av, irr = good_after_vote()
        av["announced"].pop()
        self.assertStops(av, irr, "after_vote.announced の行は [1552, 1553]")

    def test_progress_line_added(self) -> None:
        av, irr = good_after_vote()
        lines = ct.load_lines(ct.YK6_0321["file"])
        av["announced"].append({"line": 1554, "text": ct.line_body(lines[1553])})  # 「休憩します。」は入れない
        self.assertStops(av, irr, "after_vote.announced の行は [1552, 1553]")

    def test_wrong_line(self) -> None:
        av, irr = good_after_vote()
        av["announced"][0]["line"] = 1551
        self.assertStops(av, irr, "after_vote.announced の行は [1552, 1553]")

    def test_not_array(self) -> None:
        av, irr = good_after_vote()
        av["announced"] = "ただいまの委員間討議におきまして、決議を行うべきとの意見がありました。"
        self.assertStops(av, irr, "after_vote.announced は配列")

    def test_extra_item_key(self) -> None:
        av, irr = good_after_vote()
        av["announced"][0]["role"] = "委員長"
        self.assertStops(av, irr, "after_vote.announced 1552行: 持つのは line・text だけ")

    def test_table_before_discussion_end(self) -> None:
        av, irr = good_after_vote()
        lines = ct.load_lines(ct.YK6_0321["file"])
        av["announced"] = [{"line": 1544, "text": ct.line_body(lines[1543])}]
        self.assertStops(av, irr, "委員間討議の終わり（1546 行）より後、採決の結果の行", self.tav(announced_lines=[1544]))

    def test_table_at_closing(self) -> None:
        av, irr = good_after_vote()
        lines = ct.load_lines(ct.YK6_0321["file"])
        av["announced"] = [{"line": 1546, "text": ct.line_body(lines[1545])}]
        self.assertStops(av, irr, "委員間討議の終わり（1546 行）より後", self.tav(announced_lines=[1546]))

    def test_table_after_result(self) -> None:
        av, irr = good_after_vote()
        lines = ct.load_lines(ct.YK6_0321["file"])
        av["announced"] = [{"line": 1566, "text": ct.line_body(lines[1565])}]
        self.assertStops(av, irr, "採決の結果の行（[1561, 1564]）より前ではありません", self.tav(announced_lines=[1566]))

    def test_table_not_chair(self) -> None:
        av, irr = good_after_vote()
        lines = ct.load_lines(ct.YK6_0321["file"])
        sp = ct.load_split(ct.YK6_0321["file"])
        # 1547〜1560行のうち、委員長の発言の中ではない行（〔「異議あり」と呼ぶ者あり〕など）があれば、それで止まる
        ln = next((x for x in range(1547, 1561)
                   if not any(s["start_line"] <= x <= s["end_line"] and s["marker"] == "○" and s["role"] == "委員長" for s in ct.speeches(sp))), None)
        if ln is None:
            self.skipTest("1547〜1560行はどれも委員長の発言の中")
        av["announced"] = [{"line": ln, "text": ct.line_body(lines[ln - 1])}]
        self.assertStops(av, irr, "委員長の発言の中の行ではありません", self.tav(announced_lines=[ln]))

    def test_table_unsorted(self) -> None:
        av, irr = good_after_vote()
        av["announced"].reverse()
        self.assertStops(av, irr, "記録の順の行の配列", self.tav(announced_lines=[1553, 1552]))

    def test_table_without_discussion(self) -> None:
        av, irr = good_after_vote()
        _, b = table_39()
        disc = {k: v for k, v in b["discussion"].items() if k != "closing_line"}
        self.assertStops(av, irr, "委員間討議（closing_line）がある議案", disc=disc)

    def test_not_in_table(self) -> None:
        av, irr = good_after_vote()
        t = self.tav()
        del t["announced_lines"]
        self.assertStops(av, irr, "announced は、表に採決の前の委員長の言葉", t)

    def test_twice_with_closing(self) -> None:
        av, irr = good_after_vote()
        sh = good_shinsa()
        sh["discussion"]["closing"] = dict(av["announced"][0])
        self.assertStops(av, irr, "after_vote.announced 1552行: discussion.closing と同じ行です（二重に入れない）", sh=sh)

    def test_twice_with_discussion_chair(self) -> None:
        av, irr = good_after_vote()
        sh = good_shinsa()
        sh["discussion"]["statements"].append({"chair": True, **av["announced"][1]})
        self.assertStops(av, irr, "after_vote.announced 1553行: discussion.statements と同じ行です", sh=sh)

    def test_twice_with_results(self) -> None:
        av, irr = good_after_vote()
        sh = good_shinsa()
        sh["results"].insert(0, dict(av["announced"][0]))
        self.assertStops(av, irr, "after_vote.announced 1552行: results と同じ行です", sh=sh)

    def test_twice_with_chair_after(self) -> None:
        av, irr = good_after_vote()
        sh = good_shinsa()
        sh["chair_after"] = [dict(av["announced"][1])]
        self.assertStops(av, irr, "after_vote.announced 1553行: chair_after と同じ行です", sh=sh)

    def test_twice_with_after_vote_chair(self) -> None:
        av, irr = good_after_vote()
        av["statements"].insert(0, {"chair": True, **av["announced"][0]})
        self.assertStops(av, irr, "after_vote.announced 1552行: after_vote.statements と同じ行です")


class AfterVoteOnlyWhereTableSaysTest(unittest.TestCase):
    """表に after_vote が無い議案の下書きに after_vote を足すと止まる（前の会期の下書きを写して確かめる）。"""

    def test_other_draft_with_after_vote(self) -> None:
        src = ct.DRAFTS_ROOT / "reiwa6-06-teireikai" / "yosan-kessan" / "議第78号.json"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dst = root / "reiwa6-06-teireikai" / "yosan-kessan" / "議第78号.json"
            dst.parent.mkdir(parents=True)
            shutil.copy(src, dst)
            saved = ct.DRAFTS_ROOT
            ct.DRAFTS_ROOT = root
            try:
                self.assertEqual(ct.check_draft(dst, quiet=True), [])
                d = json.loads(dst.read_text(encoding="utf-8"))
                d["shinsa"]["after_vote"], _ = good_after_vote()
                dst.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
                errs = ct.check_draft(dst, quiet=True)
            finally:
                ct.DRAFTS_ROOT = saved
        self.assertTrue(any("after_vote は、表で採決のあとの協議" in e for e in errs), errs)


def fake_split() -> dict:
    """作った氏名の名簿（理事者・事務局・議員）。"""
    return {
        "roster": [
            {"group": "出席議員", "role": "委員", "name": "乙山花子", "line": 1},
            {"group": "出席議員", "role": "委員", "name": "丙川　一", "line": 2},
            {"group": "理事者", "role": "市長", "name": "甲野　太郎", "line": 3},
            {"group": "理事者", "role": "教育委員会事務局長", "name": "丁田次郎", "line": 4},
            {"group": "理事者", "role": "総務課職員", "name": "川　三郎", "line": 5},
            {"group": "事務局", "role": "局長", "name": "戊井四郎", "line": 6},
        ],
        "segments": [],
    }


class NoteNamesUnitTest(unittest.TestCase):
    """official_name_hits（作った名簿で）：理事者・事務局の氏名は止まり、議員の氏名や人でない言い方は止まらない。"""

    def hits(self, text: str) -> list[str]:
        return ct.official_name_hits(text, fake_split())

    def test_full_name(self) -> None:
        self.assertEqual(self.hits("答弁した甲野太郎は"), ["理事者・事務局の氏名（市長）が入っています"])

    def test_surname_role(self) -> None:
        self.assertTrue(self.hits("「甲野市長が述べた」"))
        self.assertTrue(self.hits("甲野さんが"))

    def test_kyokucho_hole(self) -> None:
        # 名簿の役職は「局長」：「（氏）議会事務局長」「（氏）事務局長」にも当てる
        self.assertTrue(self.hits("戊井議会事務局長の説明"))
        self.assertTrue(self.hits("戊井事務局長の説明"))
        self.assertTrue(self.hits("丁田教育委員会事務局長が"))
        self.assertTrue(self.hits("丁田事務局長が"))

    def test_heading(self) -> None:
        self.assertTrue(self.hits("見出しは「◎川総務課職員」"))

    def test_members_ok(self) -> None:
        self.assertEqual(self.hits("乙山花子委員と丙川委員、乙山さん"), [])

    def test_not_person(self) -> None:
        self.assertEqual(self.hits("高山市長と金森氏の講演"), [])

    def test_inside_longer_surname(self) -> None:
        # 1字の氏「川」は、議員の氏「丙川」の終わりの字なら当てない
        self.assertEqual(self.hits("丙川さんが言われた"), [])
        self.assertTrue(self.hits("川さんが言われた"))

    def test_note_fields(self) -> None:
        d = {"_note": "a", "doubts": ["b"], "irregular": [{"lines": [1], "what": "c"}],
             "shinsa": {"exchanges": [{"point_clue": "d"}, {"point_clue": None}], "unmatched": [{"lines": [2], "reason": "e"}],
                        "after_vote": {"next_day": {"_note": "f"}}}}
        # next_day._note は使わなくなった（3月22日 90行も記録の字のまま。2026-12-17）ので、注記の欄に数えない
        self.assertEqual([t for _, t in ct.note_fields(d)], ["a", "b", "c", "d", "e"])


class NoteNamesInCheckTest(unittest.TestCase):
    """check_draft：前の会期の下書きを写し、注記の欄に、記録の名簿の理事者・事務局の氏名を入れると止まる（否定のテスト）。"""

    SRC = ("reiwa8-06-teireikai", "yosan-kessan", "議第49号.json")

    def run_with(self, edit) -> list[str]:
        src = ct.DRAFTS_ROOT.joinpath(*self.SRC)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dst = root.joinpath(*self.SRC)
            dst.parent.mkdir(parents=True)
            shutil.copy(src, dst)
            saved = ct.DRAFTS_ROOT
            ct.DRAFTS_ROOT = root
            try:
                d = json.loads(dst.read_text(encoding="utf-8"))
                edit(d)
                dst.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
                return ct.check_draft(dst, quiet=True)
            finally:
                ct.DRAFTS_ROOT = saved

    def roster(self) -> list[dict]:
        d = json.loads(ct.DRAFTS_ROOT.joinpath(*self.SRC).read_text(encoding="utf-8"))
        return ct.load_split(d["shinsa"]["file"])["roster"]

    def person(self, group: str, role: str | None = None) -> dict:
        return next(p for p in self.roster() if p["group"] == group and (role is None or p["role"] == role))

    def test_as_is(self) -> None:
        self.assertEqual(self.run_with(lambda d: None), [])

    def test_doubts_full_name(self) -> None:
        p = self.person("理事者", "市長")
        errs = self.run_with(lambda d: d.setdefault("doubts", []).append(f"{p['name'].replace('　', '')}が答えた"))
        self.assertTrue(any("doubts[" in e and "理事者・事務局の氏名（市長）" in e for e in errs), errs)

    def test_doubts_quote_surname(self) -> None:
        # 記録の引用（「」の中）でも、注記の欄では止まる
        p = self.person("理事者", "市長")
        sur = p["name"].split("　")[0]
        errs = self.run_with(lambda d: d.setdefault("doubts", []).append(f"1行の「{sur}市長が」は「市長が」と書いた"))
        self.assertTrue(any("doubts[" in e and "「氏＋役職」" in e for e in errs), errs)

    def test_irregular_and_unmatched(self) -> None:
        p = self.person("事務局", "局長")
        sur = p["name"].split("　")[0]

        def edit(d: dict) -> None:
            d.setdefault("irregular", []).append({"lines": [1], "what": f"{sur}議会事務局長の説明"})
            d["shinsa"].setdefault("unmatched", [])
            for u in d["shinsa"]["unmatched"]:
                u["reason"] += f"（{sur}事務局長）"
        errs = self.run_with(edit)
        self.assertTrue(any(e.startswith("irregular[") and "「氏＋役職」" in e for e in errs), errs)

    def test_summary_kyokucho_hole(self) -> None:
        # 要約の確かめ（check_names）も「（氏）議会事務局長」に当たる
        p = self.person("事務局", "局長")
        sur = p["name"].split("　")[0]

        def edit(d: dict) -> None:
            a = d["shinsa"]["exchanges"][0]["answers"][0]
            a["summary"] = a["summary"][:-1] + f"と{sur}議会事務局長が述べた。"
        errs = self.run_with(edit)
        self.assertTrue(any(f"「{sur}＋役職」" in e for e in errs), errs)

    def test_member_ok(self) -> None:
        p = self.person("出席議員")
        errs = self.run_with(lambda d: d.setdefault("doubts", []).append(f"{p['name'].replace('　', '')}委員の問い"))
        self.assertEqual(errs, [])


class SessionTableTest(unittest.TestCase):
    """令和6年3月定例会の表：46件、論点が委員長のまとめの行にそのままある。"""

    def test_count(self) -> None:
        cs = ct.SESSIONS[SESSION]
        got = {k: sum(len(b["bill_numbers"]) for b in c["bills"]) for k, c in cs.items()}
        self.assertEqual(got, {"soumu-kankyou": 7, "fukushi-bunkyou": 13, "sangyou-kensetsu": 12, "yosan-kessan": 14})

    def test_points_in_sources(self) -> None:
        for c in ct.SESSIONS[SESSION].values():
            if c["ronten"] is None:
                continue
            r = ct.load_lines(c["ronten"]["file"])
            for b in c["bills"]:
                srcs = [ct.line_body(r[ln - 1]) for ln in b["source_lines"]]
                for p in b["points"]:
                    self.assertTrue(any(p in s for s in srcs), (b["bill_numbers"], p))

    def test_parts_labels(self) -> None:
        _, b = table_39()
        for pt in b["parts"]:
            ls = ct.load_lines(pt["shinsa"]["file"])
            self.assertIn(pt["label"], ls[pt["open_line"] - 1])
        self.assertEqual([p["no"] for p in b["parts"]], list(range(1, 10)))


R5 = "reiwa5-12-teireikai"


def r5_group(cdir: str, first: str) -> dict:
    return next(b for b in ct.SESSIONS[R5][cdir]["bills"] if b["bill_numbers"][0] == first)


class FileNameRuleTest(unittest.TestCase):
    """下書きのファイル名（2026-12-18）：前からの会期は「・」でつなぐまま、令和5年12月からは続き番号の3件以上を「〜」で。"""

    def test_old_sessions_joined(self) -> None:
        # 前からの会期の表のどのまとまりも、ファイル名は「・」でつないだもの（名前を変えない）
        for s in ct.JOINED_NAME_SESSIONS:
            for c in ct.SESSIONS[s].values():
                for b in c["bills"]:
                    self.assertEqual(ct.file_key(b["bill_numbers"], s), "・".join(b["bill_numbers"]))
        self.assertEqual(ct.JOINED_NAME_SESSIONS, set(ct.SESSIONS) - {R5, "reiwa5-09-teireikai", "reiwa5-06-teireikai"})

    def test_old_drafts_names(self) -> None:
        # 前からの会期の下書きのファイル名・区切りのフォルダ名に「〜」は無い（新しい会期は「〜」の形を使う）
        for s in ct.JOINED_NAME_SESSIONS:
            for p in (ct.DRAFTS_ROOT / s).rglob("*.json"):
                self.assertNotIn("〜", str(p.relative_to(ct.DRAFTS_ROOT)))

    def test_new_session(self) -> None:
        self.assertEqual(ct.file_key([f"議第{n}号" for n in range(136, 163)], R5), "議第136号〜議第162号")
        self.assertEqual(ct.file_key(["議第106号", "議第107号", "議第108号"], R5), "議第106号〜議第108号")
        self.assertEqual(ct.file_key(["議第113号", "議第114号"], R5), "議第113号・議第114号")
        self.assertEqual(ct.file_key(["議第164号"], R5), "議第164号")
        self.assertEqual(ct.file_key(["議第63号", "議第68号", "議第69号"], R5), "議第63号・議第68号・議第69号")
        self.assertEqual(ct.file_key(["議第1号", "議第2号", "認第3号"], R5), "議第1号・議第2号・認第3号")
        self.assertEqual(ct.file_key(["議第107号", "議第108号", "議第109号"], "reiwa6-12-teireikai"), "議第107号・議第108号・議第109号")

    def test_find_bill_both_forms(self) -> None:
        for name in ("議第136号〜議第162号", "・".join(f"議第{n}号" for n in range(136, 163)), "議第150号"):
            cdir, _, b = ct.find_bill(name, R5)
            self.assertEqual((cdir, b["bill_numbers"][0]), ("sangyou-kensetsu", "議第136号"))
        _, _, b = ct.find_bill("議第107号・議第108号・議第109号・議第110号・議第111号・議第112号・議第113号", "reiwa6-12-teireikai")
        self.assertEqual(len(b["bill_numbers"]), 7)

    def test_check_wants_new_name(self) -> None:
        # 令和5年12月の27件の下書きを「・」の名前で置くと、ファイル名で止まる（中身の bill_numbers が正）
        b = r5_group("sangyou-kensetsu", "議第136号")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, want in (("・".join(b["bill_numbers"])[:40] + ".json", True), ("議第136号〜議第162号.json", False)):
                dst = root / R5 / "sangyou-kensetsu" / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(json.dumps({"bill_numbers": b["bill_numbers"], "session": R5, "committee": "産業建設委員会"}, ensure_ascii=False), encoding="utf-8")
                saved = ct.DRAFTS_ROOT
                ct.DRAFTS_ROOT = root
                try:
                    errs = ct.check_draft(dst, quiet=True)  # 中身の無い下書きなので、ほかの誤りも出る
                finally:
                    ct.DRAFTS_ROOT = saved
                self.assertEqual(any("は 議第136号〜議第162号.json" in e for e in errs), want, errs[:3])


class AboutBillsTest(unittest.TestCase):
    """やり取りの about_bills（どの議案のことか。2026-12-18）：指定管理者の一括審査の2つのまとまりだけ。記録の行で確かめる。"""

    def setUp(self) -> None:
        self.b = r5_group("sangyou-kensetsu", "議第136号")
        sh = ct.SESSIONS[R5]["sangyou-kensetsu"]["shinsa"]
        self.lines = ct.load_lines(sh["file"])
        a, z = self.b["range"]
        self.sp = {s["start_line"]: s for s in ct.speeches(ct.load_split(sh["file"])) if a <= s["start_line"] <= z}
        # 235行：片野委員の問い（236行で議第138号の番号と施設の名前を挙げる）。答弁は次の ◎
        self.q = 235
        self.ans = min(ln for ln, s in self.sp.items() if s["marker"] == "◎" and ln > self.q)
        self.word = "パスカル清見"
        self.cl = 236  # 問いの発言の2行目（開始行でなくても、発言の中の行ならよい）
        self.assertIn(self.word, self.lines[self.cl - 1])

    def run_check(self, about, b=None) -> list[str]:
        e = {"no": 1, "question_lines": [self.q], "answers": [{"lines": [self.ans]}], "about_bills": about}
        errs: list[str] = []
        ct.check_about_bills("やり取り1", e, b or self.b, self.sp, self.lines, errs)
        return errs

    def test_ok(self) -> None:
        self.assertEqual(self.run_check({"bills": ["議第138号"], "clue": f"「{self.word}」（{self.cl}行）"}), [])

    def test_empty_ok(self) -> None:
        self.assertEqual(self.run_check({"bills": [], "clue": None}), [])
        self.assertEqual(self.run_check(None), [])

    def test_outside_group(self) -> None:
        errs = self.run_check({"bills": ["議第116号"], "clue": f"「{self.word}」（{self.cl}行）"})
        self.assertTrue(any("bill_numbers）にありません" in e for e in errs), errs)

    def test_order_and_dup(self) -> None:
        errs = self.run_check({"bills": ["議第145号", "議第143号"], "clue": f"「{self.word}」（{self.cl}行）"})
        self.assertTrue(any("まとまりの順" in e for e in errs), errs)
        errs = self.run_check({"bills": ["議第138号", "議第138号"], "clue": f"「{self.word}」（{self.cl}行）"})
        self.assertTrue(any("同じ番号が2つ" in e for e in errs), errs)

    def test_clue_needed_and_checked(self) -> None:
        self.assertTrue(any("clue がありません" in e for e in self.run_check({"bills": ["議第138号"], "clue": None})))
        self.assertTrue(any("（○行）の形" in e for e in self.run_check({"bills": ["議第138号"], "clue": self.word})))
        self.assertTrue(any("行にありません" in e for e in self.run_check({"bills": ["議第138号"], "clue": f"「飛騨民俗村です」（{self.cl}行）"})))
        self.assertTrue(any("clue は null" in e for e in self.run_check({"bills": [], "clue": f"「{self.word}」（{self.cl}行）"})))

    def test_clue_line_in_exchange(self) -> None:
        # 「」の字が行にあっても、このやり取りの問い・答弁の発言の外の行なら止まる
        other = next(ln for ln, s in self.sp.items() if s["marker"] == "◆" and ln > self.ans + 5)
        word = ct.line_body(self.lines[other - 1])[:6]
        errs = self.run_check({"bills": ["議第138号"], "clue": f"「{word}」（{other}行）"})
        self.assertTrue(any("問いか答弁の発言の中にありません" in e for e in errs), errs)

    def test_shape(self) -> None:
        self.assertTrue(any("{bills, clue}" in e for e in self.run_check(["議第138号"])))
        self.assertTrue(any("{bills, clue}" in e for e in self.run_check({"bills": ["議第138号"]})))

    def test_only_allowed_groups(self) -> None:
        # 令和5年12月のほかの一括審査（議第113・114号）・令和6年12月の一括審査では使えない
        for b in (r5_group("fukushi-bunkyou", "議第113号"), r5_group("soumu-kankyou", "議第106号"),
                  next(x for x in ct.SESSIONS["reiwa6-12-teireikai"]["fukushi-bunkyou"]["bills"] if len(x["bill_numbers"]) == 7)):
            errs = self.run_check({"bills": [], "clue": None}, b=b)
            self.assertTrue(any("about_bills_allowed" in e for e in errs), errs)
        allowed = [(s, b["bill_numbers"][0]) for s, cs in ct.SESSIONS.items() for c in cs.values() for b in c["bills"] if b.get("about_bills_allowed")]
        self.assertEqual(allowed, [(R5, "議第116号"), (R5, "議第136号")])

    def test_old_draft_with_about_bills(self) -> None:
        # 前の会期の一括審査の下書き（令和6年12月の福祉文教 議第107〜113号）に足すと、check で止まる
        rel = ("reiwa6-12-teireikai", "fukushi-bunkyou", "議第107号・議第108号・議第109号・議第110号・議第111号・議第112号・議第113号.json")
        src = ct.DRAFTS_ROOT.joinpath(*rel)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dst = root.joinpath(*rel)
            dst.parent.mkdir(parents=True)
            shutil.copy(src, dst)
            saved = ct.DRAFTS_ROOT
            ct.DRAFTS_ROOT = root
            try:
                self.assertEqual(ct.check_draft(dst, quiet=True), [])
                d = json.loads(dst.read_text(encoding="utf-8"))
                d["shinsa"]["exchanges"][0]["about_bills"] = {"bills": ["議第107号"], "clue": "「図書館」（1行）"}
                dst.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
                errs = ct.check_draft(dst, quiet=True)
            finally:
                ct.DRAFTS_ROOT = saved
        self.assertTrue(any("about_bills_allowed" in e for e in errs), errs)

    def test_note_fields(self) -> None:
        d = {"shinsa": {"exchanges": [{"about_bills": {"bills": ["議第138号"], "clue": "「x」（1行）"}}]}}
        self.assertIn(("exchanges[0].about_bills.clue", "「x」（1行）"), ct.note_fields(d))


class R5SessionTableTest(unittest.TestCase):
    """令和5年12月定例会の表：4委員会・21のまとまり・69件、論点が委員長のまとめの行にそのままある。"""

    def test_count(self) -> None:
        cs = ct.SESSIONS[R5]
        self.assertEqual([len(c["bills"]) for c in cs.values()], [5, 8, 2, 6])
        self.assertEqual(sum(len(b["bill_numbers"]) for c in cs.values() for b in c["bills"]), 69)

    def test_points_in_sources(self) -> None:
        for c in ct.SESSIONS[R5].values():
            for b in c["bills"]:
                rt = b.get("ronten", c["ronten"])
                if rt is None:
                    self.assertEqual(b["points"], [])
                    continue
                r = ct.load_lines(rt["file"])
                more = {no: m for m in b.get("ronten_more", []) for no in m["point_nos"]}
                for i, p in enumerate(b["points"], 1):
                    m = more.get(i)
                    rr = ct.load_lines(m["file"]) if m else r
                    srcs = [ct.line_body(rr[ln - 1]) for ln in (m["source_lines"] if m else b["source_lines"])]
                    self.assertTrue(any(p in s for s in srcs), (b["bill_numbers"], p))



R509 = "reiwa5-09-teireikai"


def r509_bill(cdir: str, first: str, session: str = R509) -> tuple[dict, dict]:
    c = ct.SESSIONS[session][cdir]
    return c, next(b for b in c["bills"] if b["bill_numbers"][0] == first)


def r509_checkers(errs: list[str], fname: str):
    names, surnames, roles = ct.name_patterns(ct.load_split(fname))
    role_alt = "|".join(sorted((re.escape(r) for r in roles), key=len, reverse=True))

    def check_numbers(where: str, text: str, src: str) -> None:
        for tok in ct.NUM_TOKEN.findall(text):
            if tok not in src and not ct.polite_aru_ok(tok, src):
                errs.append(f"{where}: 数字「{tok}」が原文にありません")

    def check_names(where: str, text: str) -> None:
        for nm in names:
            if nm in text:
                errs.append(f"{where}: 氏名「{nm}」が入っています")

    return check_numbers, check_names


def r509_lb(lines: list[str], ln: int) -> dict:
    return {"line": ln, "text": ct.line_body(lines[ln - 1])}


def r509_statements(split: dict, x0: int, x1: int, with_answers: bool = False) -> list[dict]:
    out = []
    for s in ct.speeches(split):
        if x0 <= s["start_line"] <= x1 and (ct.is_question(s) or (with_answers and s["marker"] == "◎")):
            out.append({"no": len(out) + 1, "lines": [s["start_line"]], "speaker": s["role"] if s["marker"] == "◎" else s["speaker"], "summary": "意見を述べた。"})
    return out


def r509_draft(cdir: str, first: str, session: str = R509) -> dict:
    """記録から組み立てた、決まりどおりの小さな下書き（要約は決まり文句）。区切りでない議案だけ。
    表の chair_question_lines（令和5年6月の議第55号）の委員長の ○ も問いにする。"""
    c, b = r509_bill(cdir, first, session)
    cq = set(b.get("chair_question_lines") or ())
    sh = b.get("shinsa", c["shinsa"])
    lines, split = ct.load_lines(sh["file"]), ct.load_split(sh["file"])
    a, z = b["range"]
    tdis = b["discussion"]
    starts = [b["result_lines"][0]]
    if tdis["held"]:
        starts.append(tdis["range"][0])
    if "proposal" in tdis:
        starts.append(tdis["proposal"]["lines"][0])
    stop = min(starts)
    ex: list[dict] = []
    exchanges: list[dict] = []
    unmatched: list[dict] = []
    cur = None
    for s in ct.speeches(split):
        ln = s["start_line"]
        if not (a <= ln < stop):
            continue
        if ct.is_question(s) or ln in cq:
            if cur is not None and not cur["answers"]:
                exchanges.pop()
                unmatched.append({"lines": cur["question_lines"], "reason": "答弁の無い発言。"})
            cur = {"no": 0, "question_lines": [ln], "questioner": s["speaker"], "question_summary": "問うた。", "question_quote": None,
                   "points": [], "point_clue": None, "answers": []}
            exchanges.append(cur)
        elif s["marker"] == "◎":
            tgt = ex if cur is None else cur["answers"]
            if tgt and tgt[-1]["role"] == s["role"]:
                tgt[-1]["lines"].append(ln)
            else:
                tgt.append({"lines": [ln], "role": s["role"]} if cur is None else {"lines": [ln], "role": s["role"], "summary": "答えた。"})
    if cur is not None and not cur["answers"]:
        exchanges.pop()
        unmatched.append({"lines": cur["question_lines"], "reason": "答弁の無い発言。"})
    for i, e in enumerate(exchanges, 1):
        e["no"] = i
    rt = b.get("ronten", c["ronten"])
    ronten = None
    if rt is not None:
        rl = ct.load_lines(rt["file"])
        ronten = {"date": rt["date"], "file": rt["file"], "honkaigi_shitsugi": r509_lb(rl, b["honkaigi_line"]),
                  "sources": [r509_lb(rl, ln) for ln in b["source_lines"]],
                  "points": [{"no": i, "text": p, "missing": None, "related": []} for i, p in enumerate(b["points"], 1)]}
    if tdis["held"]:
        dis = {"held": True, "quotes": [r509_lb(lines, ln) for ln in tdis["quote_lines"]], "statements": r509_statements(split, *tdis["range"]),
               "closing": r509_lb(lines, tdis["closing_line"])}
    else:
        q = list(tdis.get("lines") or ([] if tdis.get("line") is None else [tdis["line"]]))
        dis = {"held": False, "quotes": [r509_lb(lines, ln) for ln in q], "statements": [], "closing": None}
    if "proposal" in tdis:
        tp = tdis["proposal"]
        dis["proposal"] = {"lines": list(tp["lines"]), "statements": r509_statements(split, *tp["lines"]),
                           "standing": [r509_lb(lines, ln) for ln in tp["standing_lines"]], "result": tp["result"]}
    shd = {"date": sh["date"], "file": sh["file"], "range": b["range"], "explanation": ex[0] if len(ex) == 1 else ex,
           "exchanges": exchanges, "unmatched": unmatched, "discussion": dis, "results": [r509_lb(lines, ln) for ln in b["result_lines"]],
           "no_question": None}
    if "after_vote" in b:
        tav = b["after_vote"]
        shd["after_vote"] = {
            "date": sh["date"], "file": sh["file"], "range": tav["range"], "opening": r509_lb(lines, tav["opening_line"]),
            "statements": r509_statements(split, *tav["range"], with_answers=True),
            "decided": [r509_lb(lines, ln) for ln in tav["decided_lines"]],
            "announced": [r509_lb(lines, ln) for ln in tav["announced_lines"]],
            "conveyed": {"date": sh["date"], "file": sh["file"], "words": [r509_lb(lines, ln) for ln in tav["conveyed_lines"]]},
        }
    return {"session": session, "bill_numbers": b["bill_numbers"], "committee": c["name"], "ronten": ronten, "shinsa": shd, "doubts": [], "irregular": []}


def r509_check(d: dict, cdir: str) -> list[str]:
    """下書きを一時のフォルダに置いて check_draft にかける（会期は下書きの session）。"""
    s = d["session"]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        dst = root / s / cdir / (ct.file_key(d["bill_numbers"], s) + ".json")
        dst.parent.mkdir(parents=True)
        dst.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        saved = ct.DRAFTS_ROOT
        ct.DRAFTS_ROOT = root
        try:
            return ct.check_draft(dst, quiet=True)
        finally:
            ct.DRAFTS_ROOT = saved


class R509SessionTableTest(unittest.TestCase):
    """令和5年9月定例会の表：4委員会・21のまとまり・25件、論点が委員長のまとめの行にそのままある、認第1号は区切り12。"""

    def test_count(self) -> None:
        cs = ct.SESSIONS[R509]
        self.assertEqual([len(c["bills"]) for c in cs.values()], [2, 3, 4, 12])
        self.assertEqual(sum(len(b["bill_numbers"]) for c in cs.values() for b in c["bills"]), 25)

    def test_points_in_sources(self) -> None:
        for c in ct.SESSIONS[R509].values():
            for b in c["bills"]:
                rt = b.get("ronten", c["ronten"])
                if rt is None:
                    self.assertEqual(b["points"], [])
                    continue
                r = ct.load_lines(rt["file"])
                srcs = [ct.line_body(r[ln - 1]) for ln in b["source_lines"]]
                for p in b["points"]:
                    self.assertTrue(any(p in s for s in srcs), (b["bill_numbers"], p))

    def test_parts(self) -> None:
        _, b = r509_bill("yosan-kessan", "認第1号")
        self.assertEqual([p["no"] for p in b["parts"]], list(range(1, 13)))
        self.assertEqual([p["no"] for p in b["parts"] if "no_question_line" in p], [2, 4, 11])
        for pt in b["parts"]:
            self.assertIn(pt["label"], ct.load_lines(pt["shinsa"]["file"])[pt["open_line"] - 1])

    def test_new_shapes_only_marked(self) -> None:
        got = [(k, b["bill_numbers"][0]) for s, cs in ct.SESSIONS.items() for k, c in cs.items() for b in c["bills"] if "proposal" in b["discussion"]]
        self.assertEqual(got, [("fukushi-bunkyou", "議第83号"), ("yosan-kessan", "認第1号"), ("yosan-kessan", "認第5号"), ("soumu-kankyou", "議第55号")])
        got = [(s, b["bill_numbers"][0]) for s, cs in ct.SESSIONS.items() for c in cs.values() for b in c["bills"] if "after_vote" in b]
        self.assertEqual(got, [("reiwa6-03-teireikai", "議第39号"), (R509, "議第103号")])

    def test_regular_drafts_pass(self) -> None:
        # 討議をするかを決めた所（議第83号・認第5号）、採決のあとの協議（議第103号）、討議の申出から（認第2号）、質疑0問（議第95号）
        for cdir, first in (("fukushi-bunkyou", "議第83号"), ("yosan-kessan", "認第5号"), ("sangyou-kensetsu", "議第103号"),
                            ("yosan-kessan", "認第2号"), ("yosan-kessan", "議第95号")):
            d = r509_draft(cdir, first)
            if first == "議第95号":
                d["shinsa"]["no_question"] = r509_lb(ct.load_lines(d["shinsa"]["file"]), 984)
            self.assertEqual(r509_check(d, cdir), [], first)


class ProposalTest(unittest.TestCase):
    """討議をするかを決めた所（discussion.proposal。2026-12-18 追加）。"""

    def errs_of(self, fn, cdir: str = "fukushi-bunkyou", first: str = "議第83号") -> list[str]:
        d = r509_draft(cdir, first)
        fn(d)
        return r509_check(d, cdir)

    def assertStops(self, errs: list[str], part: str) -> None:
        self.assertTrue(any(part in e for e in errs), errs)

    def test_missing(self) -> None:
        self.assertStops(self.errs_of(lambda d: d["shinsa"]["discussion"].pop("proposal")), "討議をするかを決めた所がある議案なので")

    def test_not_in_table(self) -> None:
        # 表に proposal が無い議案（議第84号）で持つと止まる
        def add(d: dict) -> None:
            d["shinsa"]["discussion"]["proposal"] = {"lines": [204, 206], "statements": [], "standing": [], "result": "not_held"}
        self.assertStops(self.errs_of(add, first="議第84号"), "表で討議をするかを決めた所（discussion.proposal）がある議案だけが持つ")

    def test_old_draft_with_proposal(self) -> None:
        # 前の会期の下書き（令和6年6月の予算決算 議第78号）に足すと止まる
        src = ct.DRAFTS_ROOT / "reiwa6-06-teireikai" / "yosan-kessan" / "議第78号.json"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dst = root / "reiwa6-06-teireikai" / "yosan-kessan" / "議第78号.json"
            dst.parent.mkdir(parents=True)
            shutil.copy(src, dst)
            saved = ct.DRAFTS_ROOT
            ct.DRAFTS_ROOT = root
            try:
                self.assertEqual(ct.check_draft(dst, quiet=True), [])
                d = json.loads(dst.read_text(encoding="utf-8"))
                d["shinsa"]["discussion"]["proposal"] = {"lines": [1, 2], "statements": [], "standing": [], "result": "not_held"}
                dst.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
                errs = ct.check_draft(dst, quiet=True)
            finally:
                ct.DRAFTS_ROOT = saved
        self.assertStops(errs, "proposal は、表で討議をするかを決めた所")

    def test_result_against_held(self) -> None:
        self.assertStops(self.errs_of(lambda d: d["shinsa"]["discussion"]["proposal"].update(result="not_held")), "proposal.result は表の「held」")

        def flip(d: dict) -> None:
            d["shinsa"]["discussion"]["proposal"]["result"] = "held"
        # 認第5号（討議をしなかった）で held と書くと止まる
        self.assertStops(self.errs_of(flip, "yosan-kessan", "認第5号"), "proposal.result は表の「not_held」")

    def test_table_result_against_held(self) -> None:
        c, b = r509_bill("fukushi-bunkyou", "議第83号")
        tdis = copy.deepcopy(b["discussion"])
        tdis["proposal"]["result"] = "not_held"
        errs: list[str] = []
        ct.check_proposal_table(tdis, b, *b["range"], errs)
        self.assertStops(errs, "discussion.held（True）と食い違います")

    def test_table_overlap(self) -> None:
        c, b = r509_bill("fukushi-bunkyou", "議第83号")
        for lines, what in (([118, 150], "委員間討議の範囲"), ([118, 149], "委員間討議の範囲"), ([118, 169], "採決の結果の行")):
            tdis = copy.deepcopy(b["discussion"])
            tdis["proposal"]["lines"] = lines
            errs: list[str] = []
            ct.check_proposal_table(tdis, b, *b["range"], errs)
            self.assertStops(errs, what)
        # 討議をしなかった議案で、委員間討議の委員長の言葉の行（line）を proposal の中に置くと止まる
        c, b = r509_bill("yosan-kessan", "認第5号")
        tdis = copy.deepcopy(b["discussion"])
        tdis["line"] = 586
        errs = []
        ct.check_proposal_table(tdis, b, *b["range"], errs)
        self.assertStops(errs, "委員間討議の委員長の言葉の行")
        # 採決のあとの協議の範囲とも
        c, b = r509_bill("sangyou-kensetsu", "議第103号")
        tdis = copy.deepcopy(b["discussion"])
        tdis["proposal"] = {"lines": [354, 360], "standing_lines": [354], "result": "held"}
        errs = []
        ct.check_proposal_table(tdis, b, *b["range"], errs)
        self.assertStops(errs, "採決のあとの協議の範囲")

    def test_member_dropped_or_twice(self) -> None:
        self.assertStops(self.errs_of(lambda d: d["shinsa"]["discussion"]["proposal"]["statements"].pop()), "statements に入っていない ◆")

        def twice(d: dict) -> None:
            # 申出の ◆ を、やり取りにも入れる
            d["shinsa"]["unmatched"].append({"lines": [118], "reason": "申出。"})
        self.assertStops(self.errs_of(twice), "同じ ◆ が2回使われています")

    def test_standing_text(self) -> None:
        def change(d: dict) -> None:
            d["shinsa"]["discussion"]["proposal"]["standing"][-1]["text"] = "起立多数です。"
        self.assertStops(self.errs_of(change), "proposal.standing: text が 148 行と一字も同じではありません")

    def test_chair_words(self) -> None:
        lines = ct.load_lines(ct.SESSIONS[R509]["fukushi-bunkyou"]["shinsa"]["file"])

        def good(d: dict) -> None:
            sts = d["shinsa"]["discussion"]["proposal"]["statements"]
            sts.insert(2, {"chair": True, "line": 124, "text": ct.line_body(lines[123])})
        self.assertEqual(self.errs_of(good), [])

        def standing_twice(d: dict) -> None:
            d["shinsa"]["discussion"]["proposal"]["statements"].append({"chair": True, "line": 146, "text": ct.line_body(lines[145])})
        self.assertStops(self.errs_of(standing_twice), "standing の行と同じ行です")

        def out_of_order(d: dict) -> None:
            d["shinsa"]["discussion"]["proposal"]["statements"].insert(0, {"chair": True, "line": 124, "text": ct.line_body(lines[123])})
        self.assertStops(self.errs_of(out_of_order), "記録の順に")

    def test_merge_carries(self) -> None:
        # 2026-12-18（令和5年 第7段階 F）から、merge は proposal を落とさずに運ぶ。区切りを持つ議案（認第1号）は、
        # 全体のファイルの discussion を assemble_parts がそのまま運ぶ
        self.assertFalse(hasattr(ct, "drop_proposal"))
        folder = ct.DRAFTS_ROOT / R509 / "yosan-kessan" / "認第1号"
        p0 = json.loads((folder / "part00.json").read_text(encoding="utf-8"))
        d = ct.assemble_parts(folder)
        self.assertEqual(d["shinsa"]["discussion"]["proposal"], p0["shinsa"]["discussion"]["proposal"])
        self.assertEqual(d["shinsa"]["discussion"]["proposal"]["result"], "not_held")

    def test_overall_range_start(self) -> None:
        _, b = r509_bill("yosan-kessan", "認第1号")
        self.assertEqual(ct.discussion_start(b["discussion"], b["result_lines"]), 1026)
        _, b39 = table_39()
        self.assertEqual(ct.discussion_start(b39["discussion"], b39["result_lines"]), b39["discussion"]["range"][0])


class AfterVote103Test(unittest.TestCase):
    """採決のあとの協議を広げた形（令和5年9月の産業建設 議第103号。2026-12-18）：next_day 無し、conveyed、副委員長の ○。"""

    def run_av(self, fn=None, tav: dict | None = None) -> list[str]:
        c, b = r509_bill("sangyou-kensetsu", "議第103号")
        av = r509_draft("sangyou-kensetsu", "議第103号")["shinsa"]["after_vote"]
        if fn:
            fn(av)
        errs: list[str] = []
        cn, cm = r509_checkers(errs, ct.SK5_0919["file"])
        ct.check_after_vote(tav or b["after_vote"], av, c, ct.SK5_0919, b["result_lines"], [], errs, cn, cm, disc=b["discussion"], sh={})
        return errs

    def assertStops(self, errs: list[str], part: str) -> None:
        self.assertTrue(any(part in e for e in errs), errs)

    def test_good_without_next_day(self) -> None:
        self.assertEqual(self.run_av(), [])

    def test_vice_chair_counted(self) -> None:
        av = r509_draft("sangyou-kensetsu", "議第103号")["shinsa"]["after_vote"]
        self.assertIn([358], [x["lines"] for x in av["statements"]])
        self.assertIn("西本泰輝", [x["speaker"] for x in av["statements"]])

        def drop(av: dict) -> None:
            av["statements"] = [x for x in av["statements"] if x["lines"] != [358]]
            for i, x in enumerate(av["statements"], 1):
                x["no"] = i
        self.assertStops(self.run_av(drop), "副委員長の ○")

    def test_next_day_not_in_table(self) -> None:
        self.assertStops(self.run_av(lambda av: av.update(next_day={"date": "2023-09-20", "file": "x", "words": []})), "next_day は、表に翌日の言葉")

    def test_conveyed(self) -> None:
        self.assertStops(self.run_av(lambda av: av.pop("conveyed")), "conveyed")
        self.assertStops(self.run_av(lambda av: av["conveyed"]["words"][0].update(text="理事者に申し上げます。")), "conveyed.words: text が 369 行と一字も同じではありません")
        self.assertStops(self.run_av(lambda av: av["conveyed"].update(date="2023-09-20")), "conveyed の date・file")
        self.assertStops(self.run_av(lambda av: av["statements"].append({"chair": True, "line": 369, "text": "理事者に申し上げます。"})), "conveyed の行と同じ行です")

    def test_table_conveyed_before_decided(self) -> None:
        _, b = r509_bill("sangyou-kensetsu", "議第103号")
        tav = copy.deepcopy(b["after_vote"])
        tav["conveyed_lines"] = [364]
        self.assertStops(self.run_av(tav=tav), "決まったこと（368 行）より後の委員長の発言の中の行ではありません")

    def test_conveyed_only_where_table_says(self) -> None:
        # 令和6年3月の議第39号に conveyed を足すと止まる（next_day はそのまま要る）
        av, irr = good_after_vote()
        av["conveyed"] = {"date": "2024-03-21", "file": "x", "words": []}
        self.assertTrue(any("conveyed は、表に同じ日の理事者への言葉" in e for e in run(av, irr)))
        av, irr = good_after_vote()
        av.pop("next_day")
        self.assertTrue(any("next_day" in e for e in run(av, irr)))

    def test_in_draft_counts(self) -> None:
        # 下書きの中で：協議の ◆ をやり取りにも入れると2回、協議から落とすと「どこにも入っていない」
        d = r509_draft("sangyou-kensetsu", "議第103号")
        d["shinsa"]["unmatched"].append({"lines": [356], "reason": "要望。"})
        self.assertTrue(any("同じ ◆ が2回" in e for e in r509_check(d, "sangyou-kensetsu")))
        d = r509_draft("sangyou-kensetsu", "議第103号")
        d["shinsa"].pop("after_vote")
        errs = r509_check(d, "sangyou-kensetsu")
        self.assertTrue(any("表では採決のあとの協議がある議案なので" in e for e in errs), errs)

    def test_discussion_vice_chair(self) -> None:
        # 委員間討議の中の副委員長の ○（333行）を statements から落とすと止まる
        d = r509_draft("sangyou-kensetsu", "議第103号")
        sts = [x for x in d["shinsa"]["discussion"]["statements"] if x["lines"] != [333]]
        for i, x in enumerate(sts, 1):
            x["no"] = i
        d["shinsa"]["discussion"]["statements"] = sts
        self.assertTrue(any("委員間討議の所の ◆" in e for e in r509_check(d, "sangyou-kensetsu")))


class PoliteAruTest(unittest.TestCase):
    """数字の確かめで、丁寧語の「ござい」を「あ」にしただけの所を通す（2026-12-18、令和5年9月の議第103号）。"""

    def test_unit_and_gozai(self) -> None:
        src = "リフトも６基ございますので、それ以上にかかる"
        self.assertEqual(ct.NUM_TOKEN.findall("６基あるので、それ以上にかかる。"), ["６基あ"])
        self.assertTrue(ct.polite_aru_ok("６基あ", src))

    def test_no_unit_or_other_suffix_stops(self) -> None:
        self.assertFalse(ct.polite_aru_ok("６あ", "６ございます"))
        self.assertFalse(ct.polite_aru_ok("６基で", "６基ございます"))
        self.assertFalse(ct.polite_aru_ok("７基あ", "６基ございます"))


if __name__ == "__main__":
    unittest.main()


R506 = "reiwa5-06-teireikai"


class R506SessionTableTest(unittest.TestCase):
    """令和5年6月定例会の表：4委員会・8件（福祉文教の請願第1号はあとで足す）、論点が委員長のまとめの行にそのままある。"""

    def test_count(self) -> None:
        cs = ct.SESSIONS[R506]
        self.assertEqual(list(cs), ["soumu-kankyou", "fukushi-bunkyou", "sangyou-kensetsu", "yosan-kessan"])
        gi = [[b["bill_numbers"][0] for b in c["bills"] if b["bill_numbers"][0].startswith("議第")] for c in cs.values()]
        self.assertEqual([len(x) for x in gi], [3, 1, 1, 3])
        self.assertEqual(gi[3], ["議第59号", "議第80号", "議第60号"])
        _, b = r509_bill("sangyou-kensetsu", "議第58号", R506)
        self.assertEqual(b["points"], [])

    def test_points_in_sources(self) -> None:
        for c in ct.SESSIONS[R506].values():
            for b in c["bills"]:
                rt = b.get("ronten", c["ronten"])
                if rt is None:
                    self.assertEqual(b["points"], [])
                    continue
                r = ct.load_lines(rt["file"])
                srcs = [ct.line_body(r[ln - 1]) for ln in b["source_lines"]]
                for p in b["points"]:
                    self.assertTrue(any(p in s for s in srcs), (b["bill_numbers"], p))

    def test_chair_question_only_marked(self) -> None:
        got = [(s, b["bill_numbers"][0], b["chair_question_lines"]) for s, cs in ct.SESSIONS.items() for c in cs.values() for b in c["bills"]
               if "chair_question_lines" in b]
        self.assertEqual(got, [(R506, "議第55号", [262])])

    def test_generated_drafts_pass(self) -> None:
        for cdir, first in (("soumu-kankyou", "議第55号"), ("fukushi-bunkyou", "議第56号"), ("sangyou-kensetsu", "議第58号"),
                            ("yosan-kessan", "議第80号"), ("yosan-kessan", "議第60号")):
            d = r509_draft(cdir, first, R506)
            if first == "議第60号":
                self.assertEqual(d["shinsa"]["exchanges"], [])
                d["shinsa"]["no_question"] = r509_lb(ct.load_lines(d["shinsa"]["file"]), 285)
            self.assertEqual(r509_check(d, cdir), [], first)

    def test_real_drafts_pass(self) -> None:
        paths = sorted((ct.DRAFTS_ROOT / R506).rglob("*.json"))
        self.assertGreaterEqual(len(paths), 8)
        for p in paths:
            self.assertEqual(ct.check_draft(p, quiet=True), [], p.name)


class ChairQuestionTest(unittest.TestCase):
    """委員長の問い（表の chair_question_lines。2026-12-18 追加。令和5年6月の議第55号 262行）。"""

    def errs_of(self, fn) -> list[str]:
        d = r509_draft("soumu-kankyou", "議第55号", R506)
        fn(d)
        return r509_check(d, "soumu-kankyou")

    def assertStops(self, errs: list[str], part: str) -> None:
        self.assertTrue(any(part in e for e in errs), errs)

    def test_question_is_262(self) -> None:
        d = r509_draft("soumu-kankyou", "議第55号", R506)
        e = next(x for x in d["shinsa"]["exchanges"] if x["question_lines"] == [262])
        self.assertEqual(e["questioner"], "車戸明良")
        self.assertEqual(e["answers"][0]["lines"], [263])

    def test_dropped(self) -> None:
        def drop(d: dict) -> None:
            d["shinsa"]["exchanges"] = [x for x in d["shinsa"]["exchanges"] if x["question_lines"] != [262]]
        self.assertStops(self.errs_of(drop), "委員長の問い（表の chair_question_lines）の 262 行")

    def test_in_unmatched_ok(self) -> None:
        def move(d: dict) -> None:
            ex = d["shinsa"]["exchanges"]
            i = next(i for i, x in enumerate(ex) if x["question_lines"] == [262])
            x = ex.pop(i)
            d["shinsa"]["unmatched"].append({"lines": [262], "reason": "試し。"})
            ex[-1]["answers"].append(x["answers"][0])
        errs = self.errs_of(move)
        self.assertFalse(any("chair_question_lines" in e for e in errs), errs)

    def test_as_chair(self) -> None:
        def put(d: dict) -> None:
            ex = d["shinsa"]["exchanges"]
            ex[0]["chair"] = [{"line": 262, "text": ct.speech_body(next(s for s in ct.speeches(ct.load_split(d["shinsa"]["file"])) if s["start_line"] == 262))}]
        self.assertStops(self.errs_of(put), "chair: 262 行は表の委員長の問い")

    def test_table_line_not_chair(self) -> None:
        # 表の chair_question_lines が委員長の ○ でない行（◆ 254行）を指すと止まる
        c, b = r509_bill("soumu-kankyou", "議第55号", R506)
        saved = b["chair_question_lines"]
        b["chair_question_lines"] = [254]
        try:
            d = r509_draft("soumu-kankyou", "議第55号", R506)
            errs = r509_check(d, "soumu-kankyou")
        finally:
            b["chair_question_lines"] = saved
        self.assertStops(errs, "表の chair_question_lines の 254 行は")

    def test_unmarked_chair_not_question(self) -> None:
        # 表に無い委員長の ○（議第54号の115行：質疑を終えて委員間討議の申出を尋ねた言葉）は問いにできない
        d = r509_draft("soumu-kankyou", "議第54号", R506)
        d["shinsa"]["unmatched"].append({"lines": [115], "reason": "試し。"})
        self.assertTrue(r509_check(d, "soumu-kankyou"))
