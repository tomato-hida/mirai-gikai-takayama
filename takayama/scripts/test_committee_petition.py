"""
committee_tool.py の、請願の審査の形（shinsa.petition）と、下書きに出さない氏名（委員会の表の hidden_names）のテスト（2026-12-18）。

  python -m unittest takayama/scripts/test_committee_petition.py

令和5年6月の福祉文教 請願第1号の下書きが通ること、わざと崩した下書きで止まること（否定のテスト）を見る。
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

# 公開用の写し（記録の氏名は●に置きかえ済み。public_redact.py）の中で流しているか。そこでは本物の氏名の試験を飛ばす
RECORD_REDACTED = not ct.hidden_names(ct.SESSIONS["reiwa5-06-teireikai"]["fukushi-bunkyou"])[0]
ct.HIDDEN_REDACTED.clear()

SESSION = "reiwa5-06-teireikai"
CDIR = "fukushi-bunkyou"
PET_FILE = "請願第1号.json"


def real(name: str = PET_FILE) -> dict:
    return json.loads((ct.DRAFTS_ROOT / SESSION / CDIR / name).read_text(encoding="utf-8"))


def check(d: dict, name: str = PET_FILE) -> list[str]:
    """下書きを一時のフォルダに置いて check_draft にかける。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        dst = root / SESSION / CDIR / name
        dst.parent.mkdir(parents=True)
        dst.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        saved = ct.DRAFTS_ROOT
        ct.DRAFTS_ROOT = root
        try:
            return ct.check_draft(dst, quiet=True)
        finally:
            ct.DRAFTS_ROOT = saved


def table() -> tuple[dict, dict]:
    c = ct.SESSIONS[SESSION][CDIR]
    return c, next(b for b in c["bills"] if b["bill_numbers"] == ["請願第1号"])


def hidden() -> dict[str, set[str]]:
    h, errs = ct.hidden_names(table()[0])
    assert not errs, errs
    return h


class PetitionTest(unittest.TestCase):
    def assertStops(self, errs: list[str], part: str) -> None:
        self.assertTrue(any(part in e for e in errs), f"「{part}」で止まっていません（{len(errs)} 件）")

    def test_real_draft_passes(self) -> None:
        self.assertEqual(check(real()), [])

    def test_only_marked_bill_has_petition_table(self) -> None:
        got = [(s, b["bill_numbers"][0]) for s, cs in ct.SESSIONS.items() for c in cs.values() for b in c["bills"] if "petition" in b]
        self.assertEqual(got, [(SESSION, "請願第1号")])
        got_h = [(s, k) for s, cs in ct.SESSIONS.items() for k, c in cs.items() if "hidden_names" in c]
        self.assertEqual(got_h, [(SESSION, CDIR)])

    def test_unmarked_bill_cannot_have_petition(self) -> None:
        d = real("議第56号.json")
        self.assertEqual(check(d, "議第56号.json"), [])
        d["shinsa"]["petition"] = copy.deepcopy(real()["shinsa"]["petition"])
        self.assertStops(check(d, "議第56号.json"), "shinsa.petition は、表で請願の審査の形（petition）がある議案だけ")

    def test_unmarked_bill_cannot_use_member_as_answer(self) -> None:
        # 印の無い議案では、委員の ◆ を答えにできない（これまでどおり ◎ だけ）
        d = real("議第56号.json")
        e = d["shinsa"]["exchanges"][0]
        e["answers"][0]["lines"] = [e["question_lines"][0]]
        self.assertStops(check(d, "議第56号.json"), "は範囲の中の ◎ の開始行ではありません")

    def test_marked_bill_needs_petition(self) -> None:
        d = real()
        del d["shinsa"]["petition"]
        self.assertStops(check(d), "表では請願の審査の議案なので、shinsa.petition")

    def test_introducer_answer_role(self) -> None:
        d = real()
        d["shinsa"]["exchanges"][0]["answers"][0]["role"] = "委員"
        self.assertStops(check(d), "role「委員」が見出しの役職")

    def test_non_introducer_member_not_answer(self) -> None:
        # 紹介議員でない委員の ◆（123行 益田委員）を答えにすると止まる
        d = real()
        d["shinsa"]["unmatched"] = [u for u in d["shinsa"]["unmatched"] if u["lines"] != [123]]
        d["shinsa"]["exchanges"][1]["answers"].append({"lines": [123], "role": "紹介議員（益田大輔委員）", "summary": "答えた。"})
        self.assertStops(check(d), "lines 123 は範囲の中の ◎ の開始行ではありません")

    def test_result_mark(self) -> None:
        d = real()
        d["shinsa"]["petition"]["result"] = "採択"
        self.assertStops(check(d), "shinsa.petition.result は表の「不採択」")
        self.assertIn("不採択", ct.PETITION_RESULTS)

    def test_close_line_text(self) -> None:
        d = real()
        d["shinsa"]["petition"]["close"]["text"] = "質疑を終わります。"
        self.assertStops(check(d), "shinsa.petition.close: text が 157 行")

    def test_opening_sentence(self) -> None:
        d = real()
        d["shinsa"]["petition"]["opening"][0]["text"] = "本件については、請願文書表のとおりです。"
        self.assertStops(check(d), "shinsa.petition.opening 109行: text がその行の中の文")

    def test_hearing_verbatim_fields(self) -> None:
        d = real()
        d["shinsa"]["petition"]["hearing"]["opening"][1]["text"] += "。"
        self.assertStops(check(d), "shinsa.petition.hearing.opening: text が 21 行と一字も同じではありません")
        d = real()
        d["shinsa"]["petition"]["hearing"]["closing"] = d["shinsa"]["petition"]["hearing"]["closing"][:1]
        self.assertStops(check(d), "shinsa.petition.hearing.closing の行は [85, 89]")

    def test_hearing_every_speech_once(self) -> None:
        d = real()
        hg = d["shinsa"]["petition"]["hearing"]["greetings"]
        d["shinsa"]["petition"]["hearing"]["greetings"] = [g for g in hg if g["lines"] != [87]]
        self.assertStops(check(d), "shinsa.petition.hearing: どこにも入っていない ◆・◎: [87]")

    def test_hearing_greetings(self) -> None:
        # 挨拶の欄（2026-12-18 第11段階）：問いでも答えでもない挨拶だけの発言を、数えずに受ける
        d = real()
        h = d["shinsa"]["petition"]["hearing"]
        self.assertEqual(sorted(g["lines"][0] for g in h["greetings"]), [47, 87])
        self.assertEqual(sorted(u["lines"][0] for u in h["unmatched"]), [75, 82])
        self.assertEqual(check(d), [])
        # 挨拶でない発言（75行）を挨拶の欄に入れると止まる
        d = real()
        h = d["shinsa"]["petition"]["hearing"]
        u75 = next(u for u in h["unmatched"] if u["lines"] == [75])
        h["unmatched"].remove(u75)
        h["greetings"].append({"lines": [75], "speaker": u75["speaker"]})
        self.assertStops(check(d), "shinsa.petition.hearing.greetings 75: 挨拶だけの発言")
        # speaker の違い、欄の形の違い
        d = real()
        d["shinsa"]["petition"]["hearing"]["greetings"][1]["speaker"] = "参考人"
        self.assertStops(check(d), "shinsa.petition.hearing.greetings 87: speaker は「請願者（参考人）」")
        d = real()
        d["shinsa"]["petition"]["hearing"]["greetings"][0]["reason"] = "お礼"
        self.assertStops(check(d), "shinsa.petition.hearing.greetings: lines（空でない）・speaker だけを持つ")
        d = real()
        del d["shinsa"]["petition"]["hearing"]["greetings"]
        self.assertStops(check(d), "shinsa.petition.hearing が持つのは")

    def test_hearing_witness_speaker(self) -> None:
        d = real()
        d["shinsa"]["petition"]["hearing"]["exchanges"][0]["answers"][0]["role"] = "参考人"
        self.assertStops(check(d), "答え1: role「参考人」が")
        d = real()
        d["shinsa"]["petition"]["hearing"]["explanation"]["speaker"] = "参考人"
        self.assertStops(check(d), "hearing.explanation.speaker は「請願者（参考人）」")

    def test_hearing_introducer_answer(self) -> None:
        # 参考人招致の回で紹介議員が答えた 65行（やり取り9）
        d = real()
        ex9 = d["shinsa"]["petition"]["hearing"]["exchanges"][8]
        self.assertEqual(ex9["answers"][0]["lines"], [65])
        self.assertEqual(ex9["answers"][0]["role"], ct.introducer_role("坂下美千代"))

    def test_ronten_more_statements(self) -> None:
        d = real()
        d["shinsa"]["petition"]["ronten_more_statements"].pop()
        self.assertStops(check(d), "shinsa.petition.ronten_more_statements: 範囲の ◆")

    @unittest.skipIf(RECORD_REDACTED, "公開用の写し（記録の氏名は●に置きかえ済み）の中では、本物の氏名の試験は流さない")
    def test_hidden_names_from_record(self) -> None:
        h = hidden()
        self.assertEqual(set(h), {"請願者", "医師", "病院長"})
        for ss in h.values():
            self.assertTrue(all(2 <= len(s) <= 4 for s in ss))

    @unittest.skipIf(RECORD_REDACTED, "公開用の写し（記録の氏名は●に置きかえ済み）の中では、本物の氏名の試験は流さない")
    def test_hidden_name_in_summary_stops(self) -> None:
        name = min(hidden()["請願者"], key=len)
        d = real()
        d["shinsa"]["petition"]["hearing"]["explanation"]["summary"] = name + "さんが説明した。"
        self.assertStops(check(d), "shinsa.petition.hearing.explanation.summary: 請願者の氏名")

    @unittest.skipIf(RECORD_REDACTED, "公開用の写し（記録の氏名は●に置きかえ済み）の中では、本物の氏名の試験は流さない")
    def test_hidden_name_in_notes_stops(self) -> None:
        for who in ("医師", "病院長"):
            name = min(hidden()[who], key=len)
            d = real()
            d["doubts"].append(f"{name}の話は入れない。")
            self.assertStops(check(d), f"doubts[{len(d['doubts']) - 1}]: {who}の氏名")
            d = real()
            d["shinsa"]["petition"]["hearing"]["unmatched"][1]["reason"] += name
            self.assertStops(check(d), f"petition.hearing.unmatched[1].reason: {who}の氏名")

    @unittest.skipIf(RECORD_REDACTED, "公開用の写し（記録の氏名は●に置きかえ済み）の中では、本物の氏名の試験は流さない")
    def test_hidden_name_in_verbatim_field_stops(self) -> None:
        # 字のままの欄に、氏名が出る行を入れると止まる（6月14日の22行・86行、6月6日の47行）
        d = real()
        lines = ct.load_lines(d["shinsa"]["petition"]["hearing"]["file"])
        d["shinsa"]["petition"]["hearing"]["closing"].insert(1, {"line": 86, "text": ct.line_body(lines[85])})
        self.assertStops(check(d), "shinsa.petition.hearing.closing[1].text: 請願者の氏名")
        d = real()
        r = ct.load_lines(d["ronten"]["file"])
        d["ronten"]["sources"].insert(2, {"line": 47, "text": ct.line_body(r[46])})
        self.assertStops(check(d), "ronten.sources[2].text: 請願者の氏名")

    @unittest.skipIf(RECORD_REDACTED, "公開用の写し（記録の氏名は●に置きかえ済み）の中では、本物の氏名の試験は流さない")
    def test_hidden_name_in_other_draft_of_committee_stops(self) -> None:
        # 同じ委員会のほかの下書き（議第56号）にも、氏名の確かめがかかる
        name = min(hidden()["医師"], key=len)
        d = real("議第56号.json")
        d["doubts"].append(name)
        self.assertStops(check(d, "議第56号.json"), "医師の氏名")

    def test_hidden_spot_shift_stops(self) -> None:
        c, _ = table()
        saved = copy.deepcopy(c["hidden_names"])
        try:
            c["hidden_names"]["spots"][0]["at"] -= 2
            self.assertStops(check(real()), "表の hidden_names")
        finally:
            c["hidden_names"] = saved

    @unittest.skipIf(RECORD_REDACTED, "公開用の写し（記録の氏名は●に置きかえ済み）の中では、本物の氏名の試験は流さない")
    def test_error_messages_have_no_hidden_name(self) -> None:
        name = min(hidden()["請願者"], key=len)
        d = real()
        d["doubts"].append(name)
        errs = [e for e in check(d) if "の氏名" in e]
        self.assertTrue(errs)
        self.assertFalse(any(name in e for e in errs))

    def test_merge_carries_petition(self) -> None:
        # 2026-12-18（令和5年 第11段階）から、merge は shinsa.petition を下書きのまま運ぶ（変換と照合が使う）。
        # 委員長の問い（表の chair_question_lines）の問いには chair_question の印を付ける
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "m.json"
            with contextlib.redirect_stdout(io.StringIO()):
                ct.cmd_merge(SESSION, out)
            m = json.loads(out.read_text(encoding="utf-8"))
        r = next(x for x in m["reviews"] if x["bill_numbers"] == ["請願第1号"])
        self.assertEqual(r["shinsa"]["petition"], real()["shinsa"]["petition"])
        marked = [
            (x["bill_numbers"], e["question_lines"])
            for x in m["reviews"]
            for e in x["shinsa"]["exchanges"]
            if e.get("chair_question")
        ]
        self.assertEqual(marked, [(["議第55号"], [262])])
        h = hidden()
        text = json.dumps(r, ensure_ascii=False)
        self.assertFalse(any(s in text for ss in h.values() for s in ss))


if __name__ == "__main__":
    unittest.main()
