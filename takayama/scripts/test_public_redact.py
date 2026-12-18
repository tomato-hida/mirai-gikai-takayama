"""public_redact.py（公開用の写しで、記録の原文の市の外の個人の氏名を「●」に置きかえる）の試験。

氏名は作りものの字で試す（本物の氏名は、ここにも書かない）。本物の記録での試験は、作業用（原文のまま）の中でだけ流し、
公開用の写し（置きかえ済み）の中では飛ばす。

  python -m unittest takayama/scripts/test_public_redact.py
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import committee_tool as ct  # noqa: E402
import public_redact as pr  # noqa: E402

# 公開用の写し（記録の氏名は●に置きかえ済み。public_redact.py）の中で流しているか。そこでは本物の氏名の試験を飛ばす
RECORD_REDACTED = not ct.hidden_names(ct.SESSIONS["reiwa5-06-teireikai"]["fukushi-bunkyou"])[0]
ct.HIDDEN_REDACTED.clear()

REPO = Path(__file__).resolve().parents[2]

# 作りものの氏名：氏「甲乙」、名「丙」。医師の氏「丁戊」
FORMS = {"甲乙丙": "請願者", "甲乙": "請願者", "甲乙　丙": "請願者", "丁戊": "医師"}

TXT = "\r\n".join([
    "　委員長　　　　　　　　　　甲乙　丙君",
    "◎甲乙参考人　私は甲乙丙と申します。丁戊氏と話した。",
    "◆議員　ありがとうございました。",
    "",
]).encode("utf-8")
TXT_TABLE = {"a.txt": {1: 1, 2: 3}}


def is_redacted_copy() -> bool:
    """公開用の写し（置きかえ済み）の中で流しているか。"""
    try:
        pr.name_forms()
    except SystemExit:
        return True
    return False


class RedactTest(unittest.TestCase):
    def test_same_size_lines_crlf(self) -> None:
        new, n_lines, n_hits, errs = pr.redact("a.txt", TXT, FORMS, TXT_TABLE)
        self.assertEqual(errs, [])
        self.assertEqual((n_lines, n_hits), (2, 4))
        self.assertEqual(len(new), len(TXT))
        self.assertEqual(new.count(b"\r\n"), TXT.count(b"\r\n"))
        lines = new.decode("utf-8").split("\r\n")
        self.assertEqual(lines[0], "　委員長　　　　　　　　　　●●　●君")  # 間の全角の空白は残す
        self.assertEqual(lines[1], "◎●●参考人　私は●●●と申します。●●氏と話した。")
        self.assertEqual(lines[2], "◆議員　ありがとうございました。")
        # 行の中の字の位置も変わらない
        for a, b in zip(TXT.decode("utf-8").split("\r\n"), lines):
            self.assertEqual(len(a), len(b))
        self.assertEqual(pr.remaining(new, FORMS), {})

    def test_json_stays_json(self) -> None:
        d = {"roster": [{"name": "甲乙　丙"}], "segments": [{"heading": "甲乙参考人", "text": "◎甲乙参考人　甲乙丙です。\r\n　丁戊先生"}]}
        raw = (json.dumps(d, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
        table = {"b.json": {i: n for i, ln in enumerate(raw.decode("utf-8").split("\n"), 1)
                            if (n := sum(ln.count(w) for w in ["甲乙　丙", "甲乙参考人", "甲乙丙", "丁戊"]))}}
        new, _l, n_hits, errs = pr.redact("b.json", raw, FORMS, table)
        self.assertEqual(errs, [])
        self.assertEqual(n_hits, 5)
        got = json.loads(new.decode("utf-8"))
        self.assertEqual(got["roster"][0]["name"], "●●　●")
        self.assertEqual(got["segments"][0]["heading"], "●●参考人")
        self.assertEqual(got["segments"][0]["text"], "◎●●参考人　●●●です。\r\n　●●先生")
        self.assertEqual(len(new), len(raw))

    def test_name_outside_table_stops(self) -> None:
        _new, _l, _h, errs = pr.redact("a.txt", TXT, FORMS, {"a.txt": {2: 3}})
        self.assertTrue(any("1行" in e and "表では 0" in e for e in errs), errs)
        self.assertTrue(any("残っています" in e for e in errs), errs)

    def test_count_differs_stops(self) -> None:
        _new, _l, _h, errs = pr.redact("a.txt", TXT, FORMS, {"a.txt": {1: 1, 2: 2}})
        self.assertTrue(any("2行" in e for e in errs), errs)

    def test_table_line_outside_file_stops(self) -> None:
        _new, _l, _h, errs = pr.redact("a.txt", TXT, FORMS, {"a.txt": {1: 1, 2: 3, 99: 1}})
        self.assertTrue(any("ファイルの外" in e for e in errs), errs)

    def test_errors_have_no_names(self) -> None:
        _new, _l, _h, errs = pr.redact("a.txt", TXT, FORMS, {"a.txt": {}})
        for e in errs:
            for w in FORMS:
                self.assertNotIn(w, e)

    @unittest.skipIf(RECORD_REDACTED, "公開用の写し（記録の氏名は●に置きかえ済み）の中では、本物の氏名の試験は流さない")
    def test_hidden_names_skips_redacted_copy(self) -> None:
        """committee_tool の hidden_names は、取り出した字が「●」だけなら飛ばす（公開用の写し）。一部だけなら誤り"""
        c = ct.SESSIONS["reiwa5-06-teireikai"]["fukushi-bunkyou"]
        spots = c["hidden_names"]["spots"]
        saved = (ct.load_lines, ct.load_split)

        def masked_lines(name: str, partial: bool = False) -> list[str]:
            rows = saved[0](name)
            for k, sp in enumerate(s for s in spots if s["file"] == name):
                if partial and k == 0:
                    continue
                ln = rows[sp["line"] - 1]
                rows[sp["line"] - 1] = ln[:sp["at"]] + "●" * sp["len"] + ln[sp["at"] + sp["len"]:]
            return rows

        try:
            ct.load_split = lambda name: {"roster": [{"group": "参考人", "name": "●●　●"}]}
            ct.load_lines = masked_lines
            ct.HIDDEN_REDACTED.clear()
            self.assertEqual(ct.hidden_names(c), ({}, []))
            self.assertIn("飛ばした", ct.hidden_redacted_note())
            # 一部だけ「●」なら誤り
            ct.HIDDEN_REDACTED.clear()
            ct.load_lines = lambda name: masked_lines(name, partial=True)
            _got, errs = ct.hidden_names(c)
            self.assertTrue(any("一部だけ" in e for e in errs), errs)
            self.assertEqual(ct.hidden_redacted_note(), "")
        finally:
            ct.load_lines, ct.load_split = saved
            ct.HIDDEN_REDACTED.clear()


@unittest.skipIf(is_redacted_copy(), "公開用の写し（置きかえ済み）の中では、本物の記録での試験は流さない")
class RealRecordTest(unittest.TestCase):
    def test_real_files_match_table(self) -> None:
        forms = pr.name_forms()
        total = 0
        for path, lines in pr.REDACT.items():
            data = (REPO / path).read_bytes()
            new, n_lines, n_hits, errs = pr.redact(path, data, forms)
            self.assertEqual(errs, [], path)
            self.assertEqual((n_lines, n_hits), (len(lines), sum(lines.values())), path)
            self.assertEqual(len(new), len(data))
            self.assertEqual(new.count(b"\n"), data.count(b"\n"))
            self.assertEqual(new.count(b"\r\n"), data.count(b"\r\n"))
            self.assertEqual(pr.remaining(new, forms), {})
            if path.endswith(".txt"):
                total += n_hits
        self.assertEqual(total, 34)  # txt の4つで34か所（第11段階の H の見立てと同じ）

    def test_only_eight_files(self) -> None:
        self.assertEqual(len(pr.REDACT), 8)
        self.assertTrue(all(p.startswith("takayama/sources/") and "2023-06-" in p for p in pr.REDACT))


if __name__ == "__main__":
    unittest.main()
