#!/usr/bin/env python3
"""
委員会の記録（会議録検索システムの文字版）を、発言ごとに切り分ける。

使い方（リポジトリ直下で）:
    python takayama/scripts/split_iinkai.py

入力: takayama/sources/iinkai/<日付>_<委員会>_<種類>.txt（FILES に並べたもの）
出力: takayama/sources/iinkai/split/<同じ名前>.speeches.json

本会議の切り分け（split_kaigiroku.py）と違う所:
- 発言の見出しに「（氏名君）」が無い。委員は「西本泰輝委員長」「水野千惠子委員」（氏名＋役職）、
  理事者は「都竹指令課長」「森本総務課職員」（氏＋役職）の形
- 冒頭の出席者の一覧（出席議員・理事者・事務局）から、見出しを「氏名」と「役職」に分ける。
  見出しが一覧のどれにも当たらない、または2人以上に当たるときは止まる
- 一覧の「（議長）」「（副議長）」は、その人だけに付く注記（note）。役職は前の行の「委員」のまま
- 事務局の人は、見出しが「氏＋議会事務局長」、一覧が「局長」。役職は「議会事務局長」とする（記号は ◎）。
  次長は、見出しが「氏＋議会事務局次長」、一覧が「次長」。役職は「議会事務局次長」とする（6月の記録から）
- 兼務の役職（「清見支所次長兼地域振興課長事務取扱」）は、見出しが「兼」の前だけのことがある。役職は見出しの側（「清見支所次長」）。全部の役職で当たらないときだけ見る
- △日程の行は無い。議案の範囲は委員会の道具（committee_tool.py）の側で行番号で持つ

同じ所:
- 行の頭が「○」（委員長・副委員長）、「◆」（委員）、「◎」（理事者）の行から新しい発言が始まり、
  見出しのあとに全角の空白が1つある。続きの行は全角の空白1つで始まる行
- それ以外の行（時刻・休憩、〔「異議なし」と呼ぶ者あり〕、出席者の一覧、空行など）は発言ではない（kind: "other"）
- 切り分けたものを順に改行（CRLF）でつなぐと、もとのファイルと一字も違わないことを確かめる（違えば終了コード 1）

例外（CONTINUATION_LINES）:
- 行の頭に全角の空白が無いが、前の発言の続きである行を、記録のファイルと行番号で1行ずつ指す
  （3月17日の予算決算の587行。586行の委員の発言の続き）。行の頭に空白が無い行を一律に続きとはしない。
  令和7年3月18日の自治基本条例等及び総合計画に関する特別委員会の239・247行は、行の頭が全角の空白6つの続き。
  指した行が、空でなく、記号でも、ふつうの続きの形（全角の空白1つ）でも、半角の空白でも始まらず、
  発言のすぐあとに来ることを確かめる（違えば止まる）

例外（UNLISTED_LINES）:
- 出席者の一覧に載っていない理事者の見出しを、記録のファイルと行番号で指し、役職だけを当てる（speaker は null）
  （令和7年3月14日の予算決算の735・738行「◎森本総務課職員」）

行番号は 1 から数える（CRLF を1つの改行として数える）。標準ライブラリだけで動く。
"""

from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "takayama" / "sources" / "iinkai"
OUT_DIR = SRC_DIR / "split"
FILES = [
    # 令和8年第2回定例会（3月）総務環境委員会
    "2026-03-03_soumu-kankyou_ronten.txt",
    "2026-03-11_soumu-kankyou_shinsa.txt",
    # 令和8年第2回定例会（3月）福祉文教委員会
    "2026-03-03_fukushi-bunkyou_ronten.txt",
    "2026-03-12_fukushi-bunkyou_shinsa.txt",
    # 令和8年第2回定例会（3月）産業建設委員会
    "2026-03-03_sangyou-kensetsu_ronten.txt",
    "2026-03-13_sangyou-kensetsu_shinsa.txt",
    # 令和8年第2回定例会（3月）予算決算特別委員会（3月16日・17日・18日）
    "2026-03-16_yosan-kessan_shinsa.txt",
    "2026-03-17_yosan-kessan_shinsa.txt",
    "2026-03-18_yosan-kessan_shinsa.txt",
    # 令和8年第4回定例会（6月）総務環境委員会
    "2026-06-04_soumu-kankyou_ronten.txt",
    "2026-06-16_soumu-kankyou_shinsa.txt",
    # 令和8年第4回定例会（6月）福祉文教委員会
    "2026-06-04_fukushi-bunkyou_ronten.txt",
    "2026-06-17_fukushi-bunkyou_shinsa.txt",
    # 令和8年第4回定例会（6月）産業建設委員会
    "2026-06-04_sangyou-kensetsu_ronten.txt",
    "2026-06-18_sangyou-kensetsu_shinsa.txt",
    "2026-06-19_yosan-kessan_shinsa.txt",
    # 令和8年第5回定例会（9月）産業建設委員会（総務環境・福祉文教は、審査の回の記録が載ってから）
    "2026-09-10_sangyou-kensetsu_ronten.txt",
    "2026-09-25_sangyou-kensetsu_shinsa.txt",
    # 令和7年第2回定例会（3月）総務環境委員会
    "2025-03-03_soumu-kankyou_ronten.txt",
    "2025-03-11_soumu-kankyou_shinsa.txt",
    # 令和7年第2回定例会（3月）福祉文教委員会
    "2025-03-03_fukushi-bunkyou_ronten.txt",
    "2025-03-12_fukushi-bunkyou_shinsa.txt",
    # 令和7年第2回定例会（3月）産業建設委員会
    "2025-03-03_sangyou-kensetsu_ronten.txt",
    "2025-03-13_sangyou-kensetsu_shinsa.txt",
    # 令和7年第2回定例会（3月）予算決算特別委員会（3月14日・17日・18日）
    "2025-03-14_yosan-kessan_shinsa.txt",
    "2025-03-17_yosan-kessan_shinsa.txt",
    "2025-03-18_yosan-kessan_shinsa.txt",
    # 令和7年第2回定例会（3月）自治基本条例等及び総合計画に関する特別委員会（議第26号の審査）
    "2025-03-18_jichi-sougou_shinsa.txt",
    # 令和7年第2回定例会（3月）高山駅西地区まちづくり構想に関する特別委員会（議第35号。3月5日は審査の進め方の協議）
    "2025-03-05_ekinishi_ronten.txt",
    "2025-03-13_ekinishi_shinsa.txt",
]

# 行の頭に全角の空白が無いが、前の発言の続きとして扱う行（記録のファイル → 行番号。1 から数える）
CONTINUATION_LINES: dict[str, set[int]] = {
    # 586行（委員の問い）の続き。行の頭に全角の空白が無い
    "2026-03-17_yosan-kessan_shinsa.txt": {587},
    # 238行・246行（委員長の「休憩を解いて、会議を続行します。」）の続き。行の頭が全角の空白6つ（2026-12-10）
    "2025-03-18_jichi-sougou_shinsa.txt": {239, 247},
}
# 出席者の一覧に載っていない理事者の見出し（記録のファイル → 行番号 → 見出しの役職）。
# 一覧に無い人は氏名を当てず、speaker と roster_line は null にする（2026-12-10、令和7年3月14日の予算決算）
UNLISTED_LINES: dict[str, dict[int, str]] = {
    # 「◎森本総務課職員」。一覧の理事者の欄に総務課職員が無い
    "2025-03-14_yosan-kessan_shinsa.txt": {735: "総務課職員", 738: "総務課職員"},
}

HEAD_RE = re.compile(r"^([○◆◎])([^　\s]+)　")
CONT_RE = re.compile(r"^　(?!　)\S")
# 出席者の一覧の行：「出席議員　…委員長　…西本泰輝君」「　…　榎　隆司君」
ROSTER_GROUP_RE = re.compile(r"^(出席議員|理事者|事務局)　+(.*)$")
ROSTER_CONT_RE = re.compile(r"^　{5,}(.*)$")
# 役職と氏名のあいだは全角の空白2つ以上。氏名の中の空白（「榎　隆司」）は1つ
ROSTER_ITEM_RE = re.compile(r"^(?:(\S+)　{2,})?(\S+(?:　\S+)?)君$")
# 役職だけの行（氏名が次の行にある）：「　…　委員」
ROSTER_ROLE_ONLY_RE = re.compile(r"^[^\s　（）]+(?<!君)$")


def fail(msg: str) -> None:
    print(f"エラー: {msg}", file=sys.stderr)
    sys.exit(1)


def read_roster(lines: list[str]) -> list[dict]:
    """冒頭の出席者の一覧を読む。役職が空の行は、前の行の役職を引き継ぐ。"""
    roster: list[dict] = []
    group = None
    role = None
    for i, line in enumerate(lines):
        if HEAD_RE.match(line) or line.startswith("　　　　　午"):
            break
        g = ROSTER_GROUP_RE.match(line)
        if g:
            group, body = g.group(1), g.group(2)
        elif group and ROSTER_CONT_RE.match(line):
            body = ROSTER_CONT_RE.match(line).group(1)
        else:
            if line.strip() == "" and group:
                break
            continue
        if ROSTER_ROLE_ONLY_RE.match(body):
            # 9月10日の産業建設：「委員」だけの行のあと、「（副議長）　…石原正裕君」が続く。役職だけを次の行へ渡す
            role = body
            continue
        m = ROSTER_ITEM_RE.match(body)
        if not m:
            fail(f"出席者の一覧の {i + 1} 行目が読めません: {line}")
        note = None
        if m.group(1) and m.group(1).startswith("（"):
            # 「（議長）」「（副議長）」は、その人に付く注記。役職は前の行の「委員」を引き継ぎ、次の行へは渡さない
            note = m.group(1)
        elif m.group(1):
            role = m.group(1)
        name = m.group(2)
        item = {"group": group, "role": role, "name": name, "name_plain": name.replace("　", ""), "line": i + 1}
        if note:
            item["note"] = note
        roster.append(item)
    if not roster:
        fail("出席者の一覧が見つかりません")
    return roster


def resolve_heading(heading: str, marker: str, roster: list[dict]) -> dict:
    """見出しを、出席者の一覧の1人に当てる。"""
    hits = []
    for p in roster:
        full = p["name_plain"]
        if p["group"] == "出席議員":
            # 委員：氏名＋役職（委員長・副委員長・委員・議長）
            if heading == full + p["role"]:
                hits.append((p, p["role"]))
            elif marker == "○" and p["role"] == "委員長" and heading == full + "議長":
                # 予算決算特別委員会（6月19日）：委員長の互選までは、議長が「○…議長」の見出しで進める。
                # 一覧では、のちに互選された委員長として載っている
                hits.append((p, "議長"))
        else:
            # 理事者：氏＋役職。氏は氏名の頭の1文字以上
            for k in range(1, len(full)):
                if heading == full[:k] + p["role"]:
                    hits.append((p, p["role"]))
                elif p["group"] == "事務局" and heading == full[:k] + "議会事務" + p["role"]:
                    # 事務局は、見出しが「氏＋議会事務局長」、一覧が「局長」
                    hits.append((p, "議会事務" + p["role"]))
                elif p["group"] == "事務局" and heading == full[:k] + "議会事務局" + p["role"]:
                    # 事務局の次長は、見出しが「氏＋議会事務局次長」、一覧が「次長」
                    hits.append((p, "議会事務局" + p["role"]))
    if not hits:
        # 一覧の役職が「清見支所次長兼地域振興課長事務取扱」のような兼務で、見出しが「兼」の前だけのとき
        for p in roster:
            if p["group"] == "理事者" and "兼" in p["role"]:
                head_role = p["role"].split("兼")[0]
                full = p["name_plain"]
                for k in range(1, len(full)):
                    if heading == full[:k] + head_role:
                        hits.append((p, head_role))
    if len(hits) != 1:
        fail(f"見出し「{heading}」が出席者の一覧の {len(hits)} 人に当たります")
    p, role = hits[0]
    expected = {"○": ("出席議員",), "◆": ("出席議員",), "◎": ("理事者", "事務局")}[marker]
    if p["group"] not in expected:
        fail(f"見出し「{marker}{heading}」の人が {p['group']} の欄にいます")
    return {"role": role, "speaker": p["name_plain"], "roster_line": p["line"]}


def split_file(name: str) -> dict:
    raw = (SRC_DIR / name).read_bytes().decode("utf-8")
    lines = raw.split("\r\n")
    roster = read_roster(lines)
    segments: list[dict] = []
    cont_lines = CONTINUATION_LINES.get(name, set())
    used_cont: set[int] = set()
    used_unlisted: set[int] = set()
    for n in cont_lines:
        if not (1 <= n <= len(lines)):
            fail(f"{name}: 続きとして指した {n} 行目がありません")
        t = lines[n - 1]
        if t == "" or t[0] in "○◆◎" or CONT_RE.match(t) or (t[0].isspace() and t[0] != "　"):
            fail(f"{name}: 続きとして指した {n} 行目が、空か、記号か、ふつうの続きの形（全角の空白1つ）か、半角の空白で始まります")

    def push_other(i: int) -> None:
        if segments and segments[-1]["kind"] == "other" and segments[-1]["end_line"] == i:
            segments[-1]["end_line"] = i + 1
            segments[-1]["lines"].append(lines[i])
        else:
            segments.append({"kind": "other", "start_line": i + 1, "end_line": i + 1, "lines": [lines[i]]})

    i = 0
    while i < len(lines):
        line = lines[i]
        m = HEAD_RE.match(line)
        if m:
            marker, heading = m.group(1), m.group(2)
            unlisted = UNLISTED_LINES.get(name, {})
            if (i + 1) in unlisted:
                role = unlisted[i + 1]
                if marker != "◎" or not heading.endswith(role):
                    fail(f"{name}: {i + 1} 行目は一覧に無い見出しとして指しましたが、見出し「{marker}{heading}」が役職「{role}」で終わる ◎ ではありません")
                used_unlisted.add(i + 1)
                who = {"role": role, "speaker": None, "roster_line": None}
            else:
                who = resolve_heading(heading, marker, roster)
            start = i
            i += 1
            while i < len(lines) and not HEAD_RE.match(lines[i]) and (CONT_RE.match(lines[i]) or (i + 1) in cont_lines):
                if (i + 1) in cont_lines:
                    used_cont.add(i + 1)
                i += 1
            segments.append(
                {
                    "kind": "speech",
                    "marker": marker,
                    "type": {"○": "chair", "◆": "member", "◎": "answer"}[marker],
                    "heading": heading,
                    "role": who["role"],
                    "speaker": who["speaker"],
                    "roster_line": who["roster_line"],
                    "start_line": start + 1,
                    "end_line": i,
                    "lines": lines[start:i],
                }
            )
            continue
        if line and line[0] in "○◆◎":
            fail(f"{name}: {i + 1} 行目の頭に記号がありますが、見出しの形ではありません")
        push_other(i)
        i += 1

    if used_unlisted != set(UNLISTED_LINES.get(name, {})):
        fail(f"{name}: 一覧に無い見出しとして指した行 {sorted(set(UNLISTED_LINES.get(name, {})) - used_unlisted)} が、見出しの行ではありません")
    if used_cont != cont_lines:
        fail(f"{name}: 続きとして指した行 {sorted(cont_lines - used_cont)} が、発言のすぐあとにありません")

    rebuilt = "\r\n".join(l for s in segments for l in s["lines"])
    if rebuilt != raw:
        fail(f"{name}: つなぎ直した文字がもとのファイルと違います")
    covered = [n for s in segments for n in range(s["start_line"], s["end_line"] + 1)]
    if covered != list(range(1, len(lines) + 1)):
        fail(f"{name}: 行番号に抜けか重なりがあります")

    for s in segments:
        s["text"] = "\r\n".join(s.pop("lines"))
    return {
        "file": f"takayama/sources/iinkai/{name}",
        "line_count": len(lines),
        "roster": [{k: p[k] for k in ("group", "role", "name", "line", "note") if k in p} for p in roster],
        "segments": segments,
    }


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    for name in FILES:
        data = split_file(name)
        out = OUT_DIR / name.replace(".txt", ".speeches.json")
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        speeches = [s for s in data["segments"] if s["kind"] == "speech"]
        c = collections.Counter(s["marker"] for s in speeches)
        print(f"{name}: {data['line_count']} 行 / 出席者 {len(data['roster'])} / 発言 {len(speeches)}（○{c['○']} ◆{c['◆']} ◎{c['◎']}）/ つなぎ直し一致")
        heads = collections.Counter((s["marker"], s["heading"], s["role"]) for s in speeches)
        for (mk, h, r), n in heads.items():
            print(f"  {mk}{h} → 役職「{r}」: {n}")


if __name__ == "__main__":
    main()
