"""議員の表（takayama/data/members/members.json）を、記録の行と照らす。

  python takayama/scripts/members_tool.py check

確かめること（違いがあれば終了コード 1）：
- 議席：seats_source の行に、議員ごとに「<議席番号>番<氏名>議員」がある（数字は全角・半角を同じに見る）。24人、議席番号は 1〜24 の1つずつ
- 議長・副議長：source の行に「<氏名>議員が<役>に当選」がある。日付はファイル名の日付。until は、同じ役の次の選挙の日（最後は null）
- 常任委員会の所属：source の行に、その委員会の「<委員会の名前の頭>委員には、」から「の以上」までの間に、氏名がある。
  並びは選任の行のとおり。2つの委員会に同じ人はいない。どの人も表の24人の中
- 正副委員長：source の行に「<委員会の名前の頭>委員長、<氏名>議員、同副委員長、<氏名>議員」がある。委員長・副委員長は、そのとき所属している委員
- 会派：parties の会期ごとに、data/<会期>.questions.json に、その議員の通告があり、会派の字が同じ。
  通告のある会期は、どれも parties のどこかに1回だけ入っている（抜け・重なりなし）。並びは会期の日の順
- 辞職（resigned を持つ議員だけ）：source の行に「<月>月<日>日、<氏名>議員から」「議員を辞職」「許可」がある（数字は全角・半角を同じに見る）。
  記録の日（ファイル名の日付）は辞職の日より後。vacancy_source の行は「<議席番号>番」だけで、1つ上の行が「◯欠員」の見出し。
  辞職の日より後に始まった会期に、その議員の通告が無い
- 氏名の字：表の24人の氏名は、通告（questions.json の name）と、委員会の審査の問いをした人（committee/*.committee.json）の字と一字も同じ
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MEMBERS_FILE = REPO_ROOT / "takayama" / "data" / "members" / "members.json"
DATA_DIR = REPO_ROOT / "takayama" / "data"
COMMITTEE_DIR = REPO_ROOT / "takayama" / "committee"
STANDING = ("総務環境委員会", "福祉文教委員会", "産業建設委員会")
ROLES = ("議長", "副議長")


def norm(s: str) -> str:
    return unicodedata.normalize("NFKC", s)


def source_line(src: dict) -> str:
    path = REPO_ROOT / src["file"]
    if not path.exists():
        raise ValueError(f"ファイルがありません: {src['file']}")
    lines = path.read_text(encoding="utf-8").splitlines()
    n = src["line"]
    if not (1 <= n <= len(lines)):
        raise ValueError(f"{src['file']} に {n} 行目がありません")
    return lines[n - 1]


def date_of(src: dict) -> str:
    m = re.search(r"(\d{4}-\d{2}-\d{2})_", Path(src["file"]).name)
    if not m:
        raise ValueError(f"ファイル名に日付がありません: {src['file']}")
    return m[1]


def questions_by_session() -> list[tuple[str, str, list[dict]]]:
    """(はじめの質問の日, 会期の slug, 通告の並び) を日の順に"""
    out = []
    for p in sorted(DATA_DIR.glob("*.questions.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out.append((d["question_dates"][0], d["session_slug"], d["questions"]))
    return sorted(out)


def committee_questioners() -> set[str]:
    names: set[str] = set()
    for p in sorted(COMMITTEE_DIR.glob("*.committee.json")):
        raw = json.loads(p.read_text(encoding="utf-8"))
        for r in raw["reviews"]:
            for e in r.get("exchanges") or []:
                if e.get("questioner"):
                    names.add(e["questioner"])
    return names


def check(data: dict, questions: list[tuple[str, str, list[dict]]] | None = None, committee_names: set[str] | None = None) -> list[str]:
    """表を確かめて、違いの一覧を返す（空なら OK）。テストのため、通告と委員会の氏名は外から渡せる"""
    errors: list[str] = []
    members = data["members"]
    names = [m["name"] for m in members]
    name_set = set(names)

    # 議席
    seats = [m["seat"] for m in members]
    if sorted(seats) != list(range(1, 25)) or seats != sorted(seats):
        errors.append(f"議席番号が 1〜24 の順に1つずつではありません: {seats}")
    if len(name_set) != len(names):
        errors.append("同じ氏名が2回あります")
    seat_line = norm(source_line(data["seats_source"]))
    for m in members:
        if f"{m['seat']}番{m['name']}議員" not in seat_line:
            errors.append(f"議席：{data['seats_source']['file']} {data['seats_source']['line']}行に「{m['seat']}番{m['name']}議員」がありません")

    # 議長・副議長
    for role in ROLES:
        terms = [p for p in data["presiding"] if p["role"] == role]
        for i, p in enumerate(terms):
            w = f"{role} {p['name']}"
            if p["name"] not in name_set:
                errors.append(f"{w}：表の24人にいません")
            text = source_line(p["source"])
            if f"{p['name']}議員が{role}に当選" not in text:
                errors.append(f"{w}：{p['source']['file']} {p['source']['line']}行に「{p['name']}議員が{role}に当選」がありません")
            if p["elected_on"] != date_of(p["source"]):
                errors.append(f"{w}：elected_on {p['elected_on']} が記録の日 {date_of(p['source'])} と違います")
            want_until = terms[i + 1]["elected_on"] if i + 1 < len(terms) else None
            if p["until"] != want_until:
                errors.append(f"{w}：until が {p['until']}（次の選挙の日 {want_until} のはず）")
    for p in data["presiding"]:
        if p["role"] not in ROLES:
            errors.append(f"知らない役：{p['role']}")

    # 常任委員会の所属
    for s in data["standing_committees"]:
        text = source_line(s["source"])
        w0 = f"所属（{s['from']}〜）"
        if s["from"] != date_of(s["source"]):
            errors.append(f"{w0}：from が記録の日と違います")
        if set(s["committees"]) != set(STANDING):
            errors.append(f"{w0}：委員会が {sorted(s['committees'])}")
        seen: set[str] = set()
        for c, ms in s["committees"].items():
            head = c.removesuffix("委員会")
            m = re.search(head + r"委員には、(.+?)の以上", text)
            if not m:
                errors.append(f"{w0} {c}：{s['source']['file']} {s['source']['line']}行に「{head}委員には、…の以上」がありません")
                continue
            listed = [x.removesuffix("議員") for x in m[1].split("、")]
            if listed != ms:
                errors.append(f"{w0} {c}：記録の並び {listed} と表 {ms} が違います")
            for n in ms:
                if n not in name_set:
                    errors.append(f"{w0} {c}：{n} は表の24人にいません")
                if n in seen:
                    errors.append(f"{w0}：{n} が2つの委員会にいます")
                seen.add(n)
    for i, s in enumerate(data["standing_committees"]):
        nxt = data["standing_committees"][i + 1]["from"] if i + 1 < len(data["standing_committees"]) else None
        if s["until"] != nxt:
            errors.append(f"所属（{s['from']}〜）：until が {s['until']}（次の選任の日 {nxt} のはず）")

    # 正副委員長
    for i, c in enumerate(data["committee_chairs"]):
        text = source_line(c["source"])
        w0 = f"正副委員長（{c['from']}〜）"
        if c["from"] != date_of(c["source"]):
            errors.append(f"{w0}：from が記録の日と違います")
        nxt = data["committee_chairs"][i + 1]["from"] if i + 1 < len(data["committee_chairs"]) else None
        if c["until"] != nxt:
            errors.append(f"{w0}：until が {c['until']}（次の報告の日 {nxt} のはず）")
        assigned = standing_at(data, c["from"])
        for name, roles in c["committees"].items():
            head = name.removesuffix("委員会")
            phrase = f"{head}委員長、{roles['委員長']}議員、同副委員長、{roles['副委員長']}議員"
            if phrase not in text:
                errors.append(f"{w0} {name}：{c['source']['file']} {c['source']['line']}行に「{phrase}」がありません")
            for r, n in roles.items():
                if assigned is not None and n not in assigned.get(name, []):
                    errors.append(f"{w0} {name}：{r} {n} が、そのときの委員にいません")

    # 会派
    if questions is None:
        questions = questions_by_session()
    for m in members:
        listed = [slug for r in m["parties"] for slug in r["sessions"]]
        asked = [slug for _, slug, qs in questions if any(q["name"] == m["name"] for q in qs)]
        if listed != asked:
            errors.append(f"会派 {m['name']}：会期 {listed} が、通告のある会期 {asked} と違います（抜け・重なり・並び）")
        for r in m["parties"]:
            for slug in r["sessions"]:
                qs = next((qs for _, s, qs in questions if s == slug), [])
                got = {q["party"] for q in qs if q["name"] == m["name"]}
                if got != {r["party"]}:
                    errors.append(f"会派 {m['name']} {slug}：通告の字 {sorted(got)} と表「{r['party']}」が違います")
        for a, b in zip(m["parties"], m["parties"][1:]):
            if a["party"] == b["party"]:
                errors.append(f"会派 {m['name']}：同じ会派「{a['party']}」が続けて分かれています")
    for _, slug, qs in questions:
        for q in qs:
            if q["name"] not in name_set:
                errors.append(f"氏名：通告 {slug} の「{q['name']}」が表にありません")

    # 辞職（2026-12-24、議員 第3段階）
    for m in members:
        r = m.get("resigned")
        if not r:
            continue
        y, mo, d = (int(x) for x in r["date"].split("-"))
        line = norm(source_line(r["source"]))
        for w in (f"{mo}月{d}日、{m['name']}議員から", "議員を辞職", "許可"):
            if w not in line:
                errors.append(f"辞職 {m['name']}：{r['source']['file']} {r['source']['line']}行に「{w}」がありません")
        day = Path(r["source"]["file"]).name[:10]
        if not day > r["date"]:
            errors.append(f"辞職 {m['name']}：記録の日 {day} が辞職の日 {r['date']} より後ではありません")
        vs = r["vacancy_source"]
        vpath = REPO_ROOT / vs["file"]
        vlines = vpath.read_text(encoding="utf-8").splitlines()
        if norm(vlines[vs["line"] - 1]).strip() != f"{m['seat']}番" or not vlines[vs["line"] - 2].startswith("◯欠員"):
            errors.append(f"辞職 {m['name']}：{vs['file']} {vs['line']}行が欠員の「{m['seat']}番」ではありません")
        for first_day, slug, qs in questions:
            if first_day > r["date"] and any(q["name"] == m["name"] for q in qs):
                errors.append(f"辞職 {m['name']}：辞職のあとの会期 {slug} に通告があります")

    # 委員会の問いをした人の字
    if committee_names is None:
        committee_names = committee_questioners()
    for n in sorted(committee_names - name_set):
        errors.append(f"氏名：委員会の問いをした人「{n}」が表にありません")
    return errors


def standing_at(data: dict, day: str) -> dict | None:
    """その日に効いている常任委員会の所属（委員会の名前 → 氏名の並び）"""
    for s in data["standing_committees"]:
        if s["from"] <= day and (s["until"] is None or day < s["until"]):
            return s["committees"]
    return None


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] != "check":
        print(__doc__)
        sys.exit(2)
    data = json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
    errors = check(data)
    if errors:
        print(f"議員の表：違い {len(errors)} 件")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    lines = len(data["presiding"]) + len(data["standing_committees"]) + len(data["committee_chairs"]) + 1
    party_changes = [m["name"] for m in data["members"] if len(m["parties"]) > 1]
    print(
        f"議員の表 OK：{len(data['members'])}人・記録の行 {lines} を照らした（議長・副議長 {len(data['presiding'])}、"
        f"所属 {len(data['standing_committees'])}、正副委員長 {len(data['committee_chairs'])}）。"
        f"会派が変わった議員 {len(party_changes)}人。"
        f"辞職した議員 {sum(1 for m in data['members'] if m.get('resigned'))}人（記録の行 {2 * sum(1 for m in data['members'] if m.get('resigned'))}）"
    )


if __name__ == "__main__":
    main()
