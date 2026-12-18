#!/usr/bin/env python3
"""
会議録（会議録検索システムの文字版）を、発言ごとに切り分ける。

使い方（リポジトリ直下で）:
    python takayama/scripts/split_kaigiroku.py

入力: takayama/sources/kaigiroku/2026-02-26_dai1gou.txt ほか（3月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2026-05-11_dai1gou.txt（5月臨時会の第1号）、
      takayama/sources/kaigiroku/2026-06-01_dai1gou.txt ほか（6月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2026-09-07_dai1gou.txt ほか（9月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2025-01-16_dai1gou.txt（令和7年1月臨時会の第1号）、
      takayama/sources/kaigiroku/2025-02-26_dai1gou.txt ほか（令和7年3月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2025-05-12_dai1gou.txt（令和7年5月臨時会の第1号）、
      takayama/sources/kaigiroku/2025-06-02_dai1gou.txt ほか（令和7年6月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2025-09-01_dai1gou.txt ほか（令和7年9月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2025-12-01_dai1gou.txt ほか（令和7年12月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2024-12-02_dai1gou.txt ほか（令和6年12月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2024-09-02_dai1gou.txt ほか（令和6年9月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2024-05-30_dai1gou.txt ほか（令和6年6月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2024-05-13_dai1gou.txt（令和6年5月臨時会の第1号）、
      takayama/sources/kaigiroku/2024-03-01_dai1gou.txt ほか（令和6年3月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2023-12-01_dai1gou.txt ほか（令和5年12月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2023-09-01_dai1gou.txt ほか（令和5年9月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2023-06-01_dai1gou.txt ほか（令和5年6月定例会の第1〜5号）、
      takayama/sources/kaigiroku/2023-05-11_dai1gou.txt（令和5年5月臨時会の第1号）
出力: takayama/sources/kaigiroku/split/<同じ名前>.speeches.json

切り分けの決まり:
- 行の頭が「○」（議長・副議長）、「◆」（議員）、「◎」（答弁する側）の行から、新しい発言が始まる。
  頭の「記号＋役職（氏名君）」のあとに全角の空白が1つあり、そのあとが発言の文
- 発言の続きの行は、全角の空白1つで始まる行
- 発言の途中の〔実物を示す〕〔パネルを示す〕と、そのすぐあとの行（行頭に空白が無くても）は、発言の一部
- それ以外の行（〔…登壇〕、時刻・休憩、区切り線、△日程、出席者の一覧、空行など）は発言ではない（kind: "other"）
- 日程（△日程第N …）ごとに区切る。日程の名前に「一般質問」を含む区間では、
  直前に発言した議員（◆）を questioner として、そのあとの答弁（◎）と議長（○）に付ける

切り分けたもの（発言も、発言でない行のかたまりも）を順に改行（CRLF）でつなぐと、
もとのファイルと一字も違わないことを確かめる（違えば終了コード 1）。

行番号は 1 から数える（CRLF を1つの改行として数える）。標準ライブラリだけで動く。
"""

from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "takayama" / "sources" / "kaigiroku"
OUT_DIR = SRC_DIR / "split"
FILES = [
    # 令和8年第2回定例会（3月）
    "2026-02-26_dai1gou.txt",
    "2026-03-05_dai2gou.txt",
    "2026-03-06_dai3gou.txt",
    "2026-03-09_dai4gou.txt",
    "2026-03-23_dai5gou.txt",
    # 令和8年第3回臨時会（5月）
    "2026-05-11_dai1gou.txt",
    # 令和8年第4回定例会（6月）
    "2026-06-01_dai1gou.txt",
    "2026-06-08_dai2gou.txt",
    "2026-06-11_dai3gou.txt",
    "2026-06-12_dai4gou.txt",
    "2026-06-23_dai5gou.txt",
    # 令和8年第5回定例会（9月）
    "2026-09-07_dai1gou.txt",
    "2026-09-14_dai2gou.txt",
    "2026-09-15_dai3gou.txt",
    "2026-09-16_dai4gou.txt",
    "2026-10-02_dai5gou.txt",
    # 令和7年第1回臨時会（1月）
    "2025-01-16_dai1gou.txt",
    # 令和7年第2回定例会（3月）
    "2025-02-26_dai1gou.txt",
    "2025-03-05_dai2gou.txt",
    "2025-03-06_dai3gou.txt",
    "2025-03-07_dai4gou.txt",
    "2025-03-21_dai5gou.txt",
    # 令和7年第3回臨時会（5月）
    "2025-05-12_dai1gou.txt",
    # 令和7年第4回定例会（6月）
    "2025-06-02_dai1gou.txt",
    "2025-06-09_dai2gou.txt",
    "2025-06-10_dai3gou.txt",
    "2025-06-11_dai4gou.txt",
    "2025-06-20_dai5gou.txt",
    # 令和7年第5回定例会（9月）
    "2025-09-01_dai1gou.txt",
    "2025-09-08_dai2gou.txt",
    "2025-09-09_dai3gou.txt",
    "2025-09-10_dai4gou.txt",
    "2025-09-25_dai5gou.txt",
    # 令和7年第6回定例会（12月）
    "2025-12-01_dai1gou.txt",
    "2025-12-08_dai2gou.txt",
    "2025-12-09_dai3gou.txt",
    "2025-12-10_dai4gou.txt",
    "2025-12-19_dai5gou.txt",
    # 令和6年第5回定例会（12月）
    "2024-12-02_dai1gou.txt",
    "2024-12-09_dai2gou.txt",
    "2024-12-10_dai3gou.txt",
    "2024-12-11_dai4gou.txt",
    "2024-12-20_dai5gou.txt",
    # 令和6年第4回定例会（9月）
    "2024-09-02_dai1gou.txt",
    "2024-09-09_dai2gou.txt",
    "2024-09-10_dai3gou.txt",
    "2024-09-11_dai4gou.txt",
    "2024-09-26_dai5gou.txt",
    # 令和6年第3回定例会（6月）
    "2024-05-30_dai1gou.txt",
    "2024-06-06_dai2gou.txt",
    "2024-06-07_dai3gou.txt",
    "2024-06-10_dai4gou.txt",
    "2024-06-20_dai5gou.txt",
    # 令和6年第2回臨時会（5月）
    "2024-05-13_dai1gou.txt",
    # 令和6年第1回定例会（3月）
    "2024-03-01_dai1gou.txt",
    "2024-03-08_dai2gou.txt",
    "2024-03-11_dai3gou.txt",
    "2024-03-12_dai4gou.txt",
    "2024-03-26_dai5gou.txt",
    # 令和5年第5回定例会（12月）
    "2023-12-01_dai1gou.txt",
    "2023-12-08_dai2gou.txt",
    "2023-12-11_dai3gou.txt",
    "2023-12-12_dai4gou.txt",
    "2023-12-21_dai5gou.txt",
    # 令和5年第4回定例会（9月）
    "2023-09-01_dai1gou.txt",
    "2023-09-08_dai2gou.txt",
    "2023-09-11_dai3gou.txt",
    "2023-09-12_dai4gou.txt",
    "2023-09-26_dai5gou.txt",
    # 令和5年第3回定例会（6月）
    "2023-06-01_dai1gou.txt",
    "2023-06-08_dai2gou.txt",
    "2023-06-09_dai3gou.txt",
    "2023-06-12_dai4gou.txt",
    "2023-06-22_dai5gou.txt",
    # 令和5年第2回臨時会（5月）
    "2023-05-11_dai1gou.txt",
]

SPEECH_RE = re.compile(r"^([○◆◎])(.+?)（(.+?)君）　")
CONT_RE = re.compile(r"^　(?!　)\S")
# 発言の途中に入る動作の注記（〔実物を示す〕〔パネルを示す〕）。発言の一部として扱う
INLINE_STAGE_RE = re.compile(r"^　+〔[^〕]*示す〕$")
# 注記のすぐあとの、行頭に空白の無い発言の続き（例：「これはクスノキですけれども、…」）
BARE_CONT_RE = re.compile(r"^[^　○◆◎△＝―\s]")
SECTION_RE = re.compile(r"^△(.+)$")
SEAT_RE = re.compile(r"^([０-９]+)番$")


def fail(msg: str) -> None:
    print(f"エラー: {msg}", file=sys.stderr)
    sys.exit(1)


def split_file(name: str) -> dict:
    raw = (SRC_DIR / name).read_bytes().decode("utf-8")
    lines = raw.split("\r\n")
    segments: list[dict] = []
    section = None
    questioner = None

    def push_other(i: int) -> None:
        if segments and segments[-1]["kind"] == "other" and segments[-1]["end_line"] == i:
            segments[-1]["end_line"] = i + 1
            segments[-1]["lines"].append(lines[i])
        else:
            segments.append({"kind": "other", "start_line": i + 1, "end_line": i + 1, "lines": [lines[i]], "section": section})

    i = 0
    while i < len(lines):
        line = lines[i]
        sec = SECTION_RE.match(line)
        if sec:
            section = sec.group(1)
            questioner = None
            push_other(i)
            i += 1
            continue
        m = SPEECH_RE.match(line)
        if m:
            marker, role, person = m.group(1), m.group(2), m.group(3)
            start = i
            i += 1
            while i < len(lines):
                if SPEECH_RE.match(lines[i]):
                    break
                if CONT_RE.match(lines[i]):
                    i += 1
                    continue
                if INLINE_STAGE_RE.match(lines[i]) and i + 1 < len(lines) and (
                    CONT_RE.match(lines[i + 1]) or BARE_CONT_RE.match(lines[i + 1])
                ):
                    i += 2  # 注記と、そのあとの1行
                    continue
                break
            seat = None
            if marker == "◆":
                sm = SEAT_RE.match(role)
                seat = sm.group(1) if sm else None
            in_gq = bool(section and "一般質問" in section)
            if in_gq and marker == "◆":
                questioner = person
            segments.append(
                {
                    "kind": "speech",
                    "marker": marker,
                    "type": {"○": "chair", "◆": "member", "◎": "answer"}[marker],
                    "role": role if marker != "◆" else "議員",
                    "seat": seat,
                    "speaker": person,
                    "start_line": start + 1,
                    "end_line": i,
                    "section": section,
                    "questioner": questioner if in_gq else None,
                    "lines": lines[start:i],
                }
            )
            continue
        push_other(i)
        i += 1

    # 一字も違わないことの確認
    rebuilt = "\r\n".join(l for s in segments for l in s["lines"])
    if rebuilt != raw:
        fail(f"{name}: つなぎ直した文字がもとのファイルと違います")
    covered = [n for s in segments for n in range(s["start_line"], s["end_line"] + 1)]
    if covered != list(range(1, len(lines) + 1)):
        fail(f"{name}: 行番号に抜けか重なりがあります")

    for s in segments:
        s["text"] = "\r\n".join(s.pop("lines"))
    return {"file": f"takayama/sources/kaigiroku/{name}", "line_count": len(lines), "segments": segments}


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    per_member = collections.OrderedDict()
    roles = collections.Counter()
    for name in FILES:
        data = split_file(name)
        out = OUT_DIR / name.replace(".txt", ".speeches.json")
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        speeches = [s for s in data["segments"] if s["kind"] == "speech"]
        print(f"{name}: {data['line_count']} 行 / 発言 {len(speeches)}（○{sum(s['marker']=='○' for s in speeches)} ◆{sum(s['marker']=='◆' for s in speeches)} ◎{sum(s['marker']=='◎' for s in speeches)}）/ つなぎ直し一致")
        for s in speeches:
            if not s["questioner"]:
                continue
            key = (name[:10], s["questioner"])
            per_member.setdefault(key, collections.Counter())
            if s["marker"] == "◆":
                per_member[key]["question"] += 1
            elif s["marker"] == "◎":
                per_member[key]["answer"] += 1
                roles[s["role"]] += 1
    print("\n一般質問の議員ごと（日付 議員: 質問の発言 / 答弁の発言）")
    for (day, who), c in per_member.items():
        print(f"  {day} {who}: 質問 {c['question']} / 答弁 {c['answer']}")
    print("\n答弁した人の役職と回数")
    for role, n in roles.most_common():
        print(f"  {role}: {n}")


if __name__ == "__main__":
    main()
