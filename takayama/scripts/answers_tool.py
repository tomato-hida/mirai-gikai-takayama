#!/usr/bin/env python3
"""
一般質問の答弁データを作るための道具（標準ライブラリだけ）。

使い方（リポジトリ直下で）:
    python takayama/scripts/answers_tool.py show 小井戸真人
        → 通告の小項目（1-① など）と、その議員の一般質問の発言（行番号・記号・役職・全文）を出す
    python takayama/scripts/answers_tool.py check takayama/answers/drafts/小井戸真人.json
        → 下書きを決まりに照らして確かめる（違反があれば終了コード 1）
    python takayama/scripts/answers_tool.py merge
        → takayama/answers/drafts/*.json をまとめて takayama/answers/reiwa8-09-teireikai.answers.json を作る
          （答弁の原文は会議録の行の範囲から機械的に写す）

会期（SESSIONS の表）:
    --session <会期の slug> を付けると、その会期の通告・会議録・下書き・出力を使う。
    付けなければ令和8年第5回定例会（9月、reiwa8-09-teireikai）。
    下書きの場所は、9月は takayama/answers/drafts/、それ以外は takayama/answers/drafts/<会期の slug>/。
    check は、下書きがある場所から会期を決める（--session と食い違えば止まる）。
    例: python takayama/scripts/answers_tool.py show 丸山純平 --session reiwa8-06-teireikai
        python takayama/scripts/answers_tool.py check takayama/answers/drafts/reiwa8-06-teireikai/丸山純平.json
        python takayama/scripts/answers_tool.py merge --session reiwa8-06-teireikai

下書き（takayama/answers/drafts/<議員名>.json、9月以外は drafts/<会期の slug>/<議員名>.json）の形:
{
  "questioner": "小井戸真人",
  "items": [
    {
      "item": "2-②",                       // 通告の小項目（大項目の番号-丸数字）
      "status": "answered" | "empty" | "combined",
                                            // empty = 会議録に該当のやり取りが見当たらない
                                            // combined = 1つの答弁が複数の小項目にまとめて答えている。
                                            //   答弁は最初の小項目に入れ、こちらは combined_with でそれを指す（決まりに収まらないものとして数える）
      "combined_with": "1-①",               // combined のときだけ
      "match": "explicit" | "inferred",     // inferred = 番号の言い方が無く、中身と順番で当てはめた
      "clue": "当てはめの手がかり（行番号つき）",
      "note": null | "注記",                // inferred と empty では必須
      "exchanges": [
        {
          "kind": "main" | "re",            // re = 通告にない再質問（直前の小項目に付ける）
          "question_lines": [137],          // 議員（◆）の発言の開始行（複数可）
          "answers": [
            {"lines": [144], "summary": "…。…。"}   // 答弁（◎）の発言の開始行（同じ人のみ。人ごとに分ける）
            // あとから出た訂正は、任意の欄 source_date（"2025-06-10" の形）を付けた答弁にする:
            //   {"source_date": "2025-06-10", "lines": [89], "summary": "…。…。"}
            //   lines は、その日の会議録の切り分け（全部の発言）から引く（その議員の行の範囲の外でもよい。◎ に限る）。
            //   その ◎ は、その日のほかの議員の下書きでは使わない（使ったものとして数える）。
            //   欄が無い答弁は、これまでどおり、その議員の発言の中からだけ引く。
          ]
        }
      ]
    }
  ],
  "unmatched": [ {"lines": [200], "reason": "…"} ],   // 当てはめなかった発言（◆ または ◎）の開始行と理由
  "doubts": [ "迷ったこと" ],
  "irregular": [ {"lines": [..], "what": "決まりに収まらなかったやり取りの説明"} ]
}

要約の決まり（check で確かめるもの）:
- 2〜4文（「。」で終わる文）。記録の答弁が1文だけ（答弁の原文の「。」が1つ）のときは、1文でよい（2文目を足さない。2026-12-16 追加）
- 数字は、前後の単位ごと（例「平成２９年度」「１,１００人台」）もとの答弁の原文にそのまま入っていること
- 答弁した人や議員の氏名を入れない（出席者の名簿と、「姓＋役職」の形で確かめる）
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SPLIT_DIR = REPO_ROOT / "takayama" / "sources" / "kaigiroku" / "split"
KAIGI_DIR = "takayama/sources/kaigiroku"
DRAFTS_ROOT = REPO_ROOT / "takayama" / "answers" / "drafts"
CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
# 会期ごとの表。通告は takayama/data/<slug>.questions.json、出力は takayama/answers/<slug>.answers.json
SESSIONS = {
    "reiwa8-09-teireikai": {
        "label": "令和8年第5回定例会",
        "drafted_on": "2026-12-02",
        "drafts": DRAFTS_ROOT,
        "date_file": {
            "2026-09-14": "2026-09-14_dai2gou",
            "2026-09-15": "2026-09-15_dai3gou",
            "2026-09-16": "2026-09-16_dai4gou",
        },
    },
    "reiwa8-06-teireikai": {
        "label": "令和8年第4回定例会",
        "drafted_on": "2026-12-03",
        "drafts": DRAFTS_ROOT / "reiwa8-06-teireikai",
        "date_file": {
            "2026-06-08": "2026-06-08_dai2gou",
            "2026-06-11": "2026-06-11_dai3gou",
            "2026-06-12": "2026-06-12_dai4gou",
        },
    },
    "reiwa8-03-teireikai": {
        "label": "令和8年第2回定例会",
        "drafted_on": "2026-12-04",
        "drafts": DRAFTS_ROOT / "reiwa8-03-teireikai",
        "date_file": {
            "2026-03-05": "2026-03-05_dai2gou",
            "2026-03-06": "2026-03-06_dai3gou",
            "2026-03-09": "2026-03-09_dai4gou",
        },
    },
    "reiwa7-03-teireikai": {
        "label": "令和7年第2回定例会",
        "drafted_on": "2026-12-10",
        "drafts": DRAFTS_ROOT / "reiwa7-03-teireikai",
        "date_file": {
            "2025-03-05": "2025-03-05_dai2gou",
            "2025-03-06": "2025-03-06_dai3gou",
            "2025-03-07": "2025-03-07_dai4gou",
        },
    },
    "reiwa7-06-teireikai": {
        "label": "令和7年第4回定例会",
        "drafted_on": "2026-12-12",
        "drafts": DRAFTS_ROOT / "reiwa7-06-teireikai",
        "date_file": {
            "2025-06-09": "2025-06-09_dai2gou",
            "2025-06-10": "2025-06-10_dai3gou",
            "2025-06-11": "2025-06-11_dai4gou",
        },
    },
    "reiwa7-09-teireikai": {
        "label": "令和7年第5回定例会",
        "drafted_on": "2026-12-12",
        "drafts": DRAFTS_ROOT / "reiwa7-09-teireikai",
        "date_file": {
            "2025-09-08": "2025-09-08_dai2gou",
            "2025-09-09": "2025-09-09_dai3gou",
            "2025-09-10": "2025-09-10_dai4gou",
        },
    },
    "reiwa7-12-teireikai": {
        "label": "令和7年第6回定例会",
        "drafted_on": "2026-12-13",
        "drafts": DRAFTS_ROOT / "reiwa7-12-teireikai",
        "date_file": {
            "2025-12-08": "2025-12-08_dai2gou",
            "2025-12-09": "2025-12-09_dai3gou",
            "2025-12-10": "2025-12-10_dai4gou",
        },
    },
    "reiwa6-03-teireikai": {
        "label": "令和6年第1回定例会",
        "drafted_on": "2026-12-17",
        "drafts": DRAFTS_ROOT / "reiwa6-03-teireikai",
        "date_file": {
            "2024-03-08": "2024-03-08_dai2gou",
            "2024-03-11": "2024-03-11_dai3gou",
            "2024-03-12": "2024-03-12_dai4gou",
        },
    },
    "reiwa5-06-teireikai": {
        "label": "令和5年第3回定例会",
        "drafted_on": "2026-12-18",
        "drafts": DRAFTS_ROOT / "reiwa5-06-teireikai",
        "date_file": {
            "2023-06-08": "2023-06-08_dai2gou",
            "2023-06-09": "2023-06-09_dai3gou",
            "2023-06-12": "2023-06-12_dai4gou",
        },
    },
    "reiwa5-09-teireikai": {
        "label": "令和5年第4回定例会",
        "drafted_on": "2026-12-18",
        "drafts": DRAFTS_ROOT / "reiwa5-09-teireikai",
        "date_file": {
            "2023-09-08": "2023-09-08_dai2gou",
            "2023-09-11": "2023-09-11_dai3gou",
            "2023-09-12": "2023-09-12_dai4gou",
        },
    },
    "reiwa5-12-teireikai": {
        "label": "令和5年第5回定例会",
        "drafted_on": "2026-12-18",
        "drafts": DRAFTS_ROOT / "reiwa5-12-teireikai",
        "date_file": {
            "2023-12-08": "2023-12-08_dai2gou",
            "2023-12-11": "2023-12-11_dai3gou",
            "2023-12-12": "2023-12-12_dai4gou",
        },
    },
    "reiwa6-06-teireikai": {
        "label": "令和6年第3回定例会",
        "drafted_on": "2026-12-17",
        "drafts": DRAFTS_ROOT / "reiwa6-06-teireikai",
        "date_file": {
            "2024-06-06": "2024-06-06_dai2gou",
            "2024-06-07": "2024-06-07_dai3gou",
            "2024-06-10": "2024-06-10_dai4gou",
        },
    },
    "reiwa6-09-teireikai": {
        "label": "令和6年第4回定例会",
        "drafted_on": "2026-12-16",
        "drafts": DRAFTS_ROOT / "reiwa6-09-teireikai",
        "date_file": {
            "2024-09-09": "2024-09-09_dai2gou",
            "2024-09-10": "2024-09-10_dai3gou",
            "2024-09-11": "2024-09-11_dai4gou",
        },
    },
    "reiwa6-12-teireikai": {
        "label": "令和6年第5回定例会",
        "drafted_on": "2026-12-16",
        "drafts": DRAFTS_ROOT / "reiwa6-12-teireikai",
        "date_file": {
            "2024-12-09": "2024-12-09_dai2gou",
            "2024-12-10": "2024-12-10_dai3gou",
            "2024-12-11": "2024-12-11_dai4gou",
        },
    },
}
DEFAULT_SESSION = "reiwa8-09-teireikai"

# いま使っている会期（use_session で切り替える）
SESSION_SLUG = ""
SESSION_LABEL = ""
DRAFTED_ON = ""
QUESTIONS_JSON = Path()
DRAFT_DIR = Path()
OUT_JSON = Path()
DATE_FILE: dict[str, str] = {}


def use_session(slug: str) -> None:
    global SESSION_SLUG, SESSION_LABEL, DRAFTED_ON, QUESTIONS_JSON, DRAFT_DIR, OUT_JSON, DATE_FILE
    if slug not in SESSIONS:
        sys.exit(f"会期が表にありません: {slug}（{', '.join(SESSIONS)}）")
    s = SESSIONS[slug]
    SESSION_SLUG = slug
    SESSION_LABEL = s["label"]
    DRAFTED_ON = s["drafted_on"]
    QUESTIONS_JSON = REPO_ROOT / "takayama" / "data" / f"{slug}.questions.json"
    DRAFT_DIR = s["drafts"]
    OUT_JSON = REPO_ROOT / "takayama" / "answers" / f"{slug}.answers.json"
    DATE_FILE = s["date_file"]


def session_of_draft(path: Path) -> str:
    """下書きの置き場所から会期を決める。"""
    parent = path.resolve().parent
    for slug, s in SESSIONS.items():
        if parent == s["drafts"].resolve():
            return slug
    sys.exit(f"下書きの場所から会期が決まりません: {path}（drafts/ か drafts/<会期の slug>/ に置く）")
NUM_TOKEN = re.compile(
    r"(?:令和|平成|昭和)?[0-9０-９]+(?:[.,．，][0-9０-９]+)*[^\s0-9０-９、。（）「」・,，]{0,2}"
)
TITLES = r"(市長|副市長|部長|局長|教育長|室長|支所長|議員|議長|副議長|君|氏|さん|管理者|消防長)"
# 氏と役職のあいだに入りうる字（「（氏）議会事務局長」「（氏）教育委員会事務局長」。名簿の役職が「事務局長」のときも当てる。2026-12-17）
OFFICE_PREFIX = r"(?:議会|教育委員会|監査委員|選挙管理委員会|農業委員会)?(?:事務)?"
# 注記の欄で、理事者・事務局の「氏＋役職」に当てる、名簿に無くても使われる役職の言い方
OFFICIAL_TITLES = ("市長", "副市長", "教育長", "事務局長", "局長", "次長", "部長", "課長", "室長", "支所長", "職員", "書記", "消防長", "会計管理者")
# 氏に見えるが人を指さない言い方（市の名前、金森氏＝高山の城主の家）
NOT_PERSON = ("高山市", "金森氏")
# 役職が長いと、役職と氏名のあいだの全角の空白は1つ（「飛騨高山プロモーション戦略部長　（氏名）君」）
ROSTER_LINE = re.compile(r"　*(\S+?)　+(\S+(?:　\S+)?)君")
_MEMBER_SURNAMES: set[str] | None = None


def surname_of(name: str) -> str:
    return name.split("　")[0] if "　" in name else name[:2]


def all_member_surnames() -> set[str]:
    """会議録のどれかの日の、出席議員・欠席議員の氏。"""
    global _MEMBER_SURNAMES
    if _MEMBER_SURNAMES is None:
        _MEMBER_SURNAMES = set()
        for f in (REPO_ROOT / KAIGI_DIR).glob("*.txt"):
            sec = ""
            for line in f.read_bytes().decode("utf-8").split("\r\n"):
                if line.startswith("◯"):
                    sec = line
                elif "＝＝" in line or line.startswith(("○", "◆", "◎")):
                    sec = ""
                elif sec.startswith(("◯出席議員", "◯欠席議員")):
                    m = ROSTER_LINE.fullmatch(line)
                    if m:
                        _MEMBER_SURNAMES.add(surname_of(m.group(2)))
    return _MEMBER_SURNAMES


def official_roster() -> tuple[dict[str, str], dict[str, str], set[str]]:
    """会期の会議録の「説明のため出席した者」「事務局出席職員」の、氏名→役職、氏→役職、役職。"""
    names: dict[str, str] = {}
    surnames: dict[str, str] = {}
    roles: set[str] = set(OFFICIAL_TITLES)
    for stem in DATE_FILE.values():
        sec = ""
        for line in (REPO_ROOT / KAIGI_DIR / f"{stem}.txt").read_bytes().decode("utf-8").split("\r\n"):
            if line.startswith("◯"):
                sec = line
            elif "＝＝" in line or line.startswith(("○", "◆", "◎")):
                sec = ""
            elif sec.startswith(("◯説明のため出席した者", "◯事務局出席職員")):
                m = ROSTER_LINE.fullmatch(line)
                if m:
                    names.setdefault(m.group(2).replace("　", ""), m.group(1))
                    surnames.setdefault(surname_of(m.group(2)), m.group(1))
                    roles.add(m.group(1))
        # 答弁（◎）の見出しの氏名（名簿の行の形が崩れていても当てるため）
        for sg in load_split(next(d for d, st in DATE_FILE.items() if st == stem))["segments"]:
            if sg["kind"] == "speech" and sg["marker"] == "◎" and sg.get("speaker"):
                names.setdefault(sg["speaker"], sg["role"])
                surnames.setdefault(sg["speaker"][:2], sg["role"])
                roles.add(sg["role"])
    return names, surnames, roles


def official_name_hits(text: str, roster: tuple[dict[str, str], dict[str, str], set[str]]) -> list[str]:
    """注記の文の中の、理事者・事務局の氏名と「氏＋役職」。氏名そのものは返さず、役職で返す。
    議員の氏と同じ氏は、役職が続くときだけ当てる（「さん」「君」「氏」では当てない）。"""
    names, surnames, roles = roster
    members = all_member_surnames()
    role_alt = "|".join(sorted((re.escape(r) for r in roles), key=len, reverse=True))
    out = [f"理事者・事務局の氏名（{role}）が入っています" for nm, role in sorted(names.items()) if nm in text]
    skip = {i for w in NOT_PERSON for x in re.finditer(re.escape(w), text) for i in range(x.start(), x.end())}
    longer = surnames.keys() | members
    for sur in sorted(surnames):
        tail = role_alt if sur in members else role_alt + "|さん|君|氏"
        for m in re.finditer(re.escape(sur) + OFFICE_PREFIX + "(" + tail + ")", text):
            if m.start() in skip:
                continue
            e = m.start() + len(sur)
            if any(len(x) > len(sur) and e - len(x) >= 0 and text[e - len(x):e] == x for x in longer):
                continue
            msg = f"「氏＋役職」の形の名前（（氏）{m.group(0)[len(sur):]}）が入っている可能性"
            if msg not in out:
                out.append(msg)
    return out


def note_fields(d: dict) -> list[tuple[str, str]]:
    """下書きの注記の欄（画面に出さない）：_note・doubts・小項目の clue と note・irregular の what・unmatched の reason。"""
    out: list[tuple[str, str]] = []
    if isinstance(d.get("_note"), str):
        out.append(("_note", d["_note"]))
    for i, t in enumerate(d.get("doubts") or []):
        if isinstance(t, str):
            out.append((f"doubts[{i}]", t))
    for it in d.get("items") or []:
        for k in ("clue", "note"):
            if isinstance(it.get(k), str):
                out.append((f"{it.get('item')}.{k}", it[k]))
    for i, x in enumerate(d.get("irregular") or []):
        if isinstance(x, dict) and isinstance(x.get("what"), str):
            out.append((f"irregular[{i}].what", x["what"]))
    for i, u in enumerate(d.get("unmatched") or []):
        if isinstance(u, dict) and isinstance(u.get("reason"), str):
            out.append((f"unmatched[{i}].reason", u["reason"]))
    return out


def load_questions() -> dict:
    return {q["name"]: q for q in json.loads(QUESTIONS_JSON.read_text(encoding="utf-8"))["questions"]}


def notice_items(q: dict) -> dict[str, str]:
    out = {}
    for ti, t in enumerate(q["topics"], 1):
        for ii, it in enumerate(t["items"]):
            out[f"{ti}-{CIRC[ii]}"] = "　".join([it["text"], *it["children"]])
    return out


def load_split(date: str) -> dict:
    stem = DATE_FILE[date]
    return json.loads((SPLIT_DIR / f"{stem}.speeches.json").read_text(encoding="utf-8"))


def roster_names() -> set[str]:
    names = set()
    for stem in DATE_FILE.values():
        raw = (REPO_ROOT / KAIGI_DIR / f"{stem}.txt").read_bytes().decode("utf-8")
        for line in raw.split("\r\n"):
            m = re.search(r"([^　\s]+(?:　[^　\s]+)?)君$", line.strip())
            if m and not line.startswith(("○", "◆", "◎")):
                names.add(m.group(1).replace("　", ""))
        for m in re.finditer(r"^[○◆◎].+?（(.+?)君）", raw, flags=re.M):
            names.add(m.group(1))
    return {n for n in names if len(n) >= 2}


def day_speeches(date: str) -> dict[int, dict]:
    """その日の会議録の切り分けの、全部の発言（開始行で引く）。source_date の答弁に使う。"""
    split = load_split(date)
    return {s["start_line"]: s for s in split["segments"] if s["kind"] == "speech"}


def source_date_claims(path: Path) -> dict[tuple[str, int], str]:
    """同じ場所のほかの下書きが、source_date で使っている ◎（(日, 行) → 議員名）。"""
    out: dict[tuple[str, int], str] = {}
    for p in sorted(path.resolve().parent.glob("*.json")):
        if p.resolve() == path.resolve():
            continue
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for it in d.get("items", []):
            for ex in it.get("exchanges", []) or []:
                for a in ex.get("answers", []) or []:
                    if a.get("source_date"):
                        for ln in a.get("lines") or []:
                            out[(a["source_date"], ln)] = d.get("questioner")
    return out


def own_lines_of_others(path: Path, date: str) -> dict[int, str]:
    """同じ場所のほかの下書きのうち、date の日の議員が、自分の発言から使っている行（行 → 議員名）。"""
    qs = load_questions()
    out: dict[int, str] = {}
    for p in sorted(path.resolve().parent.glob("*.json")):
        if p.resolve() == path.resolve():
            continue
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        q = qs.get(d.get("questioner"))
        if not q or q["date"] != date:
            continue
        for it in d.get("items", []):
            for ex in it.get("exchanges", []) or []:
                for a in ex.get("answers", []) or []:
                    if not a.get("source_date"):
                        for ln in a.get("lines") or []:
                            out[ln] = d["questioner"]
        for u in d.get("unmatched", []):
            for ln in u.get("lines", []):
                out[ln] = d["questioner"]
    return out


def speeches_of(name: str, q: dict) -> list[dict]:
    split = load_split(q["date"])
    return [s for s in split["segments"] if s["kind"] == "speech" and s["questioner"] == name]


def cmd_show(name: str) -> None:
    qs = load_questions()
    if name not in qs:
        sys.exit(f"議員が見つかりません: {name}")
    q = qs[name]
    print(f"# {name}（{q['party']}） {q['date']} {q['order']}番目  会議録: {KAIGI_DIR}/{DATE_FILE[q['date']]}.txt")
    print("## 通告の小項目")
    for ti, t in enumerate(q["topics"], 1):
        print(f"大項目{ti}: {t['title']}")
        for ii, it in enumerate(t["items"]):
            print(f"  {ti}-{CIRC[ii]} {it['text']}")
            for c in it["children"]:
                print(f"       {c}")
    print("\n## 発言（○は議長・副議長、◆は議員、◎は答弁）")
    for s in speeches_of(name, q):
        print(f"\n[{s['start_line']}-{s['end_line']}] {s['marker']} {s['role']}")
        if s["marker"] == "○":
            print("  " + s["text"].replace("\r\n", " / ")[:80])
        else:
            print(s["text"].replace("\r\n", "\n"))


def check_draft(path: Path, quiet: bool = False) -> list[str]:
    errs: list[str] = []
    d = json.loads(path.read_text(encoding="utf-8"))
    name = d.get("questioner")
    qs = load_questions()
    if name not in qs:
        return [f"questioner が通告にありません: {name}"]
    q = qs[name]
    if q["date"] not in DATE_FILE:
        return [f"{name} の質問の日 {q['date']} が会期 {SESSION_SLUG} の表にありません"]
    items = notice_items(q)
    sp = {s["start_line"]: s for s in speeches_of(name, q)}
    names = roster_names()
    seen_items = [it.get("item") for it in d.get("items", [])]
    if sorted(seen_items) != sorted(items):
        errs.append(f"小項目が通告と一致しません: 足りない {sorted(set(items) - set(seen_items))} / 余分 {sorted(set(seen_items) - set(items))}")
    if len(seen_items) != len(set(seen_items)):
        errs.append("同じ小項目が2回あります")
    used_answers: list[int] = []
    used_questions: set[int] = set()
    source_used: set[tuple[str, int]] = set()
    claims = source_date_claims(path)
    claimed_here = {ln for (dt, ln), who in claims.items() if dt == q["date"]}
    for it in d.get("items", []):
        label = it.get("item")
        st, match = it.get("status"), it.get("match")
        if st not in ("answered", "empty", "combined"):
            errs.append(f"{label}: status は answered か empty か combined")
        if st == "combined":
            target = it.get("combined_with")
            tgt = next((x for x in d.get("items", []) if x.get("item") == target), None)
            if not tgt or tgt.get("status") != "answered":
                errs.append(f"{label}: combined_with は answered の小項目を指す")
            if it.get("exchanges"):
                errs.append(f"{label}: combined なのに exchanges があります")
            if not it.get("note"):
                errs.append(f"{label}: combined には note が必要")
            continue
        if st == "empty":
            if it.get("exchanges"):
                errs.append(f"{label}: empty なのに exchanges があります")
            if not it.get("note"):
                errs.append(f"{label}: empty には note（会議録に該当のやり取りが見当たらない）が必要")
            continue
        if match not in ("explicit", "inferred"):
            errs.append(f"{label}: match は explicit か inferred")
        if match == "inferred" and not it.get("note"):
            errs.append(f"{label}: inferred には note が必要")
        if not it.get("clue"):
            errs.append(f"{label}: clue が必要")
        exs = it.get("exchanges") or []
        if not exs:
            errs.append(f"{label}: answered なのに exchanges がありません")
        for ei, ex in enumerate(exs):
            if ex.get("kind") not in ("main", "re"):
                errs.append(f"{label}#{ei}: kind は main か re")
            if ei == 0 and ex.get("kind") != "main":
                errs.append(f"{label}: 最初のやり取りは main")
            for ql in ex.get("question_lines", []):
                s = sp.get(ql)
                if not s or s["marker"] != "◆":
                    errs.append(f"{label}#{ei}: question_lines {ql} は議員（◆）の発言の開始行ではありません")
                used_questions.add(ql)
            if not ex.get("answers"):
                errs.append(f"{label}#{ei}: answers がありません")
            for a in ex.get("answers", []):
                lines = a.get("lines") or []
                roles = set()
                src = ""
                sdate = a.get("source_date")
                if sdate is not None:
                    if sdate not in DATE_FILE:
                        errs.append(f"{label}#{ei}: source_date {sdate} は会期 {SESSION_SLUG} の会議録の日ではありません")
                        continue
                    dsp = day_speeches(sdate)
                    for ln in lines:
                        s = dsp.get(ln)
                        if not s or s["marker"] != "◎":
                            errs.append(f"{label}#{ei}: lines {ln} は {sdate} の答弁（◎）の発言の開始行ではありません")
                            continue
                        roles.add(s["role"])
                        src += s["text"]
                        if (sdate, ln) in source_used:
                            errs.append(f"{label}#{ei}: {sdate} の {ln} 行は、この下書きで2回使われています")
                        source_used.add((sdate, ln))
                        if sdate == q["date"] and ln in sp:
                            used_answers.append(ln)
                        other = claims.get((sdate, ln)) or own_lines_of_others(path, sdate).get(ln)
                        if other:
                            errs.append(f"{label}#{ei}: {sdate} の {ln} 行は、{other} の下書きでも使われています")
                else:
                    for ln in lines:
                        s = sp.get(ln)
                        if not s or s["marker"] != "◎":
                            errs.append(f"{label}#{ei}: lines {ln} は答弁（◎）の発言の開始行ではありません")
                            continue
                        roles.add(s["role"])
                        src += s["text"]
                        used_answers.append(ln)
                if len(roles) > 1:
                    errs.append(f"{label}#{ei}: 1つの answers に複数の役職 {roles}。人ごとに分ける")
                summ = a.get("summary", "")
                n = summ.count("。")
                # 記録の答弁が1文だけのときは、要約も1文でよい（言い直しの2文目を足さない）
                low = 1 if src.strip().count("。") == 1 else 2
                if not (low <= n <= 4) or not summ.endswith("。"):
                    errs.append(f"{label}#{ei} {lines}: 要約は{low}〜4文（今 {n} 文）で「。」で終わる")
                for tok in NUM_TOKEN.findall(summ):
                    if tok not in src:
                        errs.append(f"{label}#{ei} {lines}: 数字「{tok}」が原文にありません")
                for nm in names:
                    if nm in summ:
                        errs.append(f"{label}#{ei} {lines}: 氏名「{nm}」が入っています")
                    sur = nm[:2]
                    if re.search(re.escape(sur) + OFFICE_PREFIX + TITLES, summ):
                        errs.append(f"{label}#{ei} {lines}: 「{sur}＋役職」の形の名前が入っている可能性")
    for u in d.get("unmatched", []):
        if not u.get("reason"):
            errs.append(f"unmatched {u.get('lines')}: reason が必要")
        for ln in u.get("lines", []):
            s = sp.get(ln)
            if not s or s["marker"] not in ("◆", "◎"):
                errs.append(f"unmatched {ln}: 議員か答弁の発言の開始行ではありません")
            elif s["marker"] == "◎":
                used_answers.append(ln)
            else:
                used_questions.add(ln)
    # 注記の欄の、理事者・事務局の氏名（議員の氏名はよい。2026-12-17）
    roster = official_roster()
    for where, text in note_fields(d):
        errs.extend(f"{where}: {m}" for m in official_name_hits(text, roster))
    all_answers = [ln for ln, s in sp.items() if s["marker"] == "◎"]
    all_questions = [ln for ln, s in sp.items() if s["marker"] == "◆"]
    dup = {ln for ln in used_answers if used_answers.count(ln) > 1}
    if dup:
        errs.append(f"同じ答弁が2回使われています: {sorted(dup)}")
    taken = sorted(set(used_answers) & claimed_here)
    if taken:
        errs.append(f"ほかの議員の下書きが source_date で使っている答弁を、この下書きでも使っています: {taken}")
    miss = sorted(set(all_answers) - set(used_answers) - claimed_here)
    if miss:
        errs.append(f"どこにも入っていない答弁（◎）: {miss}（items か unmatched に入れる）")
    missq = sorted(set(all_questions) - used_questions)
    if missq:
        errs.append(f"どこにも入っていない議員の発言（◆）: {missq}（question_lines か unmatched に入れる）")
    if not quiet:
        n_items = len(items)
        answered = sum(1 for it in d.get("items", []) if it.get("status") == "answered")
        re_n = sum(1 for it in d.get("items", []) for ex in it.get("exchanges", []) if ex.get("kind") == "re")
        print(f"{name}: 小項目 {n_items} / 答弁あり {answered} / 再質問 {re_n} / unmatched {len(d.get('unmatched', []))} / 空 {n_items - answered}")
    return errs


def cmd_check(path: str) -> None:
    errs = check_draft(Path(path))
    if errs:
        print(f"NG（{len(errs)} 件）")
        for e in errs:
            print("  - " + e)
        sys.exit(1)
    print("OK")


def answer_out(a: dict, file: str, sp: dict) -> dict:
    """下書きの答弁1つを、answers.json の形にする。source_date があれば、その日の会議録から写す。"""
    if a.get("source_date"):
        file = f"{KAIGI_DIR}/{DATE_FILE[a['source_date']]}.txt"
        sp = day_speeches(a["source_date"])
    return {
        "answerer_role": sp[a["lines"][0]]["role"],
        "summary": a["summary"],
        "sources": [
            {
                "file": file,
                "start_line": ln,
                "end_line": sp[ln]["end_line"],
                "text": sp[ln]["text"],
            }
            for ln in a["lines"]
        ],
    }


def cmd_merge() -> None:
    qs = load_questions()
    drafts = {}
    for p in sorted(DRAFT_DIR.glob("*.json")):
        errs = check_draft(p, quiet=True)
        if errs:
            sys.exit(f"{p.name} が check を通りません（{len(errs)} 件）。先に直してください")
        d = json.loads(p.read_text(encoding="utf-8"))
        drafts[d["questioner"]] = d
    out_q = []
    for name, q in qs.items():
        if name not in drafts:
            continue
        d = drafts[name]
        file = f"{KAIGI_DIR}/{DATE_FILE[q['date']]}.txt"
        sp = {s["start_line"]: s for s in speeches_of(name, q)}
        by_item = {it["item"]: it for it in d["items"]}
        items_text = notice_items(q)
        topics = []
        for ti, t in enumerate(q["topics"], 1):
            its = []
            for ii, _ in enumerate(t["items"]):
                key = f"{ti}-{CIRC[ii]}"
                it = by_item[key]
                exs = []
                for ex in it.get("exchanges", []):
                    exs.append(
                        {
                            "kind": ex["kind"],
                            "question_speeches": [
                                {"start_line": ln, "end_line": sp[ln]["end_line"]} for ln in ex["question_lines"]
                            ],
                            "answers": [answer_out(a, file, sp) for a in ex["answers"]],
                        }
                    )
                its.append(
                    {
                        "item": key,
                        "question": items_text[key],
                        "status": it["status"],
                        "combined_with": it.get("combined_with"),
                        "match": it.get("match"),
                        "clue": it.get("clue"),
                        "note": it.get("note"),
                        "exchanges": exs,
                    }
                )
            topics.append({"title": t["title"], "items": its})
        out_q.append(
            {
                "questioner": name,
                "date": q["date"],
                "order": q["order"],
                "file": file,
                "topics": topics,
                "unmatched": [
                    {
                        "speeches": [
                            {"start_line": ln, "end_line": sp[ln]["end_line"], "marker": sp[ln]["marker"], "role": sp[ln]["role"]}
                            for ln in u["lines"]
                        ],
                        "reason": u["reason"],
                    }
                    for u in d.get("unmatched", [])
                ],
                "doubts": d.get("doubts", []),
                "irregular": d.get("irregular", []),
            }
        )
    data = {
        "_note": f"一般質問の答弁（{SESSION_LABEL}）。会議録（takayama/sources/kaigiroku/）から、答弁した人が言ったことだけを小項目ごとに要約した。summary の数字・固有名詞は会議録の文字のまま。sources[].text は会議録の発言をそのまま写したもの（画面には出さない）。answerer_role は役職だけで氏名は入れない。question は通告の文言のまま（ア イ ウは全角の空白でつなぐ）。kind: re は通告にない再質問への答弁。status: empty は会議録に該当のやり取りが見当たらない小項目。match: inferred は番号の言い方が無く中身と順番で当てはめたもの。",
        "_drafted_on": DRAFTED_ON,
        "session_slug": SESSION_SLUG,
        "questions": out_q,
    }
    OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"作りました: {OUT_JSON.relative_to(REPO_ROOT)}（{len(out_q)} 人）")


def main() -> None:
    args = sys.argv[1:]
    session = None
    if "--session" in args:
        i = args.index("--session")
        if i + 1 >= len(args):
            sys.exit(__doc__)
        session = args[i + 1]
        del args[i : i + 2]
    if not args:
        sys.exit(__doc__)
    cmd = args[0]
    if cmd == "check" and len(args) == 2:
        found = session_of_draft(Path(args[1]))
        if session is not None and session != found:
            sys.exit(f"--session {session} と下書きの場所の会期 {found} が食い違っています")
        use_session(found)
        cmd_check(args[1])
        return
    use_session(session or DEFAULT_SESSION)
    if cmd == "show" and len(args) == 2:
        cmd_show(args[1])
    elif cmd == "merge" and len(args) == 1:
        cmd_merge()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
