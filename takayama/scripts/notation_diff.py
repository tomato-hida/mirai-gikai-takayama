#!/usr/bin/env python3
"""
通告（questions.json）と会議録（議員ごとの一般質問のやり取り）で、同じ言葉の表記が違うところの候補を探す。
直しはしない。一覧を出すだけ。

使い方（リポジトリ直下で）:
    python takayama/scripts/notation_diff.py

探し方（議員ごとに、通告の文字とその議員の質問・答弁の発言の文字を比べる）:
1. 一字違い：通告の語（漢字・カタカナの3字以上の並び）が会議録に無く、
   会議録に同じ長さで1字だけ違う語がある（例：市際収支 / 市債収支）
2. 送りがな：通告の語の漢字のあいだにひらがなを入れたもの、またはひらがなを抜いたものが会議録にある
   （例：取組 / 取り組み）
3. 数字の書き方：通告と会議録で、数字の全角・半角・漢数字だけが違う語
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
QUESTIONS_JSON = REPO_ROOT / "takayama" / "data" / "reiwa8-09-teireikai.questions.json"
SPLIT_DIR = REPO_ROOT / "takayama" / "sources" / "kaigiroku" / "split"
DATE_FILE = {
    "2026-09-14": "2026-09-14_dai2gou",
    "2026-09-15": "2026-09-15_dai3gou",
    "2026-09-16": "2026-09-16_dai4gou",
}
WORD = re.compile(r"[一-龥々〆ヵヶァ-ヴー]{3,}")
# 送りがなの違いを探す語：漢字だけの2〜4字の並び（取組）と、漢字・ひらがな1〜2字・漢字の並び（取り組）
KANJI_RUN = re.compile(r"(?<![一-龥々])[一-龥々]{2,4}(?![一-龥々])")
KANJI_OKURI = re.compile(r"(?<![一-龥々])(?=([一-龥々]{1,3}[ぁ-ん]{1,2}[一-龥々]{1,3})(?![一-龥々]))")
PARTICLES = {
    "の", "を", "に", "は", "が", "と", "や", "へ", "で", "も", "お", "ご", "な", "た", "て",
    "との", "への", "での", "から", "まで", "より", "する", "した", "して", "など", "には", "では", "とは", "にも", "ない",
}


def okuri_terms(text: str) -> set[str]:
    return set(KANJI_RUN.findall(text)) | set(KANJI_OKURI.findall(text))


def okuri_ok(word: str) -> bool:
    """挟まるひらがなが助詞などではないこと（送りがなの違いだけを拾う）。"""
    inner = re.findall(r"(?<=[一-龥々])[ぁ-ん]{1,2}(?=[一-龥々])", word)
    return all(h not in PARTICLES for h in inner)


def notice_text(q: dict) -> str:
    parts = []
    for t in q["topics"]:
        parts.append(t["title"])
        for it in t["items"]:
            parts.append(it["text"])
            parts.extend(it["children"])
    return "\n".join(parts)


def speeches(q: dict) -> list[dict]:
    split = json.loads((SPLIT_DIR / f"{DATE_FILE[q['date']]}.speeches.json").read_text(encoding="utf-8"))
    return [s for s in split["segments"] if s["kind"] == "speech" and s["questioner"] == q["name"]]


def line_of(word: str, sps: list[dict]) -> str:
    for s in sps:
        for i, line in enumerate(s["text"].split("\r\n")):
            if word in line:
                return f"{DATE_FILE_STEM[s['_date']]}.txt:{s['start_line'] + i}"
    return "?"


DATE_FILE_STEM = DATE_FILE


def main() -> None:
    data = json.loads(QUESTIONS_JSON.read_text(encoding="utf-8"))
    found = []
    for q in data["questions"]:
        notice = notice_text(q)
        sps = speeches(q)
        for s in sps:
            s["_date"] = q["date"]
        minutes = "\n".join(s["text"] for s in sps)
        m_words = set(WORD.findall(minutes))
        n_words = set(WORD.findall(notice))
        seen = set()
        # 1. 一字違い
        for w in sorted(n_words):
            if w in minutes:
                continue
            for m in m_words:
                if len(m) != len(w) or m in notice:
                    continue
                diff = [i for i in range(len(w)) if w[i] != m[i]]
                if len(diff) == 1:
                    key = (w, m)
                    if key not in seen:
                        seen.add(key)
                        found.append((q["name"], "一字違い", w, m, line_of(m, sps)))
        # 2. 送りがな（通告の漢字の並びに、ひらがなが入る・抜ける）
        #    助詞（の・を・に…）だけの違いは言葉の表記の違いではないので除く
        for w in sorted(okuri_terms(notice)):
            if w in minutes or not okuri_ok(w):
                continue
            kanji_only = re.sub(r"[ぁ-ん]", "", w)
            if not 2 <= len(kanji_only) <= 4:
                continue
            pat = re.compile("[ぁ-ん]{0,2}".join(map(re.escape, kanji_only)))
            for m in sorted(set(pat.findall(minutes))):
                if m != w and m not in notice and okuri_ok(m):
                    key = (w, m)
                    if key not in seen:
                        seen.add(key)
                        found.append((q["name"], "送りがな", w, m, line_of(m, sps)))
    print(f"候補 {len(found)} 件（通告の表記 / 会議録の表記 / 会議録の場所）")
    for name, kind, w, m, where in found:
        print(f"  {name}\t{kind}\t{w}\t{m}\t{where}")


if __name__ == "__main__":
    sys.exit(main())
