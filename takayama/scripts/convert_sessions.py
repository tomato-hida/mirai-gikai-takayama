#!/usr/bin/env python3
"""
定例会の議案 JSON（takayama/data/*.json）から、開発用 seed の TypeScript を生成する。

使い方（リポジトリ直下で。Windows では python、Codespaces では python3）:
    python takayama/scripts/convert_sessions.py
    python takayama/scripts/verify_seed.py      # 生成結果を JSON と照合する

生成先: packages/seed/main/takayama-data.generated.ts（手で編集しない）

方針:
- takayama/data/ にある会期の JSON をすべて読む。会期ごとに違う値は JSON（とファイル名）から取る。
- 文章・数字・固有名詞は JSON の値をそのまま使う。言い換え・追記はしない。
- 本文（content）は出典のリンク一覧だけ（summary の文章は入れない。文は上のカードに summary として1回だけ出る）。
- 区分（category）はタグにする。DB は変えない。
- 上程日・付託委員会・議決結果は、本文ではなく bills.status_note に「経過」の1行として入れる
  （例：「上程 2026年9月7日／付託 総務環境／結果 原案可決」）。3つとも無ければ空（null）。
- committee_id は使わない（委員会の行は作らない）。会派・賛否（vote_reading）・facts は入れない。
- 開発用データなので publish_status は published（外部に置く場合は draft に戻すこと）。
- 一般質問は `*.questions.json`（会期の JSON とは別。会期のデータとしては読まない）から general_questions を作る。
  答弁・答えた人・議席番号・原文は空。詳しくは convert_questions を見る。
- 委員会の審査は `takayama/committee/*.committee.json`（committee_tool.py merge でまとめたもの）から
  bill_committee_reviews を作る（議案ごとに1行。一括審査はまとまりの議案それぞれに同じ review と数の行、joint_key で束ねる）。
  行番号・unmatched・doubts・irregular・point_clue・答弁の late の印は落とす。詳しくは convert_committee_reviews を見る。
  請願の審査（shinsa.petition。令和5年6月の請願第1号）は review.petition に（答えの無い問い（unmatched）は話し手だけ運ぶ）、
  委員長の問い（merge が付ける chair_question の印）は尋ねた人の肩書「委員長」にする（2026-12-18、令和5年 第11段階）。
- 議案と一般質問の id（詳細ページの URL `/bills/<id>`・`/questions/<id>` に出る）は、中身から決まる UUID v5 にする
  （`pnpm seed` で入れ直しても URL が変わらないように）。名前は、議案が「bill:<会期の slug>:<議案番号>」、
  一般質問が「general_question:<会期の slug>:<通告の順番>」。通告の順番は、その会期の質問を
  日付とその日の順番で並べた通し番号（1から）。名前か id が重なったら止める。詳しくは stable_id を見る。

標準ライブラリだけで動く（Python 3.8 以上）。
"""

from __future__ import annotations

import json
import re
import sys
import uuid
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "takayama" / "data"
OUT_FILE = REPO_ROOT / "packages" / "seed" / "main" / "takayama-data.generated.ts"

# 詳細ページの URL に出る id（議案・一般質問）の名前空間（UUID v5）。一度決めたら変えない
# （変えると、公開したあとの議案・一般質問の URL が全部変わる）。verify_seed.py にも同じ値がある
ID_NAMESPACE = uuid.UUID("07f0ced4-7b34-445a-9221-e8f80482045e")


def stable_id(name: str) -> str:
    """名前から決まる id（UUID v5）。同じ名前からは何度でも同じ id、違う名前からは違う id になる。"""
    return str(uuid.uuid5(ID_NAMESPACE, name))


def bill_id_name(session_slug: str, bill_number: str) -> str:
    return f"bill:{session_slug}:{bill_number}"


def question_id_name(session_slug: str, notice_seq: int) -> str:
    return f"general_question:{session_slug}:{notice_seq}"


# 総括資料（全議案の概要）のファイル名に含まれる語。議案ごとの議案書ではないので pdf_url には使わない
# （12月分は 0812_00_gaiyou.pdf、9月分は 0809_gaiyou.pdf、5月臨時会は r8_3_gaiyourev.pdf、
#   令和7年度の当初予算の概要は 0702yosangaiyou2.pdf）
SUMMARY_PDF_MARK = "gaiyou"
# 令和7年5月より前は、概要の代わりに市長記者会見の資料を使っている。これも議案ごとの PDF ではない
# （「提出議案について」は 0108gian.pdf・0702gian.pdf、追加提出議案の資料は 070302_kisyakaiken_tuika.pdf）
PRESS_PDF_MARK = "kisyakaiken"
PRESS_PDF_NAME = re.compile(r"^\d{4}gian\.pdf$")
# 追加提出議案などの目次（令和7年6月の tsuikateisyutugian_mokuji.pdf）。これも議案ごとの PDF ではない
INDEX_PDF_MARK = "mokuji"

# JSON の status → DB の bill_status_enum（DB の値は増やさない）
#   reported（報告終了）       → reported
#   enacted（可決・認定・同意） → approved。認定・同意・原案可決の区別は status_note の「結果」で示す
#   rejected（請願の不採択）    → rejected。「不採択」は status_note の「結果」で示す
STATUS_MAP = {
    "introduced": "submitted",
    "reported": "reported",
    "enacted": "approved",
    "rejected": "rejected",
}

# 区分 → タグ。並び順は featured_priority（小さいほど先）。前の4つの順番は変えない
CATEGORY_ORDER = ["条例", "予算", "事件", "報告", "認定", "人事", "発議", "請願"]

PUBLISH_STATUS = "published"

BEGIN_MARK = "/* BEGIN_JSON */"
END_MARK = "/* END_JSON */"


def fail(message: str) -> None:
    print(f"エラー: {message}", file=sys.stderr)
    sys.exit(1)


def source_url(base: str, source: str) -> str:
    """https:// で始まるものはそのまま、それ以外（ファイル名）は _source_base と結合する。"""
    if source.startswith("https://"):
        return source
    if not base.endswith("/"):
        fail(f"_source_base が / で終わっていません: {base}")
    return base + source


def source_urls(base: str, sources: list[str]) -> list[str]:
    return [source_url(base, s) for s in sources]


def is_summary_pdf(source: str) -> bool:
    """概要・記者会見の資料・目次など、議案ごとの PDF ではない総括の資料か（ファイル名で見分ける。#page= は外して見る）。"""
    name = source.split("#", 1)[0].rstrip("/").rsplit("/", 1)[-1]
    return (
        SUMMARY_PDF_MARK in name
        or PRESS_PDF_MARK in name
        or INDEX_PDF_MARK in name
        or PRESS_PDF_NAME.match(name) is not None
    )


def format_date_ja(iso: str) -> str:
    """2026-09-07 → 2026年9月7日"""
    y, m, d = iso.split("-")
    return f"{int(y)}年{int(m)}月{int(d)}日"


def build_status_note(
    introduced_on: str | None, committee: str | None, result: str | None, result_steps: list | None = None
) -> str | None:
    """経過の1行。上程が null なら上程を省き、付託が null なら「付託 なし」。

    3つとも null（12月分）なら None（空のまま）。
    result_steps（閉会中の継続審査の議案だけ。令和6年9月の議第97・98号）があれば、
    「結果」は段ごとの結果と日を「→」でつなぐ（最後の段の結果は result と同じ）。
    """
    if introduced_on is None and committee is None and result is None:
        return None
    parts = []
    if introduced_on is not None:
        parts.append(f"上程 {format_date_ja(introduced_on)}")
    parts.append(f"付託 {committee if committee is not None else 'なし'}")
    if result_steps:
        parts.append("結果 " + format_result_steps(result_steps))
    elif result is not None:
        parts.append(f"結果 {result}")
    return "／".join(parts)


def format_result_steps(steps: list) -> str:
    """result_steps の段を「継続審査（2024年9月26日）→ 原案可決（2024年12月2日。…）」の形にする。"""
    out = []
    for step in steps:
        inner = format_date_ja(step["on"])
        if step.get("note"):
            inner += "。" + step["note"]
        out.append(f"{step['result']}（{inner}）")
    return " → ".join(out)


def source_label(source: str) -> str:
    """出典リンクの表示の文字。ファイル名はそのまま、https:// で始まるものは URL の最後の部分。"""
    if source.startswith("https://"):
        return source.rstrip("/").rsplit("/", 1)[-1]
    return source


def pick_pdf_url(sources: list[str], urls: list[str]) -> str | None:
    """議案の PDF を選ぶ。
    ① 概要 PDF 以外で https:// で始まらない（議案ごとのファイル名の）最初の出典
    ② それがなければ、概要 PDF 以外の最初の出典
    （上程議案一覧のような、全議案に共通の https:// の資料を避けるため）
    """
    candidates = [(s, u) for s, u in zip(sources, urls) if not is_summary_pdf(s)]
    for s, u in candidates:
        if not s.startswith("https://"):
            return u
    return candidates[0][1] if candidates else None


def build_content(sources: list[str], urls: list[str]) -> str:
    """出典のリンク一覧だけを Markdown で作る。
    summary の文章は入れない（詳細ページの上のカードに summary が出るので、入れると同じ文が2回出る）。"""
    links = "\n".join(f"- [{source_label(name)}]({url})" for name, url in zip(sources, urls))
    return f"## 出典\n\n{links}\n"


def convert_file(path: Path) -> tuple[dict, list[dict]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    session = raw["session"]
    # slug が JSON に無いとき（9月分）はファイル名を使う（12月分の slug もファイル名と同じ）
    slug = session.get("slug") or path.stem
    base = raw["_source_base"]

    # 会期の公式ページ：その会期の「提出議案」のページ（_source_page）
    council_url = raw.get("_source_page")

    session_out = {
        "name": session["name"],
        "slug": slug,
        "start_date": session["start_date"],
        "end_date": session.get("end_date"),
        "council_url": council_url,
        "is_active": False,  # あとで最新の会期だけ true にする
    }

    bills_out = []
    for bill in raw["bills"]:
        number = bill["bill_number"]
        status = STATUS_MAP.get(bill["status"])
        if status is None:
            fail(f"{path.name} {number}: 未対応の status「{bill['status']}」。STATUS_MAP に追加してください")
        if bill["category"] not in CATEGORY_ORDER:
            fail(f"{path.name} {number}: 未対応の category「{bill['category']}」。CATEGORY_ORDER に追加してください")

        introduced_on = bill.get("introduced_on")
        # 上程日があればその日、なければ開会日。9:00（日本時間）= 0:00（UTC）にして、
        # サーバーが UTC でも日本時間でも日付がずれないようにする
        published_at = f"{introduced_on or session['start_date']}T09:00:00+09:00"
        result_steps = bill.get("result_steps")
        if result_steps is not None:
            if (
                not isinstance(result_steps, list)
                or len(result_steps) < 2
                or any(set(st) - {"result", "on", "note"} or not st.get("result") or not st.get("on") for st in result_steps)
            ):
                fail(f"{path.name} {number}: result_steps の形が違います（{{result, on, note?}} を2つ以上）")
            if result_steps[-1]["result"] != bill.get("result"):
                fail(f"{path.name} {number}: result_steps の最後の結果が result と違います")
            if [st["on"] for st in result_steps] != sorted(st["on"] for st in result_steps):
                fail(f"{path.name} {number}: result_steps の日が順に並んでいません")
        status_note = build_status_note(introduced_on, bill.get("committee"), bill.get("result"), result_steps)

        sources = list(bill["sources"])
        urls = source_urls(base, sources)

        bills_out.append(
            {
                "id": stable_id(bill_id_name(slug, number)),
                "session_slug": slug,
                "bill_number": number,
                "name": bill["name"],
                "category": bill["category"],
                "status": status,
                "status_note": status_note,
                "publish_status": PUBLISH_STATUS,
                "published_at": published_at,
                "pdf_url": pick_pdf_url(sources, urls),
                "contents": {
                    "normal": {
                        "title": bill["normal"]["title"],
                        "summary": bill["normal"]["summary"],
                        "content": build_content(sources, urls),
                    },
                    "hard": {
                        # くわしい版の見出しは正式な件名
                        "title": bill["name"],
                        "summary": bill["hard"]["summary"],
                        "content": build_content(sources, urls),
                    },
                },
            }
        )
    return session_out, bills_out


# 一般質問の元データ（会期の JSON とは別のファイル。会期のデータとしては読まない）
QUESTIONS_SUFFIX = ".questions.json"

# 小項目をつなぐ文字、ア．イ．ウ．を親の小項目のあとにつなぐ文字
ITEM_JOINER = "／"
CHILD_JOINER = "　"


def join_items(items: list[dict]) -> str:
    """小項目を「／」でつなぐ。ア．イ．ウ．は親の小項目の文のあとに全角の空白を1つずつ入れてつなぐ。"""
    return ITEM_JOINER.join(
        CHILD_JOINER.join([item["text"], *item["children"]]) for item in items
    )


ANSWERS_DIR = REPO_ROOT / "takayama" / "answers"
EMPTY_NOTE = "会議録に該当のやり取りが見当たりません。"


def load_answers(slug: str) -> dict[str, dict]:
    """takayama/answers/*.answers.json から、その会期の答弁を議員名で引けるようにする（無ければ空）。"""
    out: dict[str, dict] = {}
    for p in sorted(ANSWERS_DIR.glob("*.answers.json")):
        raw = json.loads(p.read_text(encoding="utf-8"))
        if raw.get("session_slug") != slug:
            continue
        for q in raw["questions"]:
            if q["questioner"] in out:
                fail(f"{p.name}: {q['questioner']} の答弁が重なっています")
            out[q["questioner"]] = q
    return out


def build_exchanges(t: dict, answer_topic: dict) -> list[dict]:
    """大項目の中の、小項目ごとの「質問→答弁」。答弁は答えた人ごと、再質問への答弁は kind: re。"""
    items = answer_topic["items"]
    if len(items) != len(t["items"]):
        fail(f"答弁の小項目の数が通告と違います: {t['title']}")
    by_key = {it["item"]: it for it in items}
    out = []
    for it, src in zip(t["items"], items):
        question = CHILD_JOINER.join([src_text for src_text in [it["text"], *it["children"]]])
        if src["question"] != question:
            fail(f"答弁の question が通告と違います: {src['item']}")
        note = None
        if src["status"] == "empty":
            note = EMPTY_NOTE
        elif src["status"] == "combined":
            target = by_key[src["combined_with"]]["question"]
            head = target[:20] + ("…" if len(target) > 20 else "")
            note = f"「{head}」への答弁で、まとめて答えています。"
        answers = [
            {"answerer_role": a["answerer_role"], "answer_summary": a["summary"], "kind": ex["kind"]}
            for ex in src["exchanges"]
            for a in ex["answers"]
        ]
        out.append({"question": question, "status": src["status"], "note": note, "answers": answers})
    return out


def build_question_search_text(q: dict, answer_q: dict | None) -> str:
    """検索だけに使う文（画面には出さない）。議員名、大項目ごとに題名と通告の小項目の文、
    答弁があれば小項目ごとに答弁の要約を、改行でつなぐ。
    会議録の原文と、答弁した人の氏名は入れない（2026-12-09。答弁の原文は DB に入れない）。"""
    parts = [q["name"]]
    for ti, t in enumerate(q["topics"]):
        parts.append(t["title"])
        for it in t["items"]:
            parts.append(CHILD_JOINER.join([it["text"], *it["children"]]))
        if answer_q is not None:
            for ait in answer_q["topics"][ti]["items"]:
                for ex in ait["exchanges"]:
                    for a in ex["answers"]:
                        parts.append(a["summary"])
    return "\n".join(parts)


def convert_questions(path: Path, session_slugs: set[str]) -> list[dict]:
    """一般質問の JSON を general_questions の行に変換する。

    - session_day：質問の日を日付の順に 1・2・3…（一般質問の何日目か）
    - summary：「2026年9月14日・1番目。」＋大項目の題名を「／」でつないだもの
    - question_summary・block_summary：小項目を「／」でつないだもの（答弁は空）
    - source_url：通告の PDF の URL に #page=（PDF のページ）
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    slug = raw["session_slug"]
    if slug not in session_slugs:
        fail(f"{path.name}: 会期 {slug} がありません")
    dates = raw["question_dates"]
    if dates != sorted(dates) or len(set(dates)) != len(dates):
        fail(f"{path.name}: question_dates が日付の順になっていません")
    base_url = raw["source_url"]
    answers = load_answers(slug)

    # 通告の順番（id の名前に使う）：日付とその日の順番で並べた通し番号（1から）
    notice_seq = {
        (q["date"], q["order"]): i
        for i, q in enumerate(sorted(raw["questions"], key=lambda q: (q["date"], q["order"])), 1)
    }

    out = []
    seen: set[tuple[int, int]] = set()
    for q in raw["questions"]:
        if q["date"] not in dates:
            fail(f"{path.name} {q['name']}: 日付 {q['date']} が question_dates にありません")
        day = dates.index(q["date"]) + 1
        key = (day, q["order"])
        if key in seen:
            fail(f"{path.name}: {day}日目の{q['order']}番目が重なっています")
        seen.add(key)
        y, m, d = (int(x) for x in q["date"].split("-"))
        titles = ITEM_JOINER.join(t["title"] for t in q["topics"])
        aq = answers.get(q["name"])
        if aq is not None and len(aq["topics"]) != len(q["topics"]):
            fail(f"{q['name']}: 答弁の大項目の数が通告と違います")
        out.append(
            {
                "id": stable_id(question_id_name(slug, notice_seq[(q["date"], q["order"])])),
                "session_slug": slug,
                "question_type": "general",
                "questioner_name": q["name"],
                "questioner_party": q["party"],
                # 議席番号（通告書の文字版から。無ければ null）
                "questioner_number": q.get("seat"),
                "session_day": day,
                # 質問した日（通告の date。画面に日付として出す）
                "question_date": q["date"],
                "question_order": q["order"],
                "summary": f"{y}年{m}月{d}日・{q['order']}番目。{titles}",
                "topics": [
                    {
                        "title": t["title"],
                        "question_summary": join_items(t["items"]),
                        "answer_summary": "",
                        "answerer_role": "",
                        "answerer_name": "",
                        "block_summary": join_items(t["items"]),
                        **(
                            {"exchanges": build_exchanges(t, aq["topics"][ti])}
                            if aq is not None
                            else {}
                        ),
                    }
                    for ti, t in enumerate(q["topics"])
                ],
                # 答弁の原文は DB に入れない（列は残し、中身は null）。検索は search_text で
                "answer_raw_text": None,
                "search_text": build_question_search_text(q, aq),
                "source_url": f"{base_url}#page={q['pdf_page']}",
                "publish_status": PUBLISH_STATUS,
            }
        )
    return out


COMMITTEE_DIR = REPO_ROOT / "takayama" / "committee"
COMMITTEE_SUFFIX = ".committee.json"
# 委員会の順（委員会の一覧で、この順に並べる）。表に無い委員会は 9
COMMITTEE_ORDER = {
    "総務環境委員会": 1,
    "福祉文教委員会": 2,
    "産業建設委員会": 3,
    "予算決算特別委員会": 4,
    "高山駅西地区まちづくり構想に関する特別委員会": 5,
    "自治基本条例等及び総合計画に関する特別委員会": 6,
}
COMMITTEE_ORDER_OTHER = 9


def committee_counts(review: dict) -> dict:
    """review から一覧とカードの札に使う数を数える（verify_seed.py も同じ数え方で確かめる）。"""
    return {
        # 請願の審査（令和5年6月の請願第1号）は、審査の日の答えの無い問い（petition.unanswered）も質疑の数に入れる。
        # 参考人招致のやり取り（petition.hearing.exchanges）は入れない（別の数。画面と「AI で読む方へ」は review から数える）
        "exchange_count": len(review["exchanges"]) + len((review.get("petition") or {}).get("unanswered") or []),
        "point_count": len(review["points"]),
        "no_question_point_count": sum(1 for p in review["points"] if p["count"] == 0),
        "untouched_count": sum(1 for e in review["exchanges"] if e["untouched"] is not None),
        # 委員の発言だけを数える（討議の中の委員長の言葉 {chair: true, text} は数に入れない）
        "discussion_statement_count": sum(1 for x in review["discussion"]["statements"] if not x.get("chair")),
        # 審査の区切り（3月の議第28号）。区切りを持たない議案は 0
        "part_count": len(review.get("parts") or []),
    }
SPLIT_IINKAI_DIR = REPO_ROOT / "takayama" / "sources" / "iinkai" / "split"
QUOTE_IN = re.compile(r"「([^「」]+)」")


def quotes_of(text: str, where: str) -> list[str]:
    """「…」（70行）、「…」（71行）の形の文字列から、「」の中だけを並びのまま取り出す。"""
    found = QUOTE_IN.findall(text or "")
    if not found:
        fail(f"{where}: 「」の引用がありません")
    return found


def load_iinkai_split(f: str) -> dict:
    split = SPLIT_IINKAI_DIR / f.replace(".txt", ".speeches.json")
    if not split.exists():
        fail(f"委員会の記録の切り分け結果がありません: {split.relative_to(REPO_ROOT)}")
    return json.loads(split.read_text(encoding="utf-8"))


QUESTIONER_TITLES = ("委員", "副委員長")
# 委員長の問い（令和5年6月の総務環境 議第55号の262行。2026-12-18、令和5年 第11段階 F）：まとめたファイルのやり取りに
# chair_question: true の印（merge が表の chair_question_lines から付けたもの）があるときだけ、尋ねた人の肩書「委員長」を通す。
# 印の無いやり取りで尋ねた人が委員長なら、これまでどおり止まる
CHAIR_TITLE = "委員長"


def exchange_file(review: dict, e: dict) -> str:
    """やり取りの記録のファイル。区切りを持つ議案（3月の議第28号）は、そのやり取りの区切りの日の記録。
    連合審査会の議案（令和6年12月の議第100号。shinsa.rengou）は、連合審査会の記録。"""
    if review["shinsa"].get("rengou"):
        return review["shinsa"]["rengou"]["file"]
    for p in review["shinsa"].get("parts") or []:
        if p["no"] == e.get("part"):
            return p["file"]
    if review["shinsa"].get("parts"):
        fail(f"やり取り（区切り {e.get('part')}）の区切りがありません")
    return review["shinsa"]["file"]


def questioner_title(review: dict, e: dict, where: str) -> str:
    """やり取りの問いの発言の見出しから、尋ねた人の肩書（委員・副委員長）を決める（その区切りの日の記録で）。"""
    segs = {s["start_line"]: s for s in load_iinkai_split(exchange_file(review, e))["segments"] if s["kind"] == "speech"}
    titles = set()
    for ln in e["question_lines"]:
        sg = segs.get(ln)
        if not sg:
            fail(f"{where}: question_lines {ln} が発言の開始行ではありません")
        if sg["speaker"] != e["questioner"]:
            fail(f"{where}: {ln} 行の発言の人が尋ねた人「{e['questioner']}」と違います")
        titles.add(sg["role"])
    allowed = QUESTIONER_TITLES + ((CHAIR_TITLE,) if e.get("chair_question") is True else ())
    if len(titles) != 1 or next(iter(titles)) not in allowed:
        fail(f"{where}: 尋ねた人の肩書が {sorted(titles)}（委員・副委員長のどちらか1つのはず。委員長は表の chair_question_lines の問いだけ）")
    title = titles.pop()
    if e.get("chair_question") is True and title != CHAIR_TITLE:
        fail(f"{where}: chair_question の印があるのに、問いの見出しが委員長ではありません（{title}）")
    return title


def committee_members(review: dict) -> set[str]:
    """委員会の記録の冒頭の出席者の一覧から、議員（委員）の氏名（空白なし）を集める。"""
    names: set[str] = set()
    # 論点整理の回が無い委員会（予算決算特別委員会）は ronten が null なので、審査の記録だけ
    files = [review["ronten"]["file"]] if review.get("ronten") else []
    # 論点整理の回が2つある一括審査（令和7年6月の議第63・68・69号）は、もう1つの回の記録も合わせる
    files += [m["file"] for m in (review.get("ronten") or {}).get("more") or [] if m["file"] not in files]
    # 区切りを持つ議案（3月の議第28号）は、区切りの日の記録（2日分）も合わせる
    files += [p["file"] for p in review["shinsa"].get("parts") or [] if p["file"] not in files]
    # 連合審査会の議案（令和6年12月の議第100号）は、連合審査会の記録の出席者（2つの委員会の委員）も合わせる
    rg = review["shinsa"].get("rengou")
    if rg and rg["file"] not in files:
        files.append(rg["file"])
    if review["shinsa"]["file"] not in files:
        files.append(review["shinsa"]["file"])
    for f in files:
        split = SPLIT_IINKAI_DIR / f.replace(".txt", ".speeches.json")
        if not split.exists():
            fail(f"委員会の記録の切り分け結果がありません: {split.relative_to(REPO_ROOT)}")
        for r in json.loads(split.read_text(encoding="utf-8"))["roster"]:
            if r["group"] == "出席議員":
                names.add(r["name"].replace("　", ""))
    return names


def chair_of(e: dict, w: str) -> list[dict]:
    """やり取りの chair（[{line, text}]）→ [{position, text}]。行番号は落とし、問いとの前後だけを持つ。
    最初の問いの行より前は before、問いの行と問いの行の間は during。下書きに position: "after" があるもの
    （答弁のあとの委員長の言葉。3月の議第28号 812行）は after（答弁の最後の行より後）。
    position: "before_answer"（問いのあと・答弁の前。令和7年9月の認第1号 1109行）は before_answer。
    position: "between"（2つの答弁のあいだ。令和7年9月の認第1号 826・849・1307・1026行）は between で、
    行番号の代わりに、答弁の並びの中の位置 after_answer（その言葉より前にある答弁の数。1から、答弁の数より小さい）を持つ。
    1つの答弁の行の中に入る between（答弁の行の最初と最後のあいだ）は、2つの答弁のあいだにならないので止める。
    それ以外は変換が対応していない形。"""
    out = []
    qs = e["question_lines"]
    for c in e.get("chair") or []:
        if c.get("position") == "after":
            last = max([ln for a in e["answers"] for ln in a["lines"]] + list(qs))
            if not c["line"] > last:
                # late でない答弁のあとで、そのあとに late の答弁があるもの（令和6年3月の予算決算 議第40号 やり取り10 の
                # 234・238行。2026-12-17 追加）：画面では late の答弁の前に出すので、before_late と同じく between にする。
                # after_answer は、その言葉より後に始まる最初の late の答弁より前の答弁の数
                k = next((i for i, a in enumerate(e["answers"]) if a.get("late") and min(a["lines"]) > c["line"]), None)
                last_on_time = max([ln for a in e["answers"] if not a.get("late") for ln in a["lines"]] + list(qs))
                if k is None or k < 1 or not c["line"] > last_on_time or any(max(a["lines"]) > c["line"] for a in e["answers"][:k]):
                    fail(f"{w}: 答弁のあとの委員長の言葉（{c['line']} 行）が、最後の答弁より後ではありません")
                out.append({"position": "between", "after_answer": k, "text": c["text"]})
                continue
            pos = "after"
        elif c.get("position") == "before_answer":
            first = min(ln for a in e["answers"] if not a.get("late") for ln in a["lines"])
            if not max(qs) < c["line"] < first:
                fail(f"{w}: 答弁の前の委員長の言葉（{c['line']} 行）が、最後の問いと最初の答弁のあいだにありません")
            out.append({"position": "before_answer", "text": c["text"]})
            continue
        elif c.get("position") == "between":
            ans = [a for a in e["answers"] if not a.get("late")]
            if e["answers"][: len(ans)] != ans:
                fail(f"{w}: late の答弁が、ほかの答弁より前にあります（変換が対応していない形）")
            for a in ans:
                if min(a["lines"]) < c["line"] < max(a["lines"]):
                    fail(f"{w}: 答弁の途中の委員長の言葉（{c['line']} 行）が、1つの答弁の行の中にあります（2つの答弁のあいだにならない）")
            k = sum(1 for a in ans if max(a["lines"]) < c["line"])
            if not 1 <= k < len(ans) or not all(min(a["lines"]) > c["line"] for a in ans[k:]):
                fail(f"{w}: 答弁の途中の委員長の言葉（{c['line']} 行）が、2つの答弁のあいだにありません")
            out.append({"position": "between", "after_answer": k, "text": c["text"]})
            continue
        elif c.get("position") == "before_late":
            # late の答弁のすぐ前の言葉（令和6年9月の議第81号の121〜122行）：画面の形は between と同じ。
            # after_answer は、その late の答弁より前にある答弁の数（late の答弁は、言葉より後に始まる最初の答弁）
            k = next((i for i, a in enumerate(e["answers"]) if a.get("late") and min(a["lines"]) > c["line"]), None)
            if k is None or k < 1 or any(min(a["lines"]) > c["line"] for a in e["answers"][:k]):
                fail(f"{w}: late の答弁の前の委員長の言葉（{c['line']} 行）が、late の答弁の前にありません")
            out.append({"position": "between", "after_answer": k, "text": c["text"]})
            continue
        elif "position" in c:
            fail(f"{w}: 委員長の言葉の position が {c['position']}（下書きに書くのは after・before_answer・between・before_late だけ）")
        elif c["line"] < min(qs):
            pos = "before"
        elif min(qs) < c["line"] < max(qs):
            pos = "during"
        else:
            fail(f"{w}: 委員長の言葉（{c['line']} 行）が、最初の問いの前でも、問いと問いの間でもありません")
        out.append({"position": pos, "text": c["text"]})
    return out


AFTER_VOTE_KEYS = {"date", "file", "range", "opening", "statements", "decided"}
# 無くてよい項目：announced（採決の前の言葉）、next_day（翌日の言葉。令和6年3月の議第39号は持ち、令和5年9月の議第103号は持たない）、
# conveyed（同じ日に委員長が理事者に述べた言葉。令和5年9月の議第103号。2026-12-18 追加）
AFTER_VOTE_OPTIONAL_KEYS = {"announced", "next_day", "conveyed"}

# 委員間討議の発言の話し手の肩書（副委員長の ○ の発言に speaker_title: "副委員長" を持たせる。2026-12-18、令和5年 第7段階 F）を
# 付けない会期。前からの会期の review（委員間討議の中の副委員長の発言を「○○委員」と出している）を一字も変えないため、
# この形を入れる前にまとめたファイルがあった会期を並べる。新しい会期は足さない。
# 討議をするかを決めた所（proposal）と採決のあとの協議（after_vote）の発言は、どの会期でも肩書を付ける（前からの会期に副委員長の発言は無い）
DISCUSSION_TITLE_LEGACY_SESSIONS = {
    "reiwa5-12-teireikai",
    "reiwa6-03-teireikai",
    "reiwa6-06-teireikai",
    "reiwa6-09-teireikai",
    "reiwa6-12-teireikai",
    "reiwa7-03-teireikai",
    "reiwa7-06-teireikai",
    "reiwa7-09-teireikai",
    "reiwa7-12-teireikai",
    "reiwa8-03-teireikai",
    "reiwa8-06-teireikai",
    "reiwa8-09-teireikai",
}
VICE_CHAIR = "副委員長"


def member_speaker_title(f: str, lines: list[int], speaker: str, where: str) -> str | None:
    """委員の発言の始めの行（lines）の見出しから、話し手の肩書を決める。◆（委員）は None、副委員長の ○ は「副委員長」。
    ほかの見出し・話し手の違い・行によって肩書が違うものは止まる"""
    segs = {x["start_line"]: x for x in load_iinkai_split(f)["segments"] if x["kind"] == "speech"}
    titles = set()
    for ln in lines:
        sg = segs.get(ln)
        if not sg or sg.get("speaker") != speaker:
            fail(f"{where}: {ln} 行が {speaker} の発言の始めではありません")
        if sg["marker"] == "◆":
            titles.add(None)
        elif sg["marker"] == "○" and sg["role"] == VICE_CHAIR:
            titles.add(VICE_CHAIR)
        else:
            fail(f"{where}: {ln} 行の見出しが、委員（◆）でも副委員長の ○ でもありません")
    if len(titles) != 1:
        fail(f"{where}: 行によって話し手の肩書が違います")
    return titles.pop()


def build_after_vote(av: dict, members: set[str], where: str) -> dict:
    """採決のあとの協議（下書きの shinsa.after_vote。令和6年3月の予算決算 議第39号。2026-12-17 追加）→ review.after_vote。
    採決の前の委員長の言葉（announced）・始めの言葉（opening）・委員長の言葉・決まったこと（decided）・翌日の言葉は記録の字のまま、
    発言は話し手と要約。行番号・ファイルの名前・range は落とす。announced が無い下書きは空の配列。
    話し手が委員でないもの（議会事務局長）は、記録のその行の ◎ の見出しの役職であること"""
    w = f"{where} 採決のあとの協議"
    extra = set(av) - AFTER_VOTE_KEYS - AFTER_VOTE_OPTIONAL_KEYS
    if extra or not AFTER_VOTE_KEYS <= set(av):
        fail(f"{w}: 項目が {'・'.join(sorted(AFTER_VOTE_KEYS))}（と {'・'.join(sorted(AFTER_VOTE_OPTIONAL_KEYS))}）ではありません（今 {sorted(av)}）")
    segs = {s["start_line"]: s for s in load_iinkai_split(av["file"])["segments"] if s["kind"] == "speech"}
    statements = []
    for x in av["statements"]:
        if x.get("chair") is True:
            if set(x) != {"chair", "line", "text"}:
                fail(f"{w} 委員長の言葉: 項目が chair・line・text ではありません")
            statements.append({"chair": True, "text": x["text"]})
            continue
        if set(x) != {"no", "lines", "speaker", "summary"}:
            fail(f"{w} 発言{x.get('no')}: 項目が no・lines・speaker・summary ではありません")
        is_member = x["speaker"] in members
        title = None
        if not is_member:
            roles = {segs[ln]["role"] for ln in x["lines"] if ln in segs and segs[ln]["marker"] == "◎"}
            if roles != {x["speaker"]} or not all(ln in segs for ln in x["lines"]):
                fail(f"{w} 発言{x['no']}: 話し手「{x['speaker']}」が委員でも、記録のその行の ◎ の役職でもありません")
        else:
            # 副委員長の ○ の発言（令和5年9月の議第103号の358行）だけ、speaker_title を持つ（委員の ◆ は持たない）
            title = member_speaker_title(av["file"], x["lines"], x["speaker"], f"{w} 発言{x['no']}")
        statements.append(
            {"no": x["no"], "speaker": x["speaker"], "speaker_is_member": is_member, "summary": x["summary"], **({"speaker_title": title} if title else {})}
        )
    ann = av.get("announced") or []
    for x in ann:
        if set(x) != {"line", "text"}:
            fail(f"{w}: announced の項目が line・text ではありません")
    out = {
        "announced": [x["text"] for x in ann],
        "opening": av["opening"]["text"],
        "statements": statements,
        "decided": [x["text"] for x in av["decided"]],
    }
    cv = av.get("conveyed")
    if cv is not None:
        # 同じ日に委員長が理事者に述べた言葉（令和5年9月の議第103号の369行。2026-12-18 追加）。日と、記録の字のまま（行番号・ファイルは落とす）
        if set(cv) != {"date", "file", "words"} or not cv["words"] or any(set(x) != {"line", "text"} or not x["text"] for x in cv["words"]):
            fail(f"{w}: conveyed の項目が date・file・words（[{{line, text}}]）ではありません")
        if cv["date"] != av["date"] or cv["file"] != av["file"]:
            fail(f"{w}: conveyed の日か記録が、協議の日と違います")
        out["conveyed"] = {"date": cv["date"], "words": [x["text"] for x in cv["words"]]}
    nd = av.get("next_day")
    if nd is not None:
        # 翌日の言葉（令和6年3月の議第39号）。無い議案（令和5年9月の議第103号）は項目を持たない
        if set(nd) != {"date", "file", "words"}:
            fail(f"{w}: next_day の項目が date・file・words ではありません")
        out["next_day"] = {"date": nd["date"], "words": [{"role": x["role"], "text": x["text"]} for x in nd["words"]]}
    return out


PROPOSAL_KEYS = {"lines", "statements", "standing", "result"}
PROPOSAL_RESULTS = {"held": True, "not_held": False}


def build_proposal(pr: dict, f: str, members: set[str], held: bool, where: str) -> dict:
    """討議をするかを決めた所（下書きの shinsa.discussion.proposal。令和5年9月の議第83号・認第1号・認第5号。2026-12-18 追加）→
    review.discussion.proposal。委員（副委員長の ○ も）の発言は話し手と要約（副委員長は speaker_title）、委員長の言葉と起立の行
    （起立を求めた言葉・〔賛成者起立〕・結果の言葉）は記録の字のまま。行番号は落とす。result は discussion.held と食い違わないこと"""
    w = f"{where} 討議をするかを決めた所"
    if set(pr) != PROPOSAL_KEYS:
        fail(f"{w}: 項目が {'・'.join(sorted(PROPOSAL_KEYS))} ではありません（今 {sorted(pr)}）")
    if pr["result"] not in PROPOSAL_RESULTS or PROPOSAL_RESULTS[pr["result"]] is not held:
        fail(f"{w}: result「{pr['result']}」が、委員間討議の held（{held}）と食い違います")
    statements = []
    for x in pr["statements"]:
        if x.get("chair") is True:
            if set(x) != {"chair", "line", "text"}:
                fail(f"{w} 委員長の言葉: 項目が chair・line・text ではありません")
            statements.append({"chair": True, "text": x["text"]})
            continue
        if set(x) != {"no", "lines", "speaker", "summary"}:
            fail(f"{w} 発言{x.get('no')}: 項目が no・lines・speaker・summary ではありません")
        if x["speaker"] not in members:
            fail(f"{w} 発言{x['no']}: 発言した人「{x['speaker']}」が出席者の一覧の委員にいません")
        title = member_speaker_title(f, x["lines"], x["speaker"], f"{w} 発言{x['no']}")
        statements.append({"no": x["no"], "speaker": x["speaker"], "summary": x["summary"], **({"speaker_title": title} if title else {})})
    if not pr["standing"] or any(set(x) != {"line", "text"} or not x["text"] for x in pr["standing"]):
        fail(f"{w}: standing は [{{line, text}}]（1つ以上）")
    return {"statements": statements, "standing": [x["text"] for x in pr["standing"]], "result": pr["result"]}


# 請願の審査（まとめたファイルの shinsa.petition。令和5年6月の福祉文教 請願第1号。2026-12-18、令和5年 第11段階 F）
PETITION_KEYS = {"introducers", "opening", "close", "result", "hearing", "ronten_more_statements"}
PETITION_HEARING_KEYS = {"date", "file", "range", "opening", "explanation", "exchanges", "unmatched", "greetings", "closing"}
PETITION_RESULTS = ("採択", "不採択")
# 答えた人の種類（話し手の札）。請願者には名前を付けない。紹介議員には議員の氏名（speaker）を付ける
PETITIONER = "請願者（参考人）"
INTRODUCER = "紹介議員"
# 下書きの紹介議員の答えの role（「紹介議員（坂下美千代委員）」）。種類と氏名に分けて運ぶ
INTRODUCER_ROLE = re.compile(r"紹介議員（(.+)委員）")
# 請願者の発言の見出しの役職（記録の ◎ の見出し）
WITNESS_ROLE = "参考人"


def speech_starts(f: str) -> dict[int, dict]:
    return {x["start_line"]: x for x in load_iinkai_split(f)["segments"] if x["kind"] == "speech"}


def petition_answer(a: dict, f: str, introducers: list[str], w: str) -> dict:
    """請願の審査の答え（下書きの {lines, role, summary}）→ {role, summary}（請願者）か {role: "紹介議員", speaker, summary}（紹介議員）。
    行は記録のその種類の発言の始め（請願者は ◎ 参考人、紹介議員は表の紹介議員の ◆）。請願者の氏名は運ばない"""
    if set(a) != {"lines", "role", "summary"} or not a["summary"]:
        fail(f"{w} 答え: 項目が lines・role・summary ではありません")
    segs = speech_starts(f)
    if a["role"] == PETITIONER:
        if not all(ln in segs and segs[ln]["marker"] == "◎" and segs[ln]["role"] == WITNESS_ROLE for ln in a["lines"]):
            fail(f"{w} 答え: 行が請願者（◎ {WITNESS_ROLE}）の発言の始めではありません")
        return {"role": PETITIONER, "summary": a["summary"]}
    m = INTRODUCER_ROLE.fullmatch(a["role"])
    if not m or m.group(1) not in introducers:
        fail(f"{w} 答え: 話し手「{a['role']}」が請願者（参考人）でも紹介議員でもありません")
    name = m.group(1)
    if not all(ln in segs and segs[ln]["marker"] == "◆" and segs[ln]["speaker"] == name for ln in a["lines"]):
        fail(f"{w} 答え: 行が紹介議員（{name}）の ◆ の発言の始めではありません")
    return {"role": INTRODUCER, "speaker": name, "summary": a["summary"]}


def petition_unanswered(xs: list[dict], f: str, members: set[str], w: str) -> list[dict]:
    """答えの無い発言・問い（下書きの unmatched {lines, speaker?, reason}）→ [{speaker, speaker_is_member}]。
    話し手は記録の見出しから決める（委員の ◆ は氏名、請願者の ◎ は「請願者（参考人）」。氏名は運ばない）。reason（こちらの注記）は落とす"""
    segs = speech_starts(f)
    out = []
    for x in xs:
        sg = [segs.get(ln) for ln in x["lines"]]
        if not sg or not all(sg):
            fail(f"{w} 答えの無い発言 {x['lines']}: 行が発言の始めではありません")
        if all(y["marker"] == "◆" for y in sg) and len({y["speaker"] for y in sg}) == 1 and sg[0]["speaker"] in members:
            sp, is_member = sg[0]["speaker"], True
        elif all(y["marker"] == "◎" and y["role"] == WITNESS_ROLE for y in sg):
            sp, is_member = PETITIONER, False
        else:
            fail(f"{w} 答えの無い発言 {x['lines']}: 委員の ◆ でも請願者の ◎ でもありません")
        if x.get("speaker") is not None and x["speaker"] != sp:
            fail(f"{w} 答えの無い発言 {x['lines']}: speaker「{x['speaker']}」が記録の見出しと違います")
        out.append({"speaker": sp, "speaker_is_member": is_member})
    return out


def petition_result_in(result: str, line: str) -> bool:
    """採決の最後の行に結果の字があるか。「採択」は「不採択」の中の字でなく、それだけで（不採択の行を採択と読まない）。"""
    return bool(result) and result in line.replace("不採択", "") if result == "採択" else bool(result) and result in line


def build_petition(sh: dict, members: set[str], where: str) -> dict:
    """請願の審査（下書きの shinsa.petition と shinsa.unmatched）→ review.petition。
    字のままの欄（委員長の言葉）は字だけ、要約は話し手と要約。行番号・ファイル・range・reason・挨拶の欄（greetings）は落とす。
    参考人招致のやり取りは、審査の日の質疑（review.exchanges）とは別に持つ（質疑の数に入れない）。
    審査の日の答えの無い問い（shinsa.unmatched）は unanswered（質疑の数に入れる）"""
    w = f"{where} 請願の審査"
    pt = sh["petition"]
    if set(pt) != PETITION_KEYS:
        fail(f"{w}: 項目が {'・'.join(sorted(PETITION_KEYS))} ではありません（今 {sorted(pt)}）")
    if pt["result"] not in PETITION_RESULTS:
        fail(f"{w}: result「{pt['result']}」が {'・'.join(PETITION_RESULTS)} のどれでもありません")
    intro = list(pt["introducers"])
    if not intro or any(x not in members for x in intro):
        fail(f"{w}: 紹介議員が出席者の一覧の委員にいません")
    hr = pt["hearing"]
    if set(hr) != PETITION_HEARING_KEYS:
        fail(f"{w} 参考人招致: 項目が {'・'.join(sorted(PETITION_HEARING_KEYS))} ではありません（今 {sorted(hr)}）")
    hf = hr["file"]
    if not hf.startswith(hr["date"] + "_"):
        fail(f"{w} 参考人招致: 記録のファイルの日が {hr['date']} ではありません")
    ex = hr["explanation"]
    if set(ex) != {"lines", "speaker", "summary"} or ex["speaker"] != PETITIONER or not ex["summary"]:
        fail(f"{w} 参考人招致の説明: 項目か話し手が違います")
    hsegs = speech_starts(hf)
    if not all(ln in hsegs and hsegs[ln]["marker"] == "◎" and hsegs[ln]["role"] == WITNESS_ROLE for ln in ex["lines"]):
        fail(f"{w} 参考人招致の説明: 行が請願者（◎ {WITNESS_ROLE}）の発言の始めではありません")
    hex_ = []
    for e in hr["exchanges"]:
        we = f"{w} 参考人招致のやり取り{e.get('no')}"
        if set(e) != {"no", "questioner", "question_lines", "question_summary", "answers"} or not e["question_summary"] or not e["answers"]:
            fail(f"{we}: 項目が no・questioner・question_lines・question_summary・answers ではないか、空です")
        if e["questioner"] not in members:
            fail(f"{we}: 尋ねた人「{e['questioner']}」が出席者の一覧の委員にいません")
        titles = set()
        for ln in e["question_lines"]:
            sg = hsegs.get(ln)
            if not sg or sg["speaker"] != e["questioner"]:
                fail(f"{we}: {ln} 行が尋ねた人の発言の始めではありません")
            titles.add(sg["role"])
        if len(titles) != 1 or next(iter(titles)) not in QUESTIONER_TITLES:
            fail(f"{we}: 尋ねた人の肩書が {sorted(titles)}（委員・副委員長のどちらか1つのはず）")
        hex_.append(
            {
                "no": e["no"],
                "questioner": e["questioner"],
                "questioner_title": titles.pop(),
                "question": e["question_summary"],
                "answers": [petition_answer(a, hf, intro, we) for a in e["answers"]],
            }
        )
    if [x["no"] for x in hex_] != list(range(1, len(hex_) + 1)):
        fail(f"{w} 参考人招致のやり取り: no が1から順ではありません")
    for key in ("opening", "closing"):
        if not hr[key] or any(set(x) != {"line", "text"} or not x["text"] for x in hr[key]):
            fail(f"{w} 参考人招致の {key}: [{{line, text}}]（1つ以上）ではありません")
    for x in hr["greetings"]:
        # 挨拶の欄（数えない・画面に出さない）。形だけ確かめて落とす
        if set(x) != {"lines", "speaker"}:
            fail(f"{w} 参考人招致の挨拶の欄: 項目が lines・speaker ではありません")
    rms = []
    for x in pt["ronten_more_statements"]:
        if set(x) != {"no", "lines", "speaker", "summary"} or x["speaker"] not in members or not x["summary"]:
            fail(f"{w} 2回目の論点整理の発言{x.get('no')}: 項目が違うか、話し手が委員ではありません")
        rms.append({"no": x["no"], "speaker": x["speaker"], "summary": x["summary"]})
    if not pt["opening"] or any(set(x) != {"line", "text"} or not x["text"] for x in pt["opening"]):
        fail(f"{w} 審査の日の始めの言葉: [{{line, text}}]（1つ以上）ではありません")
    cl = pt["close"]
    if set(cl) != {"line", "text"} or not cl["text"]:
        fail(f"{w} 質疑の終わりの言葉: {{line, text}} ではありません")
    return {
        "result": pt["result"],
        "introducers": intro,
        "hearing": {
            "date": hr["date"],
            "opening": [x["text"] for x in hr["opening"]],
            "explanation": {"role": PETITIONER, "summary": ex["summary"]},
            "exchanges": hex_,
            "unanswered": petition_unanswered(hr["unmatched"], hf, members, f"{w} 参考人招致"),
            "closing": [x["text"] for x in hr["closing"]],
        },
        "ronten_more_statements": rms,
        "opening": [x["text"] for x in pt["opening"]],
        "unanswered": petition_unanswered(sh.get("unmatched") or [], sh["file"], members, f"{w} 審査の日"),
        "close": cl["text"],
    }


def bill_name_paren(name: str) -> str | None:
    """件名の終わりのかっこの中（「指定管理者の指定について（飛騨たかね工房　ほか2施設）」→「飛騨たかね工房　ほか2施設」。
    かっこの中のかっこはそのまま：「…について（パスカル清見（道の駅付帯施設））」→「パスカル清見（道の駅付帯施設）」）。無ければ None"""
    i = name.find("（")
    if i < 0 or not name.endswith("）"):
        return None
    inner = name[i + 1 : -1]
    depth = 0
    for ch in inner:
        depth += {"（": 1, "）": -1}.get(ch, 0)
        if depth < 0:
            return None
    return inner if inner and depth == 0 else None


def build_about_bills(r: dict, where: str, bill_names: dict[str, str] | None) -> tuple[list[list[str] | None], dict | None]:
    """どの議案についての問いか（まとめたファイルのやり取りの about_bills。令和5年12月の指定管理者の一括審査2つ。2026-12-18 追加）。
    やり取りごとの札（議案番号の配列。札の無いやり取りは None）と、review の about_bills（札が1つも無ければ None）を返す。
    review の about_bills は {labels: {議案番号: 件名のかっこの中}（まとまりの議案の順）, tagged: [札のあるやり取りの札を記録の順に]}。
    labels は、ほかの議案についての問いの札（「議第143号（飛騨たかね工房　ほか2施設）についての問い」）に使う。
    tagged は、画面の側で議案ごとの数を数えるため（会期ごとの入口。review の中の1つの値だけを引く）。clue は落とす"""
    nums = list(r["bill_numbers"])
    tags: list[list[str] | None] = []
    for e in r["shinsa"]["exchanges"]:
        w = f"{where} やり取り{e.get('no')}"
        if "about_bills" not in e:
            tags.append(None)
            continue
        ab = e["about_bills"]
        # merge は札の無いもの（null・bills が空）を落とすので、まとめたファイルの項目は {bills（1つ以上）, clue} だけ
        if not isinstance(ab, dict) or set(ab) != {"bills", "clue"} or not ab["bills"] or not ab["clue"]:
            fail(f"{w}: about_bills は {{bills（1つ以上）, clue}} の形だけ（今 {ab!r}）")
        bills = list(ab["bills"])
        if len(nums) < 2:
            fail(f"{w}: about_bills は一括審査のまとまりだけが持てます")
        if not set(bills) <= set(nums) or len(set(bills)) != len(bills) or bills != [n for n in nums if n in bills]:
            fail(f"{w}: about_bills の議案 {bills} が、まとまりの議案の中に、まとまりの順で重ならずにありません")
        tags.append(bills)
    if not any(tags):
        return tags, None
    labels: dict[str, str] = {}
    for n in nums:
        name = (bill_names or {}).get(n)
        paren = bill_name_paren(name) if name else None
        if not paren:
            fail(f"{where}: about_bills の札に使う、{n} の件名のかっこの中がありません（件名 {name!r}）")
        labels[n] = paren
    return tags, {"labels": labels, "tagged": [x for x in tags if x]}


def build_committee_review(r: dict, where: str, bill_names: dict[str, str] | None = None) -> tuple[dict, str]:
    """下書き1件 → 画面に出す形（review）と、検索だけに使う文（search_text）。
    bill_names は、この会期の議案番号 → 件名（どの議案についての問いかの札がある一括審査だけが使う）。"""
    sh = r["shinsa"]
    exchanges_src = sh["exchanges"]
    members = committee_members(r)

    def questioners_of(es: list[dict]) -> list[str]:
        return list(dict.fromkeys(e["questioner"] for e in es))

    points = []
    rt = r.get("ronten")
    for p in (rt["points"] if rt else []):
        es = [e for e in exchanges_src if p["no"] in (e.get("points") or [])]
        related = []
        for x in p.get("related") or []:
            related.append(
                {"speaker": x["speaker"], "speaker_is_member": x["speaker"] in members, "quote": x["quote"]}
            )
        points.append(
            {
                "no": p["no"],
                "text": p["text"],
                "missing": p.get("missing"),
                "count": len(es),
                "questioners": questioners_of(es),
                "related": related,
            }
        )
    others = [e for e in exchanges_src if not e.get("points")]

    # 論点整理の回が2つある審査（下書きの ronten.more）だけ：回ごとの日・議案・委員長のまとめの全文（ronten_rounds）と、
    # 論点ごとの回の番号（round。1から）を持つ。ほかの審査の review は変えない（項目を足さない）。
    # - 令和7年6月の議第63・68・69号：一括審査のまとまりの議案の論点整理が2つの回に分かれている。
    #   1つ目の回の議案は、まとまりの議案から ronten.more の議案を引いたもの
    # - 令和6年12月の議第106号（2026-12-16 追加）：同じ議案の論点整理の回が2つ（12月11日にやり直し）。
    #   ronten.more の議案がまとまりの議案と同じときは、どの回の議案もまとまりの議案
    # - 令和6年12月の議第100号（2026-12-16 追加）：別の委員会の論点整理の回（ronten.more の committee）。
    #   回と論点に committee（委員会の名前。1つ目の回は審査の委員会）を持つ。同じ日の回は、委員会が違えばよい
    # 回ごとに本会議の質疑の言葉が違う（議第106号の2つ目の回は言葉が無い、議第100号は委員会ごとに違う）ときだけ、
    # 回に honkaigi_shitsugi（文か null）を持つ。review の honkaigi_shitsugi は1つ目の回のまま
    rounds = None
    more = (rt or {}).get("more") or []
    if more:
        more_bills = [n for m in more for n in m["bill_numbers"]]
        if all(list(m["bill_numbers"]) == list(r["bill_numbers"]) for m in more):
            main_bills = list(r["bill_numbers"])
        else:
            main_bills = [n for n in r["bill_numbers"] if n not in more_bills]
            if not main_bills or len(set(more_bills)) != len(more_bills) or not set(more_bills) < set(r["bill_numbers"]):
                fail(f"{where}: ronten.more の議案が、まとまりの議案と合いません")
        with_committee = any("committee" in m for m in more)
        if with_committee and not all(m.get("committee") for m in more):
            fail(f"{where}: ronten.more の committee が、回によってあったり無かったりします")
        hs = [(x.get("honkaigi_shitsugi") or {}).get("text") for x in [rt, *more]]
        per_round_honkaigi = len(set(hs)) != 1
        rounds = [{"date": rt["date"], "bills": main_bills, "sources": [x["text"] for x in rt["sources"]]}]
        if with_committee:
            rounds[0]["committee"] = r["committee"]
        round_of: dict[int, int] = {}
        for i, m in enumerate(more, start=2):
            rd = {"date": m["date"], "bills": list(m["bill_numbers"]), "sources": [x["text"] for x in m["sources"]]}
            if with_committee:
                rd["committee"] = m["committee"]
            rounds.append(rd)
            for no in m["point_nos"]:
                if no in round_of:
                    fail(f"{where}: 論点{no} が2つの回にあります")
                round_of[no] = i
        if per_round_honkaigi:
            for rd, h in zip(rounds, hs):
                rd["honkaigi_shitsugi"] = h
        # 同じ日の回は、委員会か議案が違えばよい（令和5年12月の総務環境 議第106〜108号：12月6日に1件ずつ3回。2026-12-18）
        if len({(x["date"], x.get("committee"), tuple(x["bills"])) for x in rounds}) != len(rounds):
            fail(f"{where}: 論点整理の回の日・委員会・議案が重なっています")
        nos = {p["no"] for p in points}
        if not set(round_of) <= nos:
            fail(f"{where}: ronten.more の point_nos に、論点に無い番号があります")
        for p in points:
            p["round"] = round_of.get(p["no"], 1)
            if with_committee:
                # 論点の委員会（その論点を出した論点整理の回の委員会）。下書きの論点の committee と合うこと
                want = rounds[p["round"] - 1]["committee"]
                got = next(x.get("committee") for x in rt["points"] if x["no"] == p["no"])
                if got != want:
                    fail(f"{where}: 論点{p['no']} の委員会「{got}」が、論点整理の回の委員会「{want}」と違います")
                p["committee"] = want
    elif any("committee" in x for x in (rt["points"] if rt else [])):
        fail(f"{where}: 別の委員会の論点整理の回が無いのに、論点が committee を持っています")

    about_tags, about_bills = build_about_bills(r, where, bill_names)
    # 請願の審査（令和5年6月の請願第1号）だけ：答えは紹介議員（種類と氏名に分ける）。ほかの議案の答弁は前のまま
    petition_intro = list(sh["petition"]["introducers"]) if sh.get("petition") else None
    exchanges = []
    for e, about_tag in zip(exchanges_src, about_tags):
        w = f"{where} {'区切り' + str(e['part']) + ' ' if 'part' in e else ''}やり取り{e['no']}"
        if e.get("question_quote"):
            question, is_quote = e["question_quote"], True
        else:
            question, is_quote = e["question_summary"], False
        if not question:
            fail(f"{w}: 問いがありません")
        if e["questioner"] not in members:
            fail(f"{w}: 尋ねた人「{e['questioner']}」が出席者の一覧の委員にいません")
        u = e.get("untouched")
        untouched = None
        if isinstance(u, list):
            # 6月の下書きは1つだけの配列で持つ（3月は dict）。2つ以上は変換が対応していない形
            if len(u) > 1:
                fail(f"{w}: untouched が2つ以上あります（変換が対応していない形）")
            u = u[0] if u else None
        if u:
            # later（あとのやり取りで答えた行。6月の議第46号 やり取り10）は行番号なので、画面には出さず落とす
            if u.get("kind") != "はい・いいえ":
                fail(f"{w}: untouched の kind が「はい・いいえ」ではありません")
            untouched = {"asked": quotes_of(u["asked"], w), "answered": quotes_of(u["answered"], w)}
        ex = {
            # 区切りを持つ議案は、no を議案を通した番号（seq）、part_no を区切りの中の番号にする
            "no": e["seq"] if "part" in e else e["no"],
            "questioner": e["questioner"],
            "questioner_title": questioner_title(r, e, w),
            "points": list(e.get("points") or []),
            "question": question,
            "question_is_quote": is_quote,
            # 審査の日と別の日の委員会での答弁（下書きの source_date。令和7年12月の議第111号の12月17日の訂正）だけ、date を持つ
            # 同じ日の記録の、議案の範囲の外の答弁（令和6年3月の産業建設 議第6号の421行。source_file がやり取りの記録と同じ）は
            # date を持たない（要約の頭に日付を付けない。2026-12-17 追加）
            "answers": [
                petition_answer(a, exchange_file(r, e), petition_intro, w)
                if petition_intro is not None
                else {
                    "role": a["role"],
                    "summary": a["summary"],
                    **({"date": a["source_date"]} if a.get("source_date") and a.get("source_file") != exchange_file(r, e) else {}),
                }
                for a in e["answers"]
            ],
            "untouched": untouched,
        }
        if "part" in e:
            ex["part"] = e["part"]
            ex["part_no"] = e["no"]
        if sh.get("rengou"):
            # 連合審査会の議案（令和6年12月の議第100号）だけ：問いをした委員の委員会。ほかの議案は項目を持たない
            if not e.get("questioner_committee"):
                fail(f"{w}: 連合審査会のやり取りに questioner_committee がありません")
            ex["questioner_committee"] = e["questioner_committee"]
        elif "questioner_committee" in e:
            fail(f"{w}: 連合審査会でない議案のやり取りが questioner_committee を持っています")
        chair = chair_of(e, w)
        if chair:
            # 質疑の途中の委員長の言葉（9月から）。無いやり取りは項目を持たない（3月・6月の review は変えない）
            ex["chair"] = chair
        if about_tag:
            # どの議案についての問いか（令和5年12月の指定管理者の一括審査2つ）の札。札の無いやり取りと、ほかの審査は項目を持たない
            ex["about_bills"] = about_tag
        exchanges.append(ex)

    dis = sh["discussion"]
    statements = []
    for x in dis.get("statements") or []:
        if x.get("chair") is True:
            # 委員間討議の中の委員長の言葉（3月の予算決算 議第29・33号から）。行番号は落とし、委員の発言と記録の順に並べる。
            # 委員の発言と見分けるため chair: true を持つ（no・speaker は持たない）
            if set(x) != {"chair", "line", "text"}:
                fail(f"{where} 委員間討議の委員長の言葉: 項目が chair・line・text ではありません")
            statements.append({"chair": True, "text": x["text"]})
            continue
        if x["speaker"] not in members:
            fail(f"{where} 委員間討議{x['no']}: 発言した人「{x['speaker']}」が出席者の一覧の委員にいません")
        st = {"no": x["no"], "speaker": x["speaker"], "summary": x["summary"]}
        if r["session"] not in DISCUSSION_TITLE_LEGACY_SESSIONS:
            # 副委員長の ○ の発言（令和5年9月の議第103号の333行）だけ speaker_title を持つ。前からの会期は付けない（review を変えない）
            title = member_speaker_title(sh["file"], x["lines"], x["speaker"], f"{where} 委員間討議{x['no']}")
            if title:
                st["speaker_title"] = title
        statements.append(st)
    review = {
        "joint_bills": list(r["bill_numbers"]),
        # 論点整理の回があって、本会議の質疑の言葉が記録に無い議案（令和7年3月の福祉文教 議第12号）は null のまま
        "honkaigi_shitsugi": rt["honkaigi_shitsugi"]["text"] if rt and rt.get("honkaigi_shitsugi") else None,
        # 論点整理の回が2つある一括審査は、回の順に、どの回のまとめもつなぐ（検索と、回を分けない読み方のため）
        "ronten_sources": [x for rd in rounds for x in rd["sources"]] if rounds else ([x["text"] for x in rt["sources"]] if rt else []),
        "discussion": {
            "held": bool(dis["held"]),
            "quotes": [x["text"] for x in dis["quotes"]],
            "statements": statements,
            "closing": dis["closing"]["text"] if dis.get("closing") else None,
            # 討議をするかを起立で決めた所（令和5年9月の議第83号・認第1号・認第5号から）。無い議案は項目を持たない（前の review は変えない）
            **({"proposal": build_proposal(dis["proposal"], sh["file"], members, bool(dis["held"]), where)} if dis.get("proposal") else {}),
        },
        "results": [x["text"] for x in sh["results"]],
        # 採決のあとの理事者の発言（令和7年3月の産業建設 議第32〜34号の shinsa.after）。役職と要約だけ（行番号は落とす）。無い議案は空
        "after": [{"role": x["role"], "summary": x["summary"]} for x in sh.get("after") or []],
        "points": points,
    }
    if rounds:
        review["ronten_rounds"] = rounds
    # 議案の結果でない採決（令和6年12月の議第100号の継続審査の採決。下書きの results の bill_result: false と kind）がある議案だけ：
    # results と同じ並びで、議案の結果でない採決の kind（議案の結果は null）。ほかの議案は項目を持たない
    kinds = []
    for x in sh["results"]:
        if "bill_result" in x or "kind" in x:
            if x.get("bill_result") is not False or not x.get("kind"):
                fail(f"{where}: 結果の bill_result・kind の形が違います（bill_result: false と kind の組だけ）")
            kinds.append(x["kind"])
        else:
            kinds.append(None)
    if any(kinds):
        review["result_kinds"] = kinds
    rg = sh.get("rengou")
    if rg:
        # 連合審査会の議案（令和6年12月の議第100号）だけ：連合審査会の名前と日、委員会の審査の日の
        # 説明を省いた言葉・質疑が無かった言葉（記録の字のまま。行番号と記録のファイル名は落とす）
        if sh.get("explanation") is not None or sh.get("no_question") is not None:
            fail(f"{where}: 連合審査会の議案の shinsa.explanation・no_question は null のはず")
        se, nw = sh.get("skipped_explanation"), sh.get("no_question_words")
        if not (se and se.get("text") and nw and nw.get("text")):
            fail(f"{where}: 連合審査会の議案に、説明を省いた言葉か質疑が無かった言葉がありません")
        review["rengou"] = {
            "name": rg["name"],
            "date": rg["date"],
            "skipped_explanation": se["text"],
            "no_question_words": nw["text"],
        }
    elif sh.get("skipped_explanation") or sh.get("no_question_words"):
        fail(f"{where}: 連合審査会でない議案が skipped_explanation・no_question_words を持っています")
    kz = sh.get("keizoku")
    if kz:
        # 閉会中の継続審査になった議案（令和6年9月の議第97・98号）だけ：本会議で継続審査に決した日と言葉、委員長が述べた言葉、
        # 本会議の採決の会期と日と言葉（記録の字のまま。行番号と記録のファイル名は落とす）
        review["keizoku"] = {
            "decision": {"date": kz["decision"]["date"], "text": kz["decision"]["text"]},
            "chair_words": [{"date": x["date"], "text": x["text"]} for x in kz["chair_words"]],
            "vote": {"date": kz["vote"]["date"], "session": kz["vote"]["session"], "text": kz["vote"]["text"]},
        }
    ca = sh.get("chair_after")
    if ca:
        # 採決のあとの委員長の言葉（令和6年9月の議第97・98号・議第91号・認第1号から）。記録の字のまま、記録の順（行番号は落とす）。
        # 無い議案は項目を持たない
        review["chair_after"] = [x["text"] for x in ca]
    av = sh.get("after_vote")
    if av:
        review["after_vote"] = build_after_vote(av, members, where)
    if points:
        # 論点が無い議案は「論点のほか」も無いので other を持たない
        review["other"] = {"count": len(others), "questioners": questioners_of(others)}
    review["exchanges"] = exchanges
    if about_bills:
        # どの議案についての問いかの札がある一括審査（令和5年12月の指定管理者の2つ）だけ。ほかの審査の review は変えない
        review["about_bills"] = about_bills
    if sh.get("petition"):
        # 請願の審査（令和5年6月の請願第1号。2026-12-18）だけ。ほかの審査の review は変えない（項目を足さない）
        if sh.get("explanation") is not None:
            fail(f"{where}: 請願の審査の shinsa.explanation は null のはず（理事者の説明が無い）")
        rpt = build_petition(sh, members, where)
        if not rpt["result"] or not petition_result_in(rpt["result"], sh["results"][-1]["text"]):
            fail(f"{where}: 請願の審査の result「{rpt['result']}」が、採決の最後の行の字にありません")
        review["petition"] = rpt
    nq = sh.get("no_question")
    if nq:
        # 質疑が0問の議案だけ、委員長の言葉（「質疑はないようですので」）を持つ（行番号は落とす）。3月の分は持たない
        if exchanges:
            fail(f"{where}: やり取りがあるのに no_question があります")
        review["no_question"] = nq["text"]
    elif not exchanges:
        fail(f"{where}: やり取りが無いのに no_question（委員長の言葉）がありません")
    if not rt:
        # 論点整理の回が無い委員会だけ、印を持つ（論点・委員長のまとめ・本会議の質疑は空）。常任委員会の review は変えない
        review["has_ronten"] = False
    if sh.get("parts"):
        # 区切りを持つ議案（3月の議第28号）だけ：審査の方法（委員長の言葉の全文）と、区切りの一覧。
        # 区切りの open・close の文、range、行番号、seq_range、doubts・irregular・unmatched、説明の中身は入れない
        review["method"] = r["overall"]["method"]["text"]
        review["parts"] = []
        for p in sh["parts"]:
            es = [x for x in exchanges if x["part"] == p["no"]]
            pnq = p.get("no_question")
            if es and pnq:
                fail(f"{where} 区切り{p['no']}: やり取りがあるのに no_question があります")
            if not es and not pnq:
                fail(f"{where} 区切り{p['no']}: やり取りが無いのに no_question（委員長の言葉）がありません")
            rp = {
                "no": p["no"],
                "label": p["label"],
                "date": p["date"],
                "explainers": [x["role"] for x in p["explanation"]],
                "exchange_count": len(es),
                "questioners": questioners_of(es),
            }
            if pnq:
                # 質疑が無い区切り（令和7年3月の議第40号の区切り7）だけ、委員長の言葉を持つ（行番号は落とす）
                rp["no_question"] = pnq["text"]
            review["parts"].append(rp)

    search: list[str] = [review["method"]] if review.get("method") else []
    search.extend(review["ronten_sources"])
    parts = search
    # 請願の審査（ある議案だけ）：参考人招致の委員長の言葉、請願者の説明の要約、やり取り（尋ねた委員・問い・答えた人の種類（紹介議員は氏名も）・要約）、
    # 終わりの委員長の言葉、2回目の論点整理の委員の発言（氏名と要約）、審査の日の始めの委員長の言葉の順。質疑を終える言葉は、やり取りのあと
    rpt = review.get("petition")
    if rpt:
        hr = rpt["hearing"]
        parts.extend(hr["opening"])
        parts.extend([hr["explanation"]["role"], hr["explanation"]["summary"]])
        for e in hr["exchanges"]:
            parts.extend([e["questioner"], e["question"]])
            for a in e["answers"]:
                parts.extend([a["role"], *([a["speaker"]] if "speaker" in a else []), a["summary"]])
        parts.extend(hr["closing"])
        for x in rpt["ronten_more_statements"]:
            parts.extend([x["speaker"], x["summary"]])
        parts.extend(rpt["opening"])
    # 討議をするかを決めた所（ある議案だけ）：委員の氏名と要約・委員長の言葉を記録の順に、そのあとに起立の行の字。委員間討議の発言より前
    rpr = review["discussion"].get("proposal")
    if rpr:
        for x in rpr["statements"]:
            if x.get("chair"):
                parts.append(x["text"])
                continue
            parts.append(x["speaker"])
            parts.append(x["summary"])
        parts.extend(rpr["standing"])
    for x in statements:
        if x.get("chair"):
            parts.append(x["text"])
            continue
        parts.append(x["speaker"])
        parts.append(x["summary"])
    for p in points:
        parts.append(p["text"])
        if p["missing"]:
            parts.append(p["missing"])
        parts.extend(x["quote"] for x in p["related"])
    # 採決のあとの委員長の言葉（ある議案だけ）。継続審査の言葉は、画面の注記に日と会期だけを出すので、検索には入れない
    parts.extend(review.get("chair_after") or [])
    # 採決のあとの協議（ある議案だけ。令和6年3月の議第39号）：発言の要約（話し手と要約、委員長の言葉）と、決まったことの字
    rav = review.get("after_vote")
    if rav:
        for x in rav["statements"]:
            if x.get("chair"):
                parts.append(x["text"])
                continue
            parts.append(x["speaker"])
            parts.append(x["summary"])
        parts.extend(rav["decided"])
        # 同じ日に委員長が理事者に述べた言葉（ある議案だけ。令和5年9月の議第103号）
        parts.extend((rav.get("conveyed") or {}).get("words") or [])
    labels = {p["no"]: p["label"] for p in review.get("parts") or []}
    for e in exchanges:
        if e.get("part") in labels and e.get("part_no") == 1:
            # 区切りの名前は、その区切りの最初のやり取りの前に
            parts.append(labels[e["part"]])
        parts.append(e["questioner"])
        parts.extend(c["text"] for c in e.get("chair") or [])
        parts.append(e["question"])
        for a in e["answers"]:
            parts.append(a["role"])
            # 紹介議員の答え（請願の審査だけ）は、種類のあとに氏名
            if "speaker" in a:
                parts.append(a["speaker"])
            parts.append(a["summary"])
    if rpt:
        parts.append(rpt["close"])
    return review, "\n".join(parts)


def convert_committee_reviews(bill_keys: set[tuple[str, str]] | dict[tuple[str, str], str]) -> list[dict]:
    """takayama/committee/*.committee.json → bill_committee_reviews の行（会期の slug と議案番号が鍵）。
    bill_keys は (会期の slug, 議案番号) の組。dict（組 → 件名）なら、どの議案についての問いかの札に件名のかっこの中を使う"""
    out: list[dict] = []
    seen: set[tuple[str, str, str]] = set()
    for path in sorted(COMMITTEE_DIR.glob(f"*{COMMITTEE_SUFFIX}")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        slug = raw["session_slug"]
        for r in raw["reviews"]:
            nums = r.get("bill_numbers") or []
            where = f"{path.name} {r['committee']} {'・'.join(nums)}"
            if not nums:
                fail(f"{where}: bill_numbers が空です")
            if r.get("session") != slug:
                fail(f"{where}: session が {slug} ではありません")
            names = {n: bill_keys[(slug, n)] for n in nums if (slug, n) in bill_keys} if isinstance(bill_keys, dict) else None
            review, search_text = build_committee_review(r, where, names)
            # 一括審査は、まとまりの議案それぞれに同じ review と同じ数の行を作る。1件だけの議案は joint_key が null
            joint_key = "・".join(nums) if len(nums) > 1 else None
            for n in nums:
                if (slug, n) not in bill_keys:
                    fail(f"{where}: 会期と議案番号の組の議案がありません（{n}）")
                key = (slug, n, r["committee"])
                if key in seen:
                    fail(f"{where}: 同じ議案・委員会の審査が重なっています（{n}）")
                seen.add(key)
                out.append(
                    {
                        "session_slug": slug,
                        "bill_number": n,
                        "committee_name": r["committee"],
                        "joint_key": joint_key,
                        "ronten_date": r["ronten"].get("date") if r.get("ronten") else None,
                        # 区切りを持つ議案は区切りの日（2日）
                        "shinsa_dates": list(r["shinsa"].get("dates") or [r["shinsa"]["date"]]),
                        "review": review,
                        "search_text": search_text,
                        **committee_counts(review),
                        "committee_order": COMMITTEE_ORDER.get(r["committee"], COMMITTEE_ORDER_OTHER),
                    }
                )
    return out


MEMBERS_FILE = REPO_ROOT / "takayama" / "data" / "members" / "members.json"
MEMBERS_OUT_FILE = REPO_ROOT / "web" / "src" / "features" / "members" / "shared" / "members-data.generated.ts"
MEMBERS_BEGIN = "/* BEGIN_MEMBERS_JSON */"
MEMBERS_END = "/* END_MEMBERS_JSON */"


def bill_number_sort_key(n: str) -> tuple:
    """議案番号の並び（web の compareBillNumber と同じ：議第を先に、数字は数として）"""
    m = re.match(r"^(.*?)第(\d+)号", n)
    if not m:
        return (2, n, 10**9, n)
    return (0 if m[1] == "議" else 1, m[1], int(m[2]), n)


def member_committee_years(members: dict, name: str) -> list[dict]:
    """正副委員長の報告の年ごとに、その年の常任委員会の所属と、委員長・副委員長の印"""
    out = []
    for c in members["committee_chairs"]:
        assigned = next(
            s["committees"]
            for s in members["standing_committees"]
            if s["from"] <= c["from"] and (s["until"] is None or c["from"] < s["until"])
        )
        for cname, ms in assigned.items():
            if name in ms:
                roles = c["committees"][cname]
                role = "委員長" if roles["委員長"] == name else "副委員長" if roles["副委員長"] == name else None
                out.append({"from": c["from"], "until": c["until"], "committee": cname, "role": role})
    return out


def build_members_index(sessions: list[dict], bills: list[dict], committee_reviews: list[dict], general_questions: list[dict]) -> dict:
    """議員の表（data/members/members.json）と、議員ごとの委員会の問いの索引（web の生成物に入れる）。
    問いの数え方はサイトと同じ：やり取り（review.exchanges）の問いをした人に1つ。請願の審査の、審査の日の答えの無い問い
    （petition.unanswered）も、その人の問いに数える（exchange_count と同じ）。一括審査は、まとまりで1回。
    請願の参考人招致のやり取り（petition.hearing.exchanges）は別の数（hearing）。
    委員間討議で発言したか（discussion.statements の委員の発言）は印だけ。問いが0でも、委員間討議で発言した議案は入れる
    （questions 0・discussion true。議員 第2段階。問いをした議案の数には入れない）"""
    members = json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
    names = [m["name"] for m in members["members"]]
    bill_id = {(b["session_slug"], b["bill_number"]): b["id"] for b in bills}
    start = {s["slug"]: s["start_date"] for s in sessions}

    groups: dict[tuple[str, str, str], dict] = {}
    for r in committee_reviews:
        key = (r["session_slug"], r["joint_key"] or r["bill_number"], r["committee_name"])
        if key not in groups:
            groups[key] = r
    per: dict[str, list[dict]] = {n: [] for n in names}
    total = 0
    for (slug, _, committee), r in groups.items():
        rv = r["review"]
        # 一括審査は joint_key（議案番号を「・」でつないだもの）。1件だけの議案は joint_key が null
        nums = r["joint_key"].split("・") if r["joint_key"] else [r["bill_number"]]
        asked: dict[str, int] = {}
        for e in rv["exchanges"]:
            asked[e["questioner"]] = asked.get(e["questioner"], 0) + 1
        pet = rv.get("petition") or {}
        for u in pet.get("unanswered") or []:
            asked[u["speaker"]] = asked.get(u["speaker"], 0) + 1
        hearing: dict[str, int] = {}
        for e in (pet.get("hearing") or {}).get("exchanges") or []:
            hearing[e["questioner"]] = hearing.get(e["questioner"], 0) + 1
        spoke = {x["speaker"] for x in rv["discussion"]["statements"] if not x.get("chair")}
        if sum(asked.values()) != r["exchange_count"]:
            fail(f"議員の索引：{slug} {committee} {'・'.join(nums)} の問いの数 {sum(asked.values())} が exchange_count {r['exchange_count']} と違います")
        total += r["exchange_count"]
        for n in sorted(set(asked) | set(hearing) | spoke):
            if n not in per:
                fail(f"議員の索引：問いをした人・委員間討議で発言した人「{n}」が議員の表にありません（{slug} {committee}）")
            if asked.get(n, 0) == 0 and hearing.get(n, 0) == 0 and n not in spoke:
                continue
            per[n].append(
                {
                    "session": slug,
                    "committee": committee,
                    "committee_order": r["committee_order"],
                    "bills": [{"id": bill_id[(slug, x)], "number": x} for x in sorted(nums, key=bill_number_sort_key)],
                    "questions": asked.get(n, 0),
                    "hearing_questions": hearing.get(n, 0),
                    "discussion": n in spoke,
                }
            )
    want = sum(r["exchange_count"] for r in groups.values())
    if total != want or sum(e["questions"] for es in per.values() for e in es) != want:
        fail(f"議員の索引：問いの合計が会期ごとの質疑の数（{want}）と合いません")
    for es in per.values():
        es.sort(key=lambda e: (-int(start[e["session"]].replace("-", "")), e["committee_order"], bill_number_sort_key(e["bills"][0]["number"])))
    # 断り書きの案B（「議長の間に一般質問をした議長はいません」）が記録と合うか。議長だった期間
    # （選挙の日から次の選挙の日の前まで）に、その議員の一般質問の日があれば数える。0 のときだけ画面に出す
    chair_questions = [
        f"{q['questioner_name']} {q['question_date']}"
        for p in members["presiding"]
        if p["role"] == "議長"
        for q in general_questions
        if q["questioner_name"] == p["name"] and p["elected_on"] <= q["question_date"] and (p["until"] is None or q["question_date"] < p["until"])
    ]
    return {
        "term_label": members["term_label"],
        # いまの会派の出典（市の会派別名簿。2026-12-30）。PDF の写しは入れない
        "party_roster": {k: members["party_roster"][k] for k in ("title", "as_of", "page_url", "pdf_url")},
        "chair_general_questions": len(chair_questions),
        "covered_sessions": sorted({r["session_slug"] for r in committee_reviews}, key=lambda x: start[x], reverse=True),
        "exchange_total": want,
        "members": [
            {
                "seat": m["seat"],
                "name": m["name"],
                # 辞職の日（議員 第3段階）。辞職していない人は null。理由は持たない
                "resigned_on": (m.get("resigned") or {}).get("date"),
                # いまの会派（会派別名簿の字）。辞職した人は null。parties は通告のときの会派
                "party": m.get("party"),
                "parties": m["parties"],
                "presiding": [{"role": p["role"], "from": p["elected_on"], "until": p["until"]} for p in members["presiding"] if p["name"] == m["name"]],
                "committees": member_committee_years(members, m["name"]),
                "reviews": [{k: v for k, v in e.items() if k != "committee_order"} for e in per[m["name"]]],
            }
            for m in members["members"]
        ],
    }


def write_members_index(index: dict) -> None:
    body = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
    ts = f"""// このファイルは自動生成です。手で編集しないでください。
// 生成元: takayama/data/members/members.json（議員の表）、takayama/committee/*.committee.json（委員会の審査）
// 生成方法: python takayama/scripts/convert_sessions.py（Codespaces では python3）
// 照合方法: python takayama/scripts/verify_seed.py
// 議案の名前・会期の名前・一般質問は入れていない（DB から読む）。議案の id は seed の議案の id と同じ（UUID v5）

import type {{ MembersData }} from "./types";

export const membersData: MembersData = {MEMBERS_BEGIN} {body} {MEMBERS_END};
"""
    MEMBERS_OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    MEMBERS_OUT_FILE.write_text(ts, encoding="utf-8", newline="\n")


MAYOR_OUT_FILE = REPO_ROOT / "web" / "src" / "features" / "mayor" / "server" / "mayor-answers.generated.ts"
MAYOR_BEGIN = "/* BEGIN_MAYOR_JSON */"
MAYOR_END = "/* END_MAYOR_JSON */"
# 答えた人の役職が、この字とちょうど同じ答弁だけ（「副市長」「市長公室長」などは入れない）
MAYOR_ROLE = "市長"


def load_referrals() -> dict[str, dict]:
    """会期ごとの、委員会に付託された議案の番号と、議決の結果がまだ1つも無い会期かどうか（data/*.json から）。"""
    out: dict[str, dict] = {}
    for path in sorted(DATA_DIR.glob("*.json")):
        if path.name.endswith(QUESTIONS_SUFFIX):
            continue
        raw = json.loads(path.read_text(encoding="utf-8"))
        out[raw["session"].get("slug") or path.stem] = {
            "referred": {b["bill_number"] for b in raw["bills"] if b.get("committee")},
            "undecided": all(not b.get("result") for b in raw["bills"]),
        }
    return out


def mayor_topic_answers(topic: dict, answer_topic: dict, where: str) -> list[dict]:
    """一般質問の大項目の中の、市長の答弁。others は、同じ問い（通告の小項目への始めの問い、または再質問1つ）に、
    市長のほかの人も続けて答えているか。seed の行は、小項目の中の問いの切れ目（main と re、re と re）を持たないので、answers/ の切れ目で見る"""
    if len(topic["exchanges"]) != len(answer_topic["items"]):
        fail(f"市長の索引：{where} の小項目の数が、answers/ と違います")
    out = []
    for ex, item in zip(topic["exchanges"], answer_topic["items"]):
        others = [any(a["answerer_role"] != MAYOR_ROLE for a in src["answers"]) for src in item["exchanges"] for _ in src["answers"]]
        if [a["answer_summary"] for a in ex["answers"]] != [a["summary"] for src in item["exchanges"] for a in src["answers"]]:
            fail(f"市長の索引：{where} の答弁の並びが、answers/ と違います")
        for a, o in zip(ex["answers"], others):
            if a["answerer_role"] == MAYOR_ROLE:
                out.append({"summary": a["answer_summary"], "re": a["kind"] == "re", "others": o})
    return out


def build_mayor_index(sessions: list[dict], bills: list[dict], committee_reviews: list[dict], general_questions: list[dict], referrals: dict[str, dict]) -> dict:
    """市長の答弁のページ（/mayor）の索引。役職が「市長」とちょうど同じ答弁の要約を、会期（新しい順）ごとに並べる。
    要約は seed に入る字のまま（書き直さない）。委員会は、市長が答えた問いごとに、問いの要約と、その市長の答弁。要約1つを1と数える。一括審査は、まとまりで1つ（議案の名前を並べる）。

    入っている・いないの印（0と「まだ」を取り違えないため）：
    - question_state：loaded（答弁が入っている）／pending（通告だけ）／none（通告が無い）
    - committee_state：loaded（付託された議案の審査が全部入っている）／partial（一部だけ）／
      pending（まだ。付託の記録も結果も無い会期を含む）／none（付託された議案が無い）"""
    bill_of = {(b["session_slug"], b["bill_number"]): b for b in bills}
    out: list[dict] = []
    for s in sorted(sessions, key=lambda x: x["start_date"], reverse=True):
        slug = s["slug"]
        qs = sorted((q for q in general_questions if q["session_slug"] == slug), key=lambda q: (q["question_date"], q["question_order"]))
        loaded = [q for q in qs if any("exchanges" in t for t in q["topics"])]
        if loaded and len(loaded) != len(qs):
            fail(f"市長の索引：{slug} の一般質問に、答弁の入っているものと、いないものがあります")
        questions = []
        raw_answers = load_answers(slug)
        for q in loaded:
            topics = []
            for t, answer_topic in zip(q["topics"], raw_answers[q["questioner_name"]]["topics"], strict=True):
                answers = mayor_topic_answers(t, answer_topic, f"{slug} {q['questioner_name']}")
                if answers:
                    topics.append({"title": t["title"], "answers": answers})
            if topics:
                questions.append(
                    {"id": q["id"], "date": q["question_date"], "order": q["question_order"], "questioner": q["questioner_name"], "topics": topics}
                )

        rows = [r for r in committee_reviews if r["session_slug"] == slug]
        groups: dict[tuple[str, str], dict] = {}
        for r in rows:
            groups.setdefault((r["committee_name"], r["joint_key"] or r["bill_number"]), r)
        reviews = []
        for r in sorted(
            groups.values(),
            key=lambda r: (r["committee_order"], r["committee_name"], min(bill_number_sort_key(n) for n in (r["joint_key"] or r["bill_number"]).split("・"))),
        ):
            exchanges = []
            for e in r["review"]["exchanges"]:
                answers = []
                for a in e["answers"]:
                    if a["role"] != MAYOR_ROLE:
                        continue
                    if a.get("date"):
                        fail(f"市長の索引：{slug} {r['committee_name']} {r['bill_number']} に、別の日の委員会での市長の答弁があります（画面に日付を出す形がまだ無い）")
                    answers.append(a["summary"])
                if not answers:
                    continue
                if not e["question"] or not e["questioner"]:
                    fail(f"市長の索引：{slug} {r['committee_name']} {r['bill_number']} の問い{e['no']}に、問いの要約か委員の名前がありません")
                ex = {
                    "questioner": e["questioner"],
                    "questioner_title": e["questioner_title"],
                    "question": e["question"],
                    "question_is_quote": e["question_is_quote"],
                    "answers": answers,
                    "others": any(a["role"] != MAYOR_ROLE for a in e["answers"]),
                }
                # 議案のページで問いに付く札（連合審査会の委員の委員会・どの議案についての問いか）。あるものだけ
                if e.get("questioner_committee"):
                    ex["questioner_committee"] = e["questioner_committee"]
                if e.get("about_bills"):
                    ex["about_bills"] = {"bills": e["about_bills"], "labels": r["review"]["about_bills"]["labels"]}
                exchanges.append(ex)
            if exchanges:
                nums = sorted((r["joint_key"] or r["bill_number"]).split("・"), key=bill_number_sort_key)
                reviews.append(
                    {
                        "committee": r["committee_name"],
                        "dates": r["shinsa_dates"],
                        "bills": [{"id": bill_of[(slug, n)]["id"], "number": n, "name": bill_of[(slug, n)]["name"]} for n in nums],
                        "exchanges": exchanges,
                    }
                )

        referred = referrals[slug]["referred"]
        reviewed = {r["bill_number"] for r in rows}
        if reviewed - referred:
            fail(f"市長の索引：{slug} に、付託の記録が無いのに委員会の審査がある議案があります（{'・'.join(sorted(reviewed - referred))}）")
        if referred and reviewed == referred:
            committee_state = "loaded"
        elif reviewed:
            committee_state = "partial"
        elif referred or referrals[slug]["undecided"]:
            committee_state = "pending"
        else:
            committee_state = "none"
        out.append(
            {
                "slug": slug,
                "question_state": "loaded" if loaded else "pending" if qs else "none",
                "question_answers": sum(len(t["answers"]) for q in questions for t in q["topics"]),
                "committee_state": committee_state,
                "referred_bills": len(referred),
                "reviewed_bills": len(reviewed),
                "committee_answers": sum(len(e["answers"]) for r in reviews for e in r["exchanges"]),
                "questions": questions,
                "reviews": reviews,
            }
        )
    return {"sessions": out}


def write_mayor_index(index: dict) -> None:
    body = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
    ts = f"""// このファイルは自動生成です。手で編集しないでください。
// 生成元: takayama/answers/*.answers.json（一般質問の答弁）、takayama/committee/*.committee.json（委員会の審査）、takayama/data/*.json
// 生成方法: python takayama/scripts/convert_sessions.py（Codespaces では python3）
// 照合方法: python takayama/scripts/verify_seed.py
// 役職が「市長」とちょうど同じ答弁の要約と、委員会はその問いの要約。others は、同じ問いに市長のほかの人も答えている印。字は seed に入るものと同じ。会期の名前は入れていない（DB から読む）
// 要約の字が入って大きいので、サーバーの側だけで読む（"use client" の部品から読むと、ビルドが止まる）
import "server-only";
import type {{ MayorData }} from "../shared/types";

export const mayorData: MayorData = {MAYOR_BEGIN} {body} {MAYOR_END};
"""
    MAYOR_OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    MAYOR_OUT_FILE.write_text(ts, encoding="utf-8", newline="\n")


def main() -> None:
    files = [p for p in sorted(DATA_DIR.glob("*.json")) if not p.name.endswith(QUESTIONS_SUFFIX)]
    if not files:
        fail(f"{DATA_DIR} に JSON がありません")

    sessions: list[dict] = []
    bills: list[dict] = []
    for path in files:
        s, b = convert_file(path)
        if any(x["slug"] == s["slug"] for x in sessions):
            fail(f"会期の slug が重複しています: {s['slug']}")
        sessions.append(s)
        bills.extend(b)

    # 議案番号は DB で「会期と番号の組」で一意（空文字以外）。
    # 高山市は暦年ごとに番号を1から振り直すので、会期が違えば同じ番号でもよい。
    # 同じ会期の中で番号が重なったら止める
    seen: set[tuple[str, str]] = set()
    for b in bills:
        key = (b["session_slug"], b["bill_number"])
        if key in seen:
            fail(f"議案番号が同じ会期の中で重複しています: {b['bill_number']}（{b['session_slug']}）")
        seen.add(key)

    # 最新（開会日が最も新しい）会期だけを is_active にする
    latest = max(sessions, key=lambda s: s["start_date"])
    for s in sessions:
        s["is_active"] = s is latest

    used = {b["category"] for b in bills}
    tags = [
        {
            "label": c,
            "description": f"区分「{c}」の議案",
            "featured_priority": i + 1,
        }
        for i, c in enumerate(CATEGORY_ORDER)
        if c in used
    ]

    general_questions: list[dict] = []
    for path in sorted(DATA_DIR.glob(f"*{QUESTIONS_SUFFIX}")):
        general_questions.extend(convert_questions(path, {s["slug"] for s in sessions}))

    committee_reviews = convert_committee_reviews({(b["session_slug"], b["bill_number"]): b["name"] for b in bills})

    # 議案・一般質問の id（UUID v5）が重なったら止める（名前が重なったときも、ここで止まる）
    ids_seen: dict[str, str] = {}
    for kind, rows in (("議案", bills), ("一般質問", general_questions)):
        for r in rows:
            where = f"{kind} {r['session_slug']} {r.get('bill_number') or r.get('questioner_name')}"
            if r["id"] in ids_seen:
                fail(f"id が重なっています: {where} と {ids_seen[r['id']]}（{r['id']}）")
            ids_seen[r["id"]] = where

    data = {
        "sessions": sessions,
        "tags": tags,
        "bills": bills,
        "generalQuestions": general_questions,
        "committeeReviews": committee_reviews,
    }
    body = json.dumps(data, ensure_ascii=False, indent=2)

    ts = f"""// このファイルは自動生成です。手で編集しないでください。
// 生成元: takayama/data/*.json（*.questions.json は一般質問）、takayama/committee/*.committee.json（委員会の審査）
// 生成方法: python takayama/scripts/convert_sessions.py（Codespaces では python3）
// 照合方法: python takayama/scripts/verify_seed.py

import type {{ Database }} from "@mirai-gikai/supabase";

type Enums = Database["public"]["Enums"];

export interface TakayamaSeedSession {{
  name: string;
  slug: string;
  start_date: string;
  end_date: string | null;
  council_url: string | null;
  is_active: boolean;
}}

export interface TakayamaSeedTag {{
  label: string;
  description: string;
  featured_priority: number;
}}

export interface TakayamaSeedBillContent {{
  title: string;
  summary: string;
  content: string;
}}

export interface TakayamaSeedBill {{
  /** 詳細ページの URL に出る id。UUID v5（名前「bill:<会期の slug>:<議案番号>」）。入れ直しても変わらない */
  id: string;
  session_slug: string;
  bill_number: string;
  name: string;
  category: string;
  status: Enums["bill_status_enum"];
  status_note: string | null;
  publish_status: Enums["bill_publish_status"];
  published_at: string;
  pdf_url: string | null;
  contents: Record<Enums["difficulty_level_enum"], TakayamaSeedBillContent>;
}}

export interface TakayamaSeedGeneralQuestionAnswer {{
  answerer_role: string;
  answer_summary: string;
  kind: "main" | "re";
}}

export interface TakayamaSeedGeneralQuestionExchange {{
  question: string;
  status: "answered" | "empty" | "combined";
  note: string | null;
  answers: TakayamaSeedGeneralQuestionAnswer[];
}}

export interface TakayamaSeedGeneralQuestionTopic {{
  title: string;
  question_summary: string;
  answer_summary: string;
  answerer_role: string;
  answerer_name: string;
  block_summary: string;
  exchanges?: TakayamaSeedGeneralQuestionExchange[];
}}

export interface TakayamaSeedGeneralQuestion {{
  /** 詳細ページの URL に出る id。UUID v5（名前「general_question:<会期の slug>:<通告の順番>」）。入れ直しても変わらない */
  id: string;
  session_slug: string;
  question_type: "general" | "representative";
  questioner_name: string;
  questioner_party: string | null;
  questioner_number: number | null;
  session_day: number;
  question_date: string;
  question_order: number;
  summary: string;
  topics: TakayamaSeedGeneralQuestionTopic[];
  source_url: string;
  answer_raw_text: null;
  search_text: string;
  publish_status: "draft" | "published";
}}

export interface TakayamaSeedCommitteeRelated {{
  speaker: string;
  speaker_is_member: boolean;
  quote: string;
}}

export interface TakayamaSeedCommitteePoint {{
  no: number;
  text: string;
  missing: string | null;
  count: number;
  questioners: string[];
  related: TakayamaSeedCommitteeRelated[];
  round?: number;
  committee?: string;
}}

export interface TakayamaSeedCommitteeExchange {{
  no: number;
  questioner: string;
  questioner_title: "委員" | "副委員長" | "委員長";
  points: number[];
  question: string;
  question_is_quote: boolean;
  answers: {{ role: string; summary: string; date?: string; speaker?: string }}[];
  untouched: {{ asked: string[]; answered: string[] }} | null;
  chair?: {{ position: "before" | "during" | "after" | "before_answer" | "between"; after_answer?: number; text: string }}[];
  part?: number;
  part_no?: number;
  questioner_committee?: string;
  about_bills?: string[];
}}

export interface TakayamaSeedCommitteePart {{
  no: number;
  label: string;
  date: string;
  explainers: string[];
  exchange_count: number;
  questioners: string[];
  no_question?: string;
}}

export interface TakayamaSeedCommitteeReview {{
  session_slug: string;
  bill_number: string;
  committee_name: string;
  joint_key: string | null;
  ronten_date: string | null;
  shinsa_dates: string[];
  review: {{
    joint_bills: string[];
    honkaigi_shitsugi: string | null;
    ronten_sources: string[];
    discussion: {{
      held: boolean;
      quotes: string[];
      statements: ({{ no: number; speaker: string; summary: string; speaker_title?: "副委員長" }} | {{ chair: true; text: string }})[];
      closing: string | null;
      proposal?: {{
        statements: ({{ no: number; speaker: string; summary: string; speaker_title?: "副委員長" }} | {{ chair: true; text: string }})[];
        standing: string[];
        result: "held" | "not_held";
      }};
    }};
    results: string[];
    after: {{ role: string; summary: string }}[];
    points: TakayamaSeedCommitteePoint[];
    other?: {{ count: number; questioners: string[] }};
    exchanges: TakayamaSeedCommitteeExchange[];
    no_question?: string;
    has_ronten?: false;
    method?: string;
    parts?: TakayamaSeedCommitteePart[];
    ronten_rounds?: {{ date: string; bills: string[]; sources: string[]; committee?: string; honkaigi_shitsugi?: string | null }}[];
    result_kinds?: (string | null)[];
    rengou?: {{ name: string; date: string; skipped_explanation: string; no_question_words: string }};
    keizoku?: {{
      decision: {{ date: string; text: string }};
      chair_words: {{ date: string; text: string }}[];
      vote: {{ date: string; session: string; text: string }};
    }};
    chair_after?: string[];
    after_vote?: {{
      announced: string[];
      opening: string;
      statements: ({{ no: number; speaker: string; speaker_is_member: boolean; summary: string; speaker_title?: "副委員長" }} | {{ chair: true; text: string }})[];
      decided: string[];
      conveyed?: {{ date: string; words: string[] }};
      next_day?: {{ date: string; words: {{ role: string; text: string }}[] }};
    }};
    about_bills?: {{ labels: Record<string, string>; tagged: string[][] }};
    petition?: {{
      result: "採択" | "不採択";
      introducers: string[];
      hearing: {{
        date: string;
        opening: string[];
        explanation: {{ role: "請願者（参考人）"; summary: string }};
        exchanges: {{
          no: number;
          questioner: string;
          questioner_title: "委員" | "副委員長";
          question: string;
          answers: ({{ role: "請願者（参考人）"; summary: string }} | {{ role: "紹介議員"; speaker: string; summary: string }})[];
        }}[];
        unanswered: {{ speaker: string; speaker_is_member: boolean }}[];
        closing: string[];
      }};
      ronten_more_statements: {{ no: number; speaker: string; summary: string }}[];
      opening: string[];
      unanswered: {{ speaker: string; speaker_is_member: boolean }}[];
      close: string;
    }};
  }};
  search_text: string;
  exchange_count: number;
  point_count: number;
  no_question_point_count: number;
  untouched_count: number;
  discussion_statement_count: number;
  part_count: number;
  committee_order: number;
}}

export interface TakayamaSeedData {{
  sessions: TakayamaSeedSession[];
  tags: TakayamaSeedTag[];
  bills: TakayamaSeedBill[];
  generalQuestions: TakayamaSeedGeneralQuestion[];
  committeeReviews: TakayamaSeedCommitteeReview[];
}}

export const takayamaSeed: TakayamaSeedData = {BEGIN_MARK} {body} {END_MARK};
"""
    OUT_FILE.write_text(ts, encoding="utf-8", newline="\n")
    members_index = build_members_index(sessions, bills, committee_reviews, general_questions)
    write_members_index(members_index)
    mayor_index = build_mayor_index(sessions, bills, committee_reviews, general_questions, load_referrals())
    write_mayor_index(mayor_index)
    print(f"生成しました: {OUT_FILE.relative_to(REPO_ROOT)}")
    print(f"生成しました: {MEMBERS_OUT_FILE.relative_to(REPO_ROOT)}")
    print(f"生成しました: {MAYOR_OUT_FILE.relative_to(REPO_ROOT)}")
    print(
        f"  市長の答弁：一般質問 {sum(x['question_answers'] for x in mayor_index['sessions'])} / 委員会 {sum(x['committee_answers'] for x in mayor_index['sessions'])}"
        f"（会期のページ {sum(1 for x in mayor_index['sessions'] if x['question_answers'] or x['committee_answers'])}）"
    )
    print(
        f"  議員 {len(members_index['members'])} 人 / 委員会で問いをした議案の組 {sum(1 for m in members_index['members'] for e in m['reviews'] if e['questions'] or e['hearing_questions'])}"
        f"（問いが0で委員間討議で発言した組 {sum(1 for m in members_index['members'] for e in m['reviews'] if not e['questions'] and not e['hearing_questions'])}） / "
        f"問いの合計 {sum(e['questions'] for m in members_index['members'] for e in m['reviews'])}（会期ごとの質疑の数 {members_index['exchange_total']}）"
    )
    print(f"  会期 {len(sessions)} 件 / 議案 {len(bills)} 件 / タグ {len(tags)} 件 / 一般質問 {len(general_questions)} 件 / 委員会の審査 {len(committee_reviews)} 件")
    for s in sessions:
        n = sum(1 for b in bills if b["session_slug"] == s["slug"])
        print(f"  - {s['name']}（{s['slug']}）: {n} 件{' ← is_active' if s['is_active'] else ''}")


if __name__ == "__main__":
    main()
