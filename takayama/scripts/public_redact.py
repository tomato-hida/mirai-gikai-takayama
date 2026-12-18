"""
公開用の写しで、記録の原文の中の、市の外の個人（請願者・参考人など）の氏名を「●」に置きかえる（2026-12-18、令和5年 第12段階）。

作業用（非公開）のリポジトリは原文のまま。公開用へ写すとき（export_public.py・sync_public.py）だけ、
下の表 REDACT のファイルの、表が指す行の、氏名の字を、同じ字数の「●」に置きかえる。

- 氏名そのものは、ここにもテストにも README にも書かない。committee_tool.py の表の hidden_names（記録の位置）から、
  作業用の原文を読んで、実行時に取り出す（氏名・空白なしの氏名・氏、と名簿の「氏　名」の形）。
- 置きかえは、氏名の字ごとに「●」1字。間の全角の空白は残す。行の数・行の番号・行の中の字の位置・バイトの数は変わらない
  （漢字も「●」も UTF-8 で3バイト）。txt の CRLF も JSON の形もそのまま（「●」はエスケープの要らない字）。
- 表は、ファイルごとに {行の番号: その行で置きかえる回数}。行の番号は、ファイルを改行（LF）で分けた番号（txt は記録の行の番号と同じ。
  JSON は、書き出した JSON のファイルの行）。当たった所は、1つずつ記録を読んで、その人を指していることを確かめてから表に入れた
  （令和5年6月：txt の34回は、どれも「様・さん・氏・先生・ドクター・病院長」が続くか、「◎…参考人」の見出しか、出席者の欄。
  議員・職員・地名・ほかの語の一部は0）。字の一致だけでは置きかえない。表の外の行に氏名の字があれば止まる。
- 置きかえたあと、そのファイルの中に、取り出した氏名の字が1つでも残っていれば止まる。

使い方（ほかの道具から）：
  forms = name_forms()                  # 作業用の原文から取り出す {字: 誰}
  new, n_lines, n_hits, errs = redact(path, data, forms)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent

MARK = "●"

# 置きかえる表（会期・委員会の表の hidden_names から氏名を取り出す）
NAME_SOURCE = ("reiwa5-06-teireikai", "fukushi-bunkyou")

# ファイル: {行の番号: その行で置きかえる回数}
REDACT: dict[str, dict[int, int]] = {
    "takayama/sources/iinkai/2023-06-06_fukushi-bunkyou_ronten.txt": {47: 1},
    "takayama/sources/iinkai/2023-06-14_fukushi-bunkyou_sankounin.txt": {14: 1, 22: 1, 23: 1, 26: 2, 29: 1, 38: 1, 40: 1, 41: 2, 45: 1, 50: 1, 54: 1, 55: 1, 56: 1, 58: 1, 61: 1, 68: 1, 70: 1, 72: 1, 74: 1, 75: 2, 77: 1, 80: 1, 86: 1, 87: 1},
    "takayama/sources/iinkai/2023-06-16_fukushi-bunkyou_shinsa.txt": {109: 1, 111: 1, 139: 2, 150: 1},
    "takayama/sources/kaigiroku/2023-06-22_dai5gou.txt": {200: 1},
    "takayama/sources/iinkai/split/2023-06-06_fukushi-bunkyou_ronten.speeches.json": {174: 1},
    "takayama/sources/iinkai/split/2023-06-14_fukushi-bunkyou_sankounin.speeches.json": {57: 1, 78: 1, 90: 2, 96: 1, 98: 1, 102: 3, 132: 1, 134: 1, 138: 1, 156: 1, 158: 1, 162: 3, 180: 1, 182: 1, 186: 1, 216: 1, 218: 1, 222: 1, 240: 1, 242: 1, 246: 1, 258: 1, 264: 1, 266: 1, 270: 1, 288: 1, 290: 1, 294: 1, 312: 1, 314: 1, 318: 1, 360: 1, 362: 1, 366: 1, 384: 1, 386: 1, 390: 1, 408: 1, 410: 1, 414: 1, 432: 1, 434: 1, 438: 1, 450: 2, 468: 1, 470: 1, 474: 1, 492: 1, 494: 1, 498: 1, 540: 1, 546: 1, 548: 1, 552: 1},
    "takayama/sources/iinkai/split/2023-06-16_fukushi-bunkyou_shinsa.speeches.json": {714: 1, 726: 1, 882: 2, 942: 1},
    "takayama/sources/kaigiroku/split/2023-06-22_dai5gou.speeches.json": {269: 1},
}


def _ct():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    import committee_tool as ct  # noqa: E402

    return ct


def name_forms() -> dict[str, str]:
    """作業用の原文から、置きかえる字を取り出す。返すのは {字: 誰}（氏名・空白なしの氏名・氏・名簿の「氏　名」）。
    字が取り出せない（表の誤り、または、もう置きかえた写しの中で流した）ときは止める。"""
    ct = _ct()
    c = ct.SESSIONS[NAME_SOURCE[0]][NAME_SOURCE[1]]
    got, errs = ct.hidden_names(c)
    if errs:
        raise SystemExit("氏名の置きかえ: 表の hidden_names に誤りがあります: " + " / ".join(errs))
    if not got:
        raise SystemExit("氏名の置きかえ: 氏名の字が取り出せません（置きかえた写しの中では流せません）")
    forms: dict[str, str] = {}
    for who, ws in got.items():
        for w in ws:
            forms[w] = who
    for r in c["hidden_names"].get("roster") or []:
        for p in ct.load_split(r["file"])["roster"]:
            if p["group"] == r["group"]:
                forms[p["name"]] = r["who"]
    for w in forms:
        if MARK in w or len(w.replace("　", "")) < 2:
            raise SystemExit("氏名の置きかえ: 取り出した字の形が違います")
    return forms


def _pattern(forms: dict[str, str]) -> re.Pattern[str]:
    return re.compile("|".join(re.escape(w) for w in sorted(forms, key=len, reverse=True)))


def _mask(s: str) -> str:
    return "".join("　" if ch == "　" else MARK for ch in s)


def redact(path: str, data: bytes, forms: dict[str, str], table: dict[str, dict[int, int]] | None = None) -> tuple[bytes, int, int, list[str]]:
    """1つのファイルの中身を置きかえる。返すのは（置きかえた中身、置きかえた行の数、回数、誤り）。誤りの文に氏名は入れない。"""
    table = REDACT if table is None else table
    lines_want = table[path]
    errs: list[str] = []
    text = data.decode("utf-8")
    rx = _pattern(forms)
    lines = text.split("\n")
    n_lines = n_hits = 0
    for i, ln in enumerate(lines, 1):
        ms = list(rx.finditer(ln))
        want = lines_want.get(i, 0)
        if len(ms) != want:
            errs.append(f"{path} {i}行: 氏名の字が {len(ms)} か所（表では {want} か所）")
            continue
        if ms:
            lines[i - 1] = rx.sub(lambda m: _mask(m.group()), ln)
            n_lines += 1
            n_hits += len(ms)
    for i in lines_want:
        if i > len(lines):
            errs.append(f"{path} {i}行: 表の行がファイルの外です")
    new = "\n".join(lines).encode("utf-8")
    if len(new) != len(data):
        errs.append(f"{path}: 置きかえでバイトの数が変わりました")
    left = remaining(new, forms)
    if left:
        errs.append(f"{path}: 置きかえたあとに氏名の字が {sum(left.values())} か所残っています")
    if path.endswith(".json"):
        try:
            json.loads(new.decode("utf-8"))
        except ValueError as e:
            errs.append(f"{path}: 置きかえたあと JSON として読めません（{e.__class__.__name__}）")
    return new, n_lines, n_hits, errs


def remaining(data: bytes, forms: dict[str, str]) -> dict[str, int]:
    """中身に残っている氏名の字の数を、誰ごとに返す（氏名は返さない）。"""
    out: dict[str, int] = {}
    for m in _pattern(forms).finditer(data.decode("utf-8", "replace")):
        who = forms[m.group()]
        out[who] = out.get(who, 0) + 1
    return out
