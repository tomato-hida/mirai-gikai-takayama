#!/usr/bin/env python3
"""
生成した seed（packages/seed/main/takayama-data.generated.ts）を、元の JSON（takayama/data/*.json）と照合する。

使い方（リポジトリ直下で。Windows では python、Codespaces では python3）:
    python takayama/scripts/verify_seed.py

確かめること（takayama/data/ にある会期すべて）:
1. 会期ごとの議案の件数が JSON と同じ。会期名・開始日・終了日・公式ページが JSON と同じ
2. 議案番号・件名・区分・やさしい版の見出しと本文・くわしい版の本文が、JSON と一字も違わない
3. 本文（content）が「出典のリンク一覧」だけで、summary の文章を含まない（文は上のカードに summary として1回だけ出る）
4. 数字（算用数字・漢数字）の並びが、JSON の文章と生成後の文章で同じ
5. 出典 URL が規則どおり（https:// で始まるものはそのまま、それ以外は _source_base と結合）。
   リンクの文字は、ファイル名はそのまま、https:// のものは URL の最後の部分。
   pdf_url は、概要 PDF 以外で https:// で始まらない最初の出典（無ければ概要 PDF 以外の最初の出典）
6. status が対応表どおり（introduced→submitted、reported→reported、enacted→approved、rejected→rejected）
7. status_note が、JSON の introduced_on・committee・result から作った「経過」の1行と一致する
   （3つとも null なら空。上程が null なら上程を省く。付託が null なら「付託 なし」）
8. published_at が、上程日（無ければ開会日）の 9:00（日本時間）
9. タグが区分と一致し、前の4つ（条例・予算・事件・報告）の順番が変わっていない
10. needs_check の内容を持ち込んでいない
11. 一般質問（*.questions.json）：件数、議員名・会派・日・質問した日付・議席番号・順番・summary・source_url、
    大項目の題名、小項目を「／」でつないだ question_summary・block_summary、答弁が空であること
12. 答弁（takayama/answers/*.answers.json）：生成した exchanges が答弁の JSON と同じ。
    出典の文字が会議録の行と一字も違わない。役職が発言の見出しと同じ。要約が2〜4文。
    要約の「数字＋単位」が答弁の原文（答弁の JSON の出典＝会議録の行）にある。要約に人の名前が無い。質問が通告の文言と同じ。
    （出典・数字の確かめは、元のファイル（答弁の JSON と会議録の文字版）の側で行う。生成データと DB には原文を入れない）
    答弁の無い会期（12月など）には exchanges が無い。
    答弁の原文 answer_raw_text は全件 null（2026-12-09 から DB に入れない）。
    search_text が「議員名・大項目ごとの題名と通告の小項目の文・答弁の要約」を改行でつないだもの。
    生成データの全体に、会議録で答弁した人（◎の見出し）の氏名が無い
13. 委員会の審査（takayama/committee/*.committee.json → committeeReviews）：議案がある。
    一括審査は、まとまりの議案ごとに1行で、joint_key と中身（review・数）がまとまりの中で同じ。
    論点・missing・問い・答弁の要約・関わる発言・untouched の言葉・本会議の質疑・委員長のまとめの全文・
    委員間討議（始め・発言の要約と発言した委員・終わり）・結果の文（複数）が、
    まとめたファイルと一字も違わない。やり取りの数・答弁の数・論点ごとの数と尋ねた委員が、まとめたファイルから数えたものと同じ。
    尋ねた人の肩書（questioner_title）が記録の見出し（委員・副委員長）と同じ。論点が無い議案は other を持たない。
    論点整理の回が無い委員会（予算決算特別委員会。まとめたファイルの ronten が null）は、review に has_ronten: false を持ち、
    論点・委員長のまとめ・本会議の質疑が空、ronten_date が null、論点の数が0（常任委員会は has_ronten を持たない）。
    質疑が0問の議案（6月の議第45号）は、やり取りが空で、review の no_question が委員長の言葉と一字も違わない
    （質疑がある議案は no_question を持たない）。質疑の途中の委員長の言葉（9月から。まとめたファイルの chair）は、
    そのやり取りだけが chair を持ち、文が記録の委員長の発言と一字も違わず、position が最初の問いより前なら before、
    問いと問いの間なら during（行番号は持たない。search_text には問いの前に入る）。
    委員間討議の中の委員長の言葉（3月の予算決算 議第29・33号から。まとめたファイルの statements の {chair, line, text}）は、
    討議の並びの同じ位置に {chair: true, text} だけで入り、文がまとめたファイルと一字も同じで、記録のその行（○委員長の発言）にある。
    discussion_statement_count は委員の発言だけを数え、search_text には委員長の言葉の文だけが入る。untouched は下書きの dict でも1つだけの配列でも、「」の中だけが入る。
    行番号・unmatched・doubts・irregular・point_clue が入っていない（持ってよい項目の名前を決めて比べる）。
    理事者・事務局の氏名（委員会の記録の出席者の一覧）が入っていない。search_text が決まりどおり

14. 議案と一般質問の id が、名前（議案「bill:<会期の slug>:<議案番号>」、一般質問「general_question:<会期の slug>:<通告の順番>」。
    通告の順番は、その会期の質問を日付とその日の順番で並べた通し番号）から作った UUID v5 と同じで、全体で重ならない

生成スクリプトの関数は使わず、期待する値をこのファイルで別に組み立てて比べる。
1 つでも違えば終了コード 1 で終わる。
"""

from __future__ import annotations

import json
import re
import sys
import uuid
from pathlib import Path

# 委員会の表（chair_question_lines）と、下書きに出さない氏名を記録から取り出す道具（hidden_names）だけを使う（2026-12-18、令和5年 第11段階 F）。
# 氏名そのものはどこにも書かず、表の記録の位置から実行時に取り出す
import committee_tool as ct  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "takayama" / "data"
GENERATED = REPO_ROOT / "packages" / "seed" / "main" / "takayama-data.generated.ts"

BEGIN_MARK = "/* BEGIN_JSON */"
END_MARK = "/* END_JSON */"

NUMBER_RE = re.compile(r"[0-9０-９]+(?:[.,．，][0-9０-９]+)*|[〇一二三四五六七八九十百千万億兆]+")

EXPECTED_STATUS = {
    "introduced": "submitted",
    "reported": "reported",
    "enacted": "approved",
    "rejected": "rejected",
}

# 前の4つの順番（featured_priority 1〜4）は変えない
FIRST_TAGS = ["条例", "予算", "事件", "報告"]

# 議案・一般質問の id の名前空間（convert_sessions.py の ID_NAMESPACE と同じ値。変えると公開後の URL が全部変わる）
ID_NAMESPACE = uuid.UUID("07f0ced4-7b34-445a-9221-e8f80482045e")

ALLOWED_BILL_KEYS = {
    "id",
    "session_slug",
    "bill_number",
    "name",
    "category",
    "status",
    "status_note",
    "publish_status",
    "published_at",
    "pdf_url",
    "contents",
}

errors: list[str] = []


def check(cond: bool, message: str) -> None:
    if not cond:
        errors.append(message)


def numbers(text: str) -> list[str]:
    return NUMBER_RE.findall(text)


def load_generated() -> dict:
    text = GENERATED.read_text(encoding="utf-8")
    start = text.index(BEGIN_MARK) + len(BEGIN_MARK)
    end = text.index(END_MARK)
    return json.loads(text[start:end])


def url_of(base: str, source: str) -> str:
    return source if source.startswith("https://") else base + source


def label_of(source: str) -> str:
    return source.rstrip("/").rsplit("/", 1)[-1] if source.startswith("https://") else source


def expected_content(sources: list[str], base: str) -> str:
    # 本文は出典のリンク一覧だけ（summary の文章は入れない）
    links = "\n".join(f"- [{label_of(s)}]({url_of(base, s)})" for s in sources)
    return f"## 出典\n\n{links}\n"


def expected_pdf_url(sources: list[str], base: str) -> str | None:
    # 概要 PDF（ファイル名に gaiyou を含む）と、令和7年5月より前の市長記者会見の資料
    # （「提出議案について」の 0702gian.pdf など、追加提出議案の 070302_kisyakaiken_tuika.pdf）、
    # 追加提出議案の目次（tsuikateisyutugian_mokuji.pdf）は pdf_url に使わない
    def is_overall(s: str) -> bool:
        name = s.split("#", 1)[0].rstrip("/").rsplit("/", 1)[-1]
        return (
            "gaiyou" in name
            or "kisyakaiken" in name
            or "mokuji" in name
            or re.fullmatch(r"\d{4}gian\.pdf", name) is not None
        )

    rest = [s for s in sources if not is_overall(s)]
    local = [s for s in rest if not s.startswith("https://")]
    pick = local[0] if local else (rest[0] if rest else None)
    return url_of(base, pick) if pick else None


def expected_status_note(bill: dict) -> str | None:
    on, committee, result = bill.get("introduced_on"), bill.get("committee"), bill.get("result")
    if on is None and committee is None and result is None:
        return None
    parts = []
    if on is not None:
        y, m, d = (int(x) for x in on.split("-"))
        parts.append(f"上程 {y}年{m}月{d}日")
    parts.append("付託 " + (committee if committee is not None else "なし"))
    steps = bill.get("result_steps")
    if steps:
        # 閉会中の継続審査の議案（令和6年9月の議第97・98号）：段ごとの結果と日を「→」でつなぐ
        if steps[-1]["result"] != result:
            return "（result_steps の最後の結果が result と違う）"
        texts = []
        for st in steps:
            y, m, d = (int(x) for x in st["on"].split("-"))
            texts.append(st["result"] + f"（{y}年{m}月{d}日" + ("。" + st["note"] if st.get("note") else "") + "）")
        parts.append("結果 " + " → ".join(texts))
    elif result is not None:
        parts.append(f"結果 {result}")
    return "／".join(parts)


def main() -> None:
    gen = load_generated()
    # 議案番号は会期の中で一意（DB の一意インデックスと同じ組）
    gen_bills = {(b["session_slug"], b["bill_number"]): b for b in gen["bills"]}
    check(len(gen_bills) == len(gen["bills"]), "生成データに、同じ会期の中で議案番号の重複があります")

    total_src = 0
    total_contents = 0
    compared_numbers = 0
    used_categories: set[str] = set()
    per_session: list[str] = []

    for path in [p for p in sorted(DATA_DIR.glob("*.json")) if not p.name.endswith(".questions.json")]:
        raw = json.loads(path.read_text(encoding="utf-8"))
        session = raw["session"]
        slug = session.get("slug") or path.stem
        base = raw["_source_base"]
        src_bills = raw["bills"]
        total_src += len(src_bills)

        sess = [s for s in gen["sessions"] if s["slug"] == slug]
        check(len(sess) == 1, f"{slug}: 会期が生成データに 1 件ありません")
        if sess:
            s = sess[0]
            check(s["name"] == session["name"], f"{slug}: 会期名が違います")
            check(s["start_date"] == session["start_date"], f"{slug}: 開始日が違います")
            check(s["end_date"] == session.get("end_date"), f"{slug}: 終了日が違います")
            check(s["council_url"] == raw.get("_source_page"), f"{slug}: 会期の公式ページが _source_page と違います")

        gen_in_session = [b for b in gen["bills"] if b["session_slug"] == slug]
        check(
            len(gen_in_session) == len(src_bills),
            f"{slug}: 件数が違います（JSON {len(src_bills)} 件 / 生成 {len(gen_in_session)} 件）",
        )
        check(
            [b["bill_number"] for b in gen_in_session] == [b["bill_number"] for b in src_bills],
            f"{slug}: 議案の並び順が JSON と違います",
        )

        session_contents = 0
        for sb in src_bills:
            no = sb["bill_number"]
            gb = gen_bills.get((slug, no))
            if gb is None:
                errors.append(f"{slug} {no}: 生成データにありません")
                continue
            label = f"{slug} {no}"
            used_categories.add(sb["category"])

            check(set(gb) <= ALLOWED_BILL_KEYS, f"{label}: 想定外の項目 {set(gb) - ALLOWED_BILL_KEYS}")
            check(gb["session_slug"] == slug, f"{label}: 会期が違います")
            check(gb["name"] == sb["name"], f"{label}: 件名が JSON と違います")
            check(gb["category"] == sb["category"], f"{label}: 区分が JSON と違います")
            check(
                gb["status"] == EXPECTED_STATUS.get(sb["status"]),
                f"{label}: 状態が対応表と違います（JSON {sb['status']} / 生成 {gb['status']}）",
            )
            check(
                gb.get("status_note") == expected_status_note(sb),
                f"{label}: status_note が違います（期待 {expected_status_note(sb)!r} / 生成 {gb.get('status_note')!r}）",
            )
            day = sb.get("introduced_on") or session["start_date"]
            check(gb["published_at"] == f"{day}T09:00:00+09:00", f"{label}: published_at が違います")

            n, h = gb["contents"]["normal"], gb["contents"]["hard"]
            pairs = [
                ("やさしい版の見出し", n["title"], sb["normal"]["title"]),
                ("やさしい版の要約", n["summary"], sb["normal"]["summary"]),
                ("くわしい版の見出し（件名）", h["title"], sb["name"]),
                ("くわしい版の要約", h["summary"], sb["hard"]["summary"]),
            ]
            for what, got, want in pairs:
                check(got == want, f"{label}: {what}が JSON と違います")

            for level, c, summary in (
                ("normal", n, sb["normal"]["summary"]),
                ("hard", h, sb["hard"]["summary"]),
            ):
                session_contents += 1
                # ① 本文は「## 出典」＋リンク一覧と一字も同じ（summary の文章が入っていれば、ここで違いになる）
                want = expected_content(sb["sources"], base)
                check(c["content"] == want, f"{label}: {level} の本文が「出典のリンク一覧だけ」になっていません")
                # ② 要約の文章は JSON と一字も同じ（上の pairs で照らしている）
                # ③ 要約の数字の並びが JSON と同じ
                check(numbers(c["summary"]) == numbers(summary), f"{label}: {level} の要約の数字の並びが違います")
                compared_numbers += len(numbers(summary))
                # 念のため：本文に要約の文章が入っていない（同じ文が画面に2回出ないこと）
                check(summary not in c["content"], f"{label}: {level} の本文に要約の文章が入っています")

            for what, got, want in (
                ("件名", gb["name"], sb["name"]),
                ("やさしい版の見出し", n["title"], sb["normal"]["title"]),
            ):
                check(numbers(got) == numbers(want), f"{label}: {what}の数字の並びが違います")
                compared_numbers += len(numbers(want))

            check(gb["pdf_url"] == expected_pdf_url(sb["sources"], base), f"{label}: pdf_url が違います")

            # 持ち込まないもの
            text = json.dumps(gb, ensure_ascii=False)
            for item in sb.get("needs_check") or []:
                check(str(item) not in text, f"{label}: needs_check の内容が生成データに入っています")

        total_contents += session_contents
        per_session.append(f"  - {session['name']}（{slug}）: 議案 {len(src_bills)} 件 / 本文 {session_contents} 件")

    check(len(gen["bills"]) == total_src, f"議案の総数が違います（JSON {total_src} 件 / 生成 {len(gen['bills'])} 件）")

    # タグ
    labels = [t["label"] for t in gen["tags"]]
    check(set(labels) == used_categories, f"タグが区分と一致しません（タグ {labels} / 区分 {sorted(used_categories)}）")
    for i, name in enumerate(FIRST_TAGS):
        t = [x for x in gen["tags"] if x["label"] == name]
        if t:
            check(t[0]["featured_priority"] == i + 1, f"タグ「{name}」の並び順が変わっています")
            check(t[0]["description"] == f"区分「{name}」の議案", f"タグ「{name}」の説明が変わっています")

    q_summary = verify_general_questions(gen)
    c_summary = verify_committee_reviews(gen)
    h_summary = verify_hidden_names(gen)
    id_summary = verify_ids(gen)
    m_summary = verify_members(gen)
    mayor_summary = verify_mayor(gen)

    if errors:
        print(f"照合に失敗しました（{len(errors)} 件）", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)

    print("照合 OK")
    print(f"  会期 {len(gen['sessions'])} 件 / 議案 {len(gen['bills'])} 件 / 本文 {total_contents} 件 / タグ {len(gen['tags'])} 件")
    for line in per_session:
        print(line)
    print("  件名・見出し・要約は JSON と一字も違いません。本文は出典のリンク一覧だけで、JSON から組み立てた値と一字も同じです")
    print("  status・status_note・published_at は JSON から組み立てた値と一致します")
    print(f"  照合した数字の数: {compared_numbers}")
    print(q_summary)
    print(c_summary)
    print(h_summary)
    print(id_summary)
    print(m_summary)
    print(mayor_summary)


MEMBERS_FILE = REPO_ROOT / "takayama" / "data" / "members" / "members.json"
MEMBERS_GENERATED = REPO_ROOT / "web" / "src" / "features" / "members" / "shared" / "members-data.generated.ts"
# 会期ごとの質疑の数の合計（2026-12-19 の21会期）。会期を足したら、この数も直す
EXPECTED_EXCHANGE_TOTAL = 4787


def load_members_generated() -> dict:
    text = MEMBERS_GENERATED.read_text(encoding="utf-8")
    a, b = "/* BEGIN_MEMBERS_JSON */", "/* END_MEMBERS_JSON */"
    return json.loads(text[text.index(a) + len(a) : text.index(b)])


def verify_members(gen: dict) -> str:
    """議員の索引（web の生成物）を、seed の委員会の審査から別のやり方で数え直して比べる。
    convert は (会期, joint_key か議案番号, 委員会) でまとめるが、ここでは同じ会期・委員会で review が一字も同じ行を1つにまとめる"""
    idx = load_members_generated()
    table = json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
    names = [m["name"] for m in table["members"]]
    check([m["name"] for m in idx["members"]] == names, "議員の索引：議員の並びが議員の表と違います")
    check([m["seat"] for m in idx["members"]] == [m["seat"] for m in table["members"]], "議員の索引：議席番号が議員の表と違います")
    for im, tm in zip(idx["members"], table["members"]):
        check(im["parties"] == tm["parties"], f"議員の索引 {tm['name']}：会派が議員の表と違います")
        check(im["resigned_on"] == (tm.get("resigned") or {}).get("date"), f"議員の索引 {tm['name']}：辞職の日が議員の表と違います")
        check(im["party"] == tm.get("party"), f"議員の索引 {tm['name']}：いまの会派が議員の表と違います")
    check(idx["party_roster"] == {k: table["party_roster"][k] for k in ("title", "as_of", "page_url", "pdf_url")}, "議員の索引：会派別名簿の出典が議員の表と違います")

    groups: dict[tuple[str, str, str], list[dict]] = {}
    for r in gen["committeeReviews"]:
        groups.setdefault((r["session_slug"], r["committee_name"], json.dumps(r["review"], ensure_ascii=False, sort_keys=True)), []).append(r)
    want: dict[tuple, tuple[int, int, bool]] = {}
    total = 0
    outside: dict[str, int] = {}
    for (slug, committee, _), rows in groups.items():
        rv = rows[0]["review"]
        nums = tuple(sorted(r["bill_number"] for r in rows))
        total += rows[0]["exchange_count"]
        people = [e["questioner"] for e in rv["exchanges"]] + [u["speaker"] for u in ((rv.get("petition") or {}).get("unanswered") or [])]
        hear = [e["questioner"] for e in (((rv.get("petition") or {}).get("hearing") or {}).get("exchanges") or [])]
        spoke = {x["speaker"] for x in rv["discussion"]["statements"] if not x.get("chair")}
        # 問いが0でも、委員間討議で発言した議案は入る（議員 第2段階）
        for n in set(people) | set(hear) | spoke:
            check(n in names, f"議員の索引：{slug} {committee} の「{n}」が議員の表にありません")
            want[(n, slug, committee, nums)] = (people.count(n), hear.count(n), n in spoke)
        # 委員でない人の問い（常任委員会だけ。審査の日に、その委員会の委員でない人）
        day = rows[0]["shinsa_dates"][0]
        assigned = next(
            (s["committees"] for s in table["standing_committees"] if s["from"] <= day and (s["until"] is None or day < s["until"])),
            None,
        )
        if assigned and committee in assigned:
            for n in people:
                if n not in assigned[committee]:
                    outside[f"{slug} {committee} {'・'.join(nums)} {n}"] = outside.get(f"{slug} {committee} {'・'.join(nums)} {n}", 0) + 1
    got: dict[tuple, tuple[int, int, bool]] = {}
    bill_ids = {(b["session_slug"], b["bill_number"]): b["id"] for b in gen["bills"]}
    for m in idx["members"]:
        for e in m["reviews"]:
            nums = tuple(sorted(b["number"] for b in e["bills"]))
            got[(m["name"], e["session"], e["committee"], nums)] = (e["questions"], e["hearing_questions"], e["discussion"])
            for b in e["bills"]:
                check(bill_ids.get((e["session"], b["number"])) == b["id"], f"議員の索引 {m['name']} {e['session']} {b['number']}：議案の id が seed と違います")
    check(got == want, f"議員の索引：数え直した組と違います（索引だけ {len(set(got) - set(want))}・数え直しだけ {len(set(want) - set(got))}・数の違い {sum(1 for k in set(got) & set(want) if got[k] != want[k])}）")
    q_total = sum(v[0] for v in got.values())
    check(q_total == total == EXPECTED_EXCHANGE_TOTAL == idx["exchange_total"], f"議員の索引：問いの合計 {q_total}・会期ごとの質疑の数 {total}・決めた数 {EXPECTED_EXCHANGE_TOTAL} が合いません")
    check(idx["covered_sessions"] == sorted({r["session_slug"] for r in gen["committeeReviews"]}, key=lambda x: next(s["start_date"] for s in gen["sessions"] if s["slug"] == x), reverse=True), "議員の索引：委員会の審査の入っている会期が違います")
    # 断り書きの案B：議長だった期間に、その議員の一般質問が無いこと（別のやり方：会期ごとに、その会期の初めの日にだれが議長かで見る）
    chair_q = 0
    for q in gen["generalQuestions"]:
        start = next(x["start_date"] for x in gen["sessions"] if x["slug"] == q["session_slug"])
        chairs = sorted((p for p in table["presiding"] if p["role"] == "議長" and p["elected_on"] <= start), key=lambda p: p["elected_on"])
        if chairs and chairs[-1]["name"] == q["questioner_name"]:
            chair_q += 1
    check(chair_q == idx["chair_general_questions"], f"議員の索引：議長の間の一般質問の数 {idx['chair_general_questions']} が数え直し {chair_q} と違います")
    gq = sum(1 for q in gen["generalQuestions"] if q["questioner_name"] in names)
    # 議員のページは、大項目の題を summary（「…日・○番目。」＋題を「／」でつないだもの）から取る。題に「／」があると分けられない
    for q in gen["generalQuestions"]:
        titles = [t["title"] for t in q["topics"]]
        head, _, rest = q["summary"].partition("。")
        check(re.fullmatch(r"\d{4}年\d{1,2}月\d{1,2}日・\d+番目", head) is not None and rest.split("／") == titles,
              f"一般質問 {q['session_slug']} {q['questioner_name']}：summary から大項目の題が取れません（題に「／」がある、など）")
    check(gq == len(gen["generalQuestions"]), "議員の索引：議員の表にいない人の一般質問があります")
    line = (
        f"  議員の索引：24人・問いの合計 {q_total}（会期ごとの質疑の数と同じ）・組 {len(got)}（うち問いが0で委員間討議で発言した組 {sum(1 for v in got.values() if v[0] == 0 and v[1] == 0)}）。一般質問 {gq} 件は、どれも表の24人。"
        f"議長の間に一般質問をした議長の一般質問 {chair_q}（0 のときだけ断り書きの案B を出す）。審査の日にその常任委員会の委員でない人の問い：{sum(outside.values())}"
    )
    for k, v in sorted(outside.items()):
        line += f"\n    - {k}：{v}問"
    return line


MAYOR_GENERATED = REPO_ROOT / "web" / "src" / "features" / "mayor" / "server" / "mayor-answers.generated.ts"
# 市長の答弁の数（2026-12-29 の21会期。一般質問・委員会）。会期や審査を足したら、この表も直す
EXPECTED_MAYOR = {
    "reiwa5-06-teireikai": (22, 2),
    "reiwa5-09-teireikai": (24, 15),
    "reiwa5-12-teireikai": (21, 8),
    "reiwa6-03-teireikai": (23, 28),
    "reiwa6-06-teireikai": (21, 0),
    "reiwa6-09-teireikai": (17, 12),
    "reiwa6-12-teireikai": (12, 8),
    "reiwa7-03-teireikai": (18, 12),
    "reiwa7-06-teireikai": (16, 0),
    "reiwa7-09-teireikai": (18, 5),
    "reiwa7-12-teireikai": (18, 1),
    "reiwa8-03-teireikai": (16, 13),
    "reiwa8-06-teireikai": (23, 0),
    "reiwa8-09-teireikai": (27, 0),
}
# そのうち、同じ問いに市長のほかの人も答えた答弁の数（一般質問・委員会）
EXPECTED_MAYOR_OTHERS = (43, 28)


def load_mayor_generated() -> dict:
    text = MAYOR_GENERATED.read_text(encoding="utf-8")
    a, b = "/* BEGIN_MAYOR_JSON */", "/* END_MAYOR_JSON */"
    return json.loads(text[text.index(a) + len(a) : text.index(b)])


def verify_mayor(gen: dict) -> str:
    """市長の索引（web の生成物）を、変換のもとのファイル（answers/・committee/）から数え直して比べる。
    convert は seed の行から作るが、ここではもとのファイルの答弁を順に拾い、要約の字の並びが一字も同じことを見る"""
    idx = {s["slug"]: s for s in load_mayor_generated()["sessions"]}
    start = {s["slug"]: s["start_date"] for s in gen["sessions"]}
    check(list(idx) == sorted(start, key=lambda x: start[x], reverse=True), "市長の索引：会期の並びが新しい順ではないか、抜けています")
    q_ids = {(q["session_slug"], q["questioner_name"]): q for q in gen["generalQuestions"]}
    bill_of = {(b["session_slug"], b["bill_number"]): b for b in gen["bills"]}

    # 委員会は、問いの字と委員の名前も比べる。others は、同じ問い（answers/ の exchanges 1つ・委員会のやり取り1つ）に、市長のほかの人も答えた印
    others = lambda xs, key: any(x.get(key) != "市長" for x in xs)  # noqa: E731
    want_q: dict[str, list] = {}
    for p in sorted((REPO_ROOT / "takayama" / "answers").glob("*.answers.json")):
        raw = json.loads(p.read_text(encoding="utf-8"))
        rows = want_q.setdefault(raw["session_slug"], [])
        for q in sorted(raw["questions"], key=lambda q: (q["date"], q["order"])):
            for t in q["topics"]:
                for it in t["items"]:
                    for ex in it["exchanges"]:
                        for a in ex["answers"]:
                            if a["answerer_role"] == "市長":
                                rows.append((q_ids[(raw["session_slug"], q["questioner"])]["id"], q["questioner"], q["date"], q["order"], t["title"], a["summary"], ex["kind"] == "re", others(ex["answers"], "answerer_role")))
    want_c: dict[str, list] = {}
    for p in sorted((REPO_ROOT / "takayama" / "committee").glob("*.committee.json")):
        raw = json.loads(p.read_text(encoding="utf-8"))
        rows = want_c.setdefault(raw["session_slug"], [])
        for r in raw["reviews"]:
            for e in r["shinsa"]["exchanges"]:
                for a in e["answers"]:
                    if a.get("role") == "市長":
                        rows.append((r["committee"], tuple(sorted(r["bill_numbers"])), (e["questioner"], e["question_summary"] or e["question_quote"], a["summary"], others(e["answers"], "role"))))

    n_q = n_c = n_oq = n_oc = 0
    for slug, s in idx.items():
        got_q = [
            (q["id"], q["questioner"], q["date"], q["order"], t["title"], a["summary"], a["re"], a["others"]) for q in s["questions"] for t in q["topics"] for a in t["answers"]
        ]
        check(got_q == want_q.get(slug, []), f"市長の索引 {slug}：一般質問の答弁が、もとのファイルと違います（索引 {len(got_q)}・もと {len(want_q.get(slug, []))}）")
        got_c = [
            (r["committee"], tuple(sorted(b["number"] for b in r["bills"])), (e["questioner"], e["question"], x, e["others"]))
            for r in s["reviews"]
            for e in r["exchanges"]
            for x in e["answers"]
        ]
        check(all(x[2][0] and x[2][1] for x in got_c), f"市長の索引 {slug}：問いの無い委員会の答弁があります")
        n_oq += sum(x[-1] for x in got_q)
        n_oc += sum(x[2][-1] for x in got_c)
        # 委員会と議案の並びは変換の決まり（委員会の順・議案番号の順）なので、まとまりごとに、中の順まで比べる
        by = lambda rows: {k: [x[2] for x in rows if x[:2] == k] for k in {x[:2] for x in rows}}  # noqa: E731
        check(by(got_c) == by(want_c.get(slug, [])) and len(got_c) == len(want_c.get(slug, [])), f"市長の索引 {slug}：委員会の問いか答弁が、もとのファイルと違います")
        check((s["question_answers"], s["committee_answers"]) == (len(got_q), len(got_c)), f"市長の索引 {slug}：数が、並んでいる答弁の数と違います")
        check((len(got_q), len(got_c)) == EXPECTED_MAYOR.get(slug, (0, 0)), f"市長の索引 {slug}：答弁の数 {len(got_q)}・{len(got_c)} が、決めた数 {EXPECTED_MAYOR.get(slug, (0, 0))} と違います")
        for r in s["reviews"]:
            for b in r["bills"]:
                g = bill_of.get((slug, b["number"]))
                check(g is not None and (g["id"], g["name"]) == (b["id"], b["name"]), f"市長の索引 {slug} {b['number']}：議案の id か名前が seed と違います")
        # 入っている・いないの印
        has_notice = any(q["session_slug"] == slug for q in gen["generalQuestions"])
        check(s["question_state"] == ("loaded" if slug in want_q else "pending" if has_notice else "none"), f"市長の索引 {slug}：一般質問の印が違います")
        referred = sum(1 for b in gen["bills"] if b["session_slug"] == slug and re.search(r"付託 (?!なし)", b["status_note"] or ""))
        reviewed = len({r["bill_number"] for r in gen["committeeReviews"] if r["session_slug"] == slug})
        check((s["referred_bills"], s["reviewed_bills"]) == (referred, reviewed), f"市長の索引 {slug}：付託・審査の議案の数 {s['referred_bills']}・{s['reviewed_bills']} が数え直し {referred}・{reviewed} と違います")
        n_q += len(got_q)
        n_c += len(got_c)
    check((n_oq, n_oc) == EXPECTED_MAYOR_OTHERS, f"市長の索引：ほかの人も答えた問いの答弁の数 {n_oq}・{n_oc} が、決めた数 {EXPECTED_MAYOR_OTHERS} と違います")
    return f"  市長の索引：一般質問 {n_q}・委員会 {n_c}（役職が「市長」とちょうど同じ答弁）。委員会の答弁は全部に問いがある。同じ問いにほかの人も答えたもの {n_oq}・{n_oc}。問いと答弁の要約は、もとのファイルと一字も違いません"


def verify_ids(gen: dict) -> str:
    """議案・一般質問の id が、名前から作った UUID v5 と同じで、重ならないことを確かめる。"""
    seen: set[str] = set()
    for b in gen["bills"]:
        want = str(uuid.uuid5(ID_NAMESPACE, f"bill:{b['session_slug']}:{b['bill_number']}"))
        check(b.get("id") == want, f"議案 {b['session_slug']} {b['bill_number']}: id が名前から作った値と違います")
        check(b.get("id") not in seen, f"議案 {b['session_slug']} {b['bill_number']}: id が重なっています")
        seen.add(b.get("id"))
    by_session: dict[str, list[dict]] = {}
    for q in gen.get("generalQuestions", []):
        by_session.setdefault(q["session_slug"], []).append(q)
    n_q = 0
    for slug, qs in by_session.items():
        for i, q in enumerate(sorted(qs, key=lambda q: (q["question_date"], q["question_order"])), 1):
            n_q += 1
            want = str(uuid.uuid5(ID_NAMESPACE, f"general_question:{slug}:{i}"))
            check(q.get("id") == want, f"一般質問 {slug} {q['questioner_name']}: id が名前から作った値と違います")
            check(q.get("id") not in seen, f"一般質問 {slug} {q['questioner_name']}: id が重なっています")
            seen.add(q.get("id"))
    return f"  id：議案 {len(gen['bills'])} 件・一般質問 {n_q} 件が、名前から作った UUID v5 と同じで、重なりはありません"


def expected_items_text(items: list[dict]) -> str:
    # 小項目は「／」でつなぐ。ア．イ．ウ．は親の小項目の文のあとに全角の空白を1つずつ入れてつなぐ
    return "／".join("　".join([it["text"], *it["children"]]) for it in items)


def verify_general_questions(gen: dict) -> str:
    """一般質問（*.questions.json → generalQuestions）を照合する。期待する値はここで別に組み立てる。"""
    gen_qs = gen.get("generalQuestions", [])
    session_slugs = {s["slug"] for s in gen["sessions"]}
    total = n_topics = n_items = n_children = 0
    for path in sorted(DATA_DIR.glob("*.questions.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        slug = raw["session_slug"]
        check(slug in session_slugs, f"{path.name}: 会期 {slug} が生成データにありません")
        dates = raw["question_dates"]
        mine = [g for g in gen_qs if g["session_slug"] == slug]
        check(len(mine) == len(raw["questions"]), f"{path.name}: 件数が違います（JSON {len(raw['questions'])} / 生成 {len(mine)}）")
        for q, g in zip(raw["questions"], mine):
            label = f"{path.name} {q['name']}"
            total += 1
            day = sorted(set(dates)).index(q["date"]) + 1
            y, m, d = (int(x) for x in q["date"].split("-"))
            want = {
                "session_slug": slug,
                "question_type": "general",
                "questioner_name": q["name"],
                "questioner_party": q["party"],
                "session_day": day,
                "question_date": q["date"],
                "questioner_number": q.get("seat"),
                "question_order": q["order"],
                "summary": f"{y}年{m}月{d}日・{q['order']}番目。" + "／".join(t["title"] for t in q["topics"]),
                "source_url": f"{raw['source_url']}#page={q['pdf_page']}",
                "publish_status": "published",
            }
            for k, v in want.items():
                check(g.get(k) == v, f"{label}: {k} が違います（期待 {v!r} / 生成 {g.get(k)!r}）")
            check(q["pdf_page"] == q["page"] + 1, f"{label}: pdf_page が page + 1 ではありません")
            check(len(g["topics"]) == len(q["topics"]), f"{label}: 大項目の数が違います")
            for i, (t, gt) in enumerate(zip(q["topics"], g["topics"]), 1):
                n_topics += 1
                n_items += len(t["items"])
                n_children += sum(len(it["children"]) for it in t["items"])
                joined = expected_items_text(t["items"])
                check(gt["title"] == t["title"], f"{label} 大項目{i}: 題名が JSON と違います")
                check(gt["question_summary"] == joined, f"{label} 大項目{i}: question_summary が小項目と違います")
                check(gt["block_summary"] == joined, f"{label} 大項目{i}: block_summary が小項目と違います")
                for k in ("answer_summary", "answerer_role", "answerer_name"):
                    check(gt[k] == "", f"{label} 大項目{i}: {k} が空ではありません")
                # 小項目・ア イ ウの文字が、つないだ文字の中にそのまま入っていること
                for it in t["items"]:
                    for piece in [it["text"], *it["children"]]:
                        check(piece in gt["question_summary"], f"{label} 大項目{i}: 小項目の文字がそのまま入っていません")
    # 日・順番の重なり（DB の一意制約と同じ）
    keys = [(g["session_slug"], g["session_day"], g["question_order"]) for g in gen_qs]
    check(len(keys) == len(set(keys)), "一般質問の 会期・日・順番 が重なっています")
    check(len(gen_qs) == total, f"一般質問の総数が違います（JSON {total} / 生成 {len(gen_qs)}）")
    a_summary = verify_answers(gen)
    return (
        f"  一般質問 {total} 件 / 大項目 {n_topics} / 小項目 {n_items} / ア・イ・ウ {n_children}（題名・小項目は JSON と一字も違いません）\n"
        + a_summary
    )


# ---- 答弁（takayama/answers/*.answers.json）----

ANSWERS_DIR = REPO_ROOT / "takayama" / "answers"
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
# 数字＋そのあとの2字まで（単位）。要約の中のこの形が、もとの答弁の原文にそのままあること
ANSWER_NUM_TOKEN = re.compile(
    r"(?:令和|平成|昭和)?[0-9０-９]+(?:[.,．，][0-9０-９]+)*[^\s0-9０-９、。（）「」・,，]{0,2}"
)
SPEECH_HEAD_RE = re.compile(r"^([○◆◎])(.+?)（(.+?)君）　")
EXPECTED_EMPTY_NOTE = "会議録に該当のやり取りが見当たりません。"

_file_lines: dict[str, list[str]] = {}


def file_lines(rel: str) -> list[str]:
    """会議録の文字版を CRLF のまま行に分ける（行番号は1から）。"""
    if rel not in _file_lines:
        raw = (REPO_ROOT / rel).read_bytes().decode("utf-8")
        _file_lines[rel] = raw.split("\r\n")
    return _file_lines[rel]


def people_names(files: set[str]) -> set[str]:
    """会議録に出てくる人の名前（発言の見出しの「…君」と、出席者一覧の「…君」）。"""
    names: set[str] = set()
    for rel in files:
        for line in file_lines(rel):
            m = SPEECH_HEAD_RE.match(line)
            if m:
                names.add(m.group(3))
                continue
            m = re.search(r"([^　\s]+(?:　[^　\s]+)?)君$", line.strip())
            if m:
                names.add(m.group(1).replace("　", ""))
    return {n for n in names if len(n) >= 2}


def verify_answers(gen: dict) -> str:
    """答弁の照合：生成した exchanges・answer_raw_text が答弁の JSON と一致し、
    答弁の JSON の出典が会議録の行と一字も違わず、役職・文の数・数字・名前の決まりを守っていること。"""
    gen_qs = gen.get("generalQuestions", [])
    by_key = {(g["session_slug"], g["questioner_name"]): g for g in gen_qs}
    answered_keys: set[tuple[str, str]] = set()
    # (会期, 議員) → 大項目ごとの答弁の要約（search_text を組み立て直すのに使う）
    answer_summaries: dict[tuple[str, str], list[list[str]]] = {}
    n_people = n_answers = n_re = n_nums = n_sources = n_empty = 0
    for path in sorted(ANSWERS_DIR.glob("*.answers.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        slug = raw["session_slug"]
        files = {q["file"] for q in raw["questions"]}
        names = people_names(files)
        for aq in raw["questions"]:
            label = f"{path.name} {aq['questioner']}"
            g = by_key.get((slug, aq["questioner"]))
            check(g is not None, f"{label}: 生成データに議員がいません")
            if g is None:
                continue
            answered_keys.add((slug, aq["questioner"]))
            n_people += 1
            lines = file_lines(aq["file"])
            check(len(aq["topics"]) == len(g["topics"]), f"{label}: 大項目の数が違います")
            summaries_by_topic: list[list[str]] = []
            for ti, (at, gt) in enumerate(zip(aq["topics"], g["topics"]), 1):
                topic_summaries: list[str] = []
                gex = gt.get("exchanges")
                check(isinstance(gex, list), f"{label} 大項目{ti}: exchanges がありません")
                if not isinstance(gex, list):
                    summaries_by_topic.append(topic_summaries)
                    continue
                # 質問の文字は通告の文言。生成した question_summary は小項目を「／」でつないだもの。
                # 通告の文に「／」を含むもの（3月 益田 2-②「移住／住宅支援」）があるので、分けずに、つないで比べる
                check(len(at["items"]) == len(gex), f"{label} 大項目{ti}: 小項目の数が違います")
                check(
                    "／".join(it["question"] for it in at["items"]) == gt["question_summary"],
                    f"{label} 大項目{ti}: 答弁の JSON の質問が通告と違います",
                )
                for ii, (it, ge) in enumerate(zip(at["items"], gex)):
                    key = f"{ti}-{CIRCLED[ii]}"
                    q_text = it["question"]
                    check(it["item"] == key, f"{label} {key}: item の番号が違います（{it['item']}）")
                    check(ge["question"] == q_text, f"{label} {key}: 生成した質問が通告と違います")
                    check(ge["status"] == it["status"], f"{label} {key}: status が違います")
                    if it["status"] == "empty":
                        n_empty += 1
                        check(not it["exchanges"], f"{label} {key}: 空なのにやり取りがあります")
                        check(ge["note"] == EXPECTED_EMPTY_NOTE, f"{label} {key}: 空の注記が違います")
                    elif it["status"] == "answered":
                        check(bool(it["exchanges"]), f"{label} {key}: 答弁ありなのにやり取りがありません")
                        check(ge["note"] is None, f"{label} {key}: 答弁ありなのに注記があります")
                    if it["match"] == "inferred":
                        check(bool(it.get("note")), f"{label} {key}: 中身と順番で当てはめたのに note がありません")
                    want = []
                    for ex in it["exchanges"]:
                        check(ex["kind"] in ("main", "re"), f"{label} {key}: kind が main/re ではありません")
                        if ex["kind"] == "re":
                            n_re += 1
                        for qs in ex["question_speeches"]:
                            head = SPEECH_HEAD_RE.match(lines[qs["start_line"] - 1])
                            check(
                                head is not None and head.group(1) == "◆" and head.group(3) == aq["questioner"],
                                f"{label} {key}: 質問の行 {qs['start_line']} がこの議員の発言ではありません",
                            )
                        for a in ex["answers"]:
                            n_answers += 1
                            want.append({"answerer_role": a["answerer_role"], "answer_summary": a["summary"], "kind": ex["kind"]})
                            src_all = ""
                            for s in a["sources"]:
                                n_sources += 1
                                # 出典は、ふつうは議員の日の会議録。あとから出た訂正（下書きの source_date）は、
                                # 同じ会期のほかの日の会議録のこともあるので、答弁ごとの file で照らす
                                check(s["file"] in files, f"{label} {key}: 出典のファイル {s['file']} がこの会期の会議録ではありません")
                                slines = file_lines(s["file"])
                                body = "\r\n".join(slines[s["start_line"] - 1 : s["end_line"]])
                                check(s["text"] == body, f"{label} {key}: 出典 {s['file']} {s['start_line']}〜{s['end_line']} 行が会議録と一字も同じではありません")
                                head = SPEECH_HEAD_RE.match(slines[s["start_line"] - 1])
                                check(
                                    head is not None and head.group(1) == "◎" and head.group(2) == a["answerer_role"],
                                    f"{label} {key}: {s['start_line']} 行の役職が {a['answerer_role']} ではありません",
                                )
                                src_all += body
                            summ = a["summary"]
                            n = summ.count("。")
                            # 記録の答弁が1文だけのときは、要約も1文でよい（answers_tool.py の check と同じ決まり）
                            low = 1 if src_all.count("。") == 1 else 2
                            check(low <= n <= 4 and summ.endswith("。"), f"{label} {key}: 要約が{low}〜4文ではありません（{n} 文）")
                            for tok in ANSWER_NUM_TOKEN.findall(summ):
                                n_nums += 1
                                check(tok in src_all, f"{label} {key}: 数字「{tok}」が答弁の原文にありません")
                            for nm in names:
                                check(nm not in summ, f"{label} {key}: 要約に名前「{nm}」が入っています")
                            topic_summaries.append(summ)
                    check(ge["answers"] == want, f"{label} {key}: 生成した答弁が答弁の JSON と違います")
                summaries_by_topic.append(topic_summaries)
            answer_summaries[(slug, aq["questioner"])] = summaries_by_topic
    # 答弁の無い議員（12月など）は、これまでどおり exchanges を持たない
    for g in gen_qs:
        if (g["session_slug"], g["questioner_name"]) in answered_keys:
            continue
        for t in g["topics"]:
            check("exchanges" not in t, f"{g['session_slug']} {g['questioner_name']}: 答弁が無いのに exchanges があります")
    n_search, n_staff = verify_question_search_text(gen, answer_summaries)
    return (
        f"  答弁 {n_people} 人 / 答弁の要約 {n_answers} 件（再質問への答弁 {n_re}）/ 出典 {n_sources} 件 / 空の小項目 {n_empty}\n"
        f"  出典は会議録の行と一字も違わず、役職は発言の見出しと一致。照合した数字 {n_nums} 個\n"
        f"  答弁の原文（answer_raw_text）は全 {len(gen_qs)} 件で null。search_text {n_search} 件は決まりどおり。"
        f"生成データに答弁した職員の氏名 0（会議録の◎の見出しの {n_staff} 人で確かめた）"
    )


KAIGIROKU_DIR = REPO_ROOT / "takayama" / "sources" / "kaigiroku"
STAFF_HEAD_RE = re.compile(r"^◎(.+?)（(.+?)君）")


def verify_question_search_text(gen: dict, answer_summaries: dict[tuple[str, str], list[list[str]]]) -> tuple[int, int]:
    """一般質問の answer_raw_text が null で、search_text が
    「議員名／大項目ごとに題名・通告の小項目の文（ア イ ウは全角の空白でつなぐ）・答弁の要約」を改行でつないだものであること。
    生成データの全体に、会議録で答弁した人（◎の見出し）の氏名が1つも無いこと。"""
    gen_qs = gen.get("generalQuestions", [])
    by_key = {(g["session_slug"], g["questioner_name"]): g for g in gen_qs}
    n = 0
    for path in sorted(DATA_DIR.glob("*.questions.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        slug = raw["session_slug"]
        for q in raw["questions"]:
            g = by_key.get((slug, q["name"]))
            if g is None:
                continue
            label = f"{path.name} {q['name']}"
            check("answer_raw_text" in g and g["answer_raw_text"] is None, f"{label}: answer_raw_text が null ではありません")
            summaries = answer_summaries.get((slug, q["name"]))
            parts = [q["name"]]
            for ti, t in enumerate(q["topics"]):
                parts.append(t["title"])
                parts.extend("　".join([it["text"], *it["children"]]) for it in t["items"])
                if summaries is not None:
                    parts.extend(summaries[ti])
            check(g.get("search_text") == "\n".join(parts), f"{label}: search_text が決まりどおりではありません")
            n += 1
    # 答弁した人の氏名（姓名の間の空白は有っても無くても）が、生成データのどこにも無いこと
    staff: set[str] = set()
    for p in sorted(KAIGIROKU_DIR.glob("*.txt")):
        for line in p.read_bytes().decode("utf-8").split("\r\n"):
            m = STAFF_HEAD_RE.match(line)
            if m:
                staff.add(m.group(2))
    text = GENERATED.read_text(encoding="utf-8")
    check("◎" not in text, "生成データに会議録の発言の見出し（◎）があります")
    # 通告の文（議員が書いた大項目の題名・小項目の文）は、そのまま画面に出している公の文なので、比べる前に除く。
    # 3月の通告の1つに、答弁した人（市長）の氏名がそのまま書かれている（題名・小項目は一字も変えない決まり）
    for path in sorted(DATA_DIR.glob("*.questions.json")):
        for q in json.loads(path.read_text(encoding="utf-8"))["questions"]:
            for t in q["topics"]:
                pieces = [t["title"]] + ["　".join([it["text"], *it["children"]]) for it in t["items"]]
                pieces += [p for it in t["items"] for p in [it["text"], *it["children"]]]
                for piece in sorted(pieces, key=len, reverse=True):
                    text = text.replace(json.dumps(piece, ensure_ascii=False)[1:-1], "")
    for nm in staff:
        for form in {nm, nm.replace("　", "")}:
            if len(form) >= 2:
                check(form not in text, "生成データに、答弁した人の氏名があります（名前はここに出しません）")
    return n, len(staff)


COMMITTEE_DIR = REPO_ROOT / "takayama" / "committee"
IINKAI_DIR = REPO_ROOT / "takayama" / "sources" / "iinkai"
SPLIT_IINKAI_DIR = IINKAI_DIR / "split"
CR_TOP_KEYS = {
    "session_slug", "bill_number", "committee_name", "ronten_date", "shinsa_dates", "review", "search_text",
    "exchange_count", "point_count", "no_question_point_count", "untouched_count", "committee_order",
    "joint_key", "discussion_statement_count", "part_count",
}
# 委員会の順（convert_sessions.py とは別にここで持ち、生成物と比べる）
CR_COMMITTEE_ORDER = {
    "総務環境委員会": 1, "福祉文教委員会": 2, "産業建設委員会": 3, "予算決算特別委員会": 4,
    "高山駅西地区まちづくり構想に関する特別委員会": 5, "自治基本条例等及び総合計画に関する特別委員会": 6,
}
# after：採決のあとの理事者の発言（令和7年3月の産業建設 議第32〜34号から）。どの議案も持つ（無い議案は空）
CR_REVIEW_KEYS = {"joint_bills", "honkaigi_shitsugi", "ronten_sources", "discussion", "results", "after", "points", "other", "exchanges"}
CR_AFTER_KEYS = {"role", "summary"}
CR_DISCUSSION_KEYS = {"held", "quotes", "statements", "closing"}
CR_STATEMENT_KEYS = {"no", "speaker", "summary"}
# 委員間討議の中の委員長の言葉（3月の予算決算 議第29・33号から）。行番号は持たない
CR_CHAIR_STATEMENT_KEYS = {"chair", "text"}
CR_POINT_KEYS = {"no", "text", "missing", "count", "questioners", "related"}
# 論点整理の回が2つある一括審査（令和7年6月の議第63・68・69号。まとめたファイルの ronten.more）だけ：
# review の ronten_rounds（回ごとの日・議案・委員長のまとめの全文）と、論点の round（回の番号。1から）
CR_ROUND_KEYS = {"date", "bills", "sources"}
# 令和6年12月から（2026-12-16 追加）：回ごとに本会議の質疑の言葉が違うときだけ、回に honkaigi_shitsugi（議第106号・議第100号）。
# 別の委員会の論点整理の回（議第100号。まとめたファイルの ronten.more の committee）だけ、回と論点に committee
CR_ROUND_HONKAIGI_KEY = "honkaigi_shitsugi"
CR_COMMITTEE_KEY = "committee"
# 連合審査会の議案（令和6年12月の議第100号。まとめたファイルの shinsa.rengou）だけ：review の rengou と、やり取りの questioner_committee
CR_RENGOU_KEYS = {"name", "date", "skipped_explanation", "no_question_words"}
# 議案の結果でない採決（議第100号の継続審査の採決）がある議案だけ：review の result_kinds（results と同じ並び。議案の結果は null）
CR_RESULT_KIND_WORD = {"継続審査の採決": "継続審査"}
CR_RELATED_KEYS = {"speaker", "speaker_is_member", "quote"}
CR_EXCHANGE_KEYS = {"no", "questioner", "questioner_title", "points", "question", "question_is_quote", "answers", "untouched"}
CR_ANSWER_KEYS = {"role", "summary"}
CR_UNTOUCHED_KEYS = {"asked", "answered"}
# 審査の区切り（3月の議第28号。区切りを持つ議案だけ）。open・close の文、range、行番号、seq_range、説明の中身は持たない
CR_PART_REVIEW_KEYS = {"method", "parts"}
CR_PART_KEYS = {"no", "label", "date", "explainers", "exchange_count", "questioners"}
CR_PART_EXCHANGE_KEYS = {"part", "part_no"}
# どの議案についての問いか（令和5年12月の指定管理者の一括審査2つ。まとめたファイルのやり取りの about_bills {bills, clue}。2026-12-18 追加）：
# 札のあるやり取りだけ about_bills（議案番号の配列）を持ち、その審査の review は about_bills {labels, tagged} を持つ
CR_ABOUT_BILLS_KEYS = {"labels", "tagged"}
CR_QUOTE_REF = re.compile(r"「([^「」]+)」（(\d+(?:[・、]\d+)*)行）")
DRAFTS_DIR = REPO_ROOT / "takayama" / "committee" / "drafts"
_drafts_cache: dict[str, list[dict]] = {}


def drafts_of(slug: str) -> list[dict]:
    """会期の委員会の下書き（takayama/committee/drafts/<会期>/ の下の *.json。区切りの下書きも含む）"""
    if slug not in _drafts_cache:
        out = []
        for f in sorted((DRAFTS_DIR / slug).rglob("*.json")):
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(d, dict) and d.get("bill_numbers") and isinstance(d.get("shinsa"), dict):
                out.append(d)
        _drafts_cache[slug] = out
    return _drafts_cache[slug]


def about_bills_of(e: dict) -> list[str]:
    """下書き・まとめたファイルのやり取りの札（札の無いものは空。下書きは項目なし・null・bills が空のどれでもよい）"""
    ab = e.get("about_bills")
    return list(ab.get("bills") or []) if isinstance(ab, dict) else []


def bill_paren(name: str) -> str | None:
    """件名の「…について（ここ）」の、かっこの中（かっこの中のかっこはそのまま）。convert_sessions.py とは別にここで組む"""
    m = re.fullmatch(r"[^（）]*（(.*)）", name)
    if not m:
        return None
    inner = m.group(1)
    return inner if inner.count("（") == inner.count("）") else None


about_bills_totals = {"reviews": 0, "groups": 0, "tagged": 0, "unnamed": 0, "bills": 0}


_record_lines_cache: dict[str, list[str]] = {}


def record_lines_of(f: str) -> list[str]:
    """委員会の記録の行（改行の前の \\r は残す。1行目が [0]）"""
    if f not in _record_lines_cache:
        _record_lines_cache[f] = (IINKAI_DIR / f).read_text(encoding="utf-8").split("\n")
    return _record_lines_cache[f]


def verify_about_bills_exchange(w: str, se: dict, ge: dict, nums: list[str], segs: dict, rec_lines) -> None:
    """やり取りの札（まとめたファイルの about_bills {bills, clue} と、生成物のやり取りの about_bills）。
    まとめたファイルは札のあるものだけ {bills（1つ以上）, clue} を持つ（merge が札の無いものを落とす）。札はまとまりの議案の中に、
    まとまりの順で重ならずにある。clue の「」の中は記録のその行にそのままあり、その行はこのやり取りの問いか答弁（同じ日の記録）の発言の中。
    segs は記録の発言（開始行 → {start_line, end_line}）、rec_lines は記録の行を返す関数"""
    if "about_bills" not in se:
        check("about_bills" not in ge, f"{w}: まとめたファイルに札が無いのに about_bills があります")
        return
    sab = se["about_bills"]
    ok_shape = isinstance(sab, dict) and set(sab) == {"bills", "clue"} and bool(sab.get("bills")) and bool(sab.get("clue"))
    check(ok_shape, f"{w}: まとめたファイルの about_bills が {{bills（1つ以上）, clue}} の形ではありません")
    sb = about_bills_of(se)
    check(len(nums) > 1 and set(sb) <= set(nums) and len(set(sb)) == len(sb) and sb == [n for n in nums if n in sb],
          f"{w}: 札 {sb} が、まとまりの議案の中に、まとまりの順で重ならずにありません")
    check(ge.get("about_bills") == sb, f"{w}: 札が生成物とまとめたファイルとで違います（生成 {ge.get('about_bills')} / まとめ {sb}）")
    refs = CR_QUOTE_REF.findall(sab.get("clue") or "") if ok_shape else []
    check(bool(refs), f"{w}: 札のよりどころ（clue）が「…」（○行）の形ではありません")
    if not refs:
        return
    lines = rec_lines()
    starts = list(se.get("question_lines") or []) + [x for a in se.get("answers") or [] if not a.get("source_file") for x in a.get("lines") or []]
    spans = [(segs[ln]["start_line"], segs[ln]["end_line"]) for ln in starts if ln in segs]
    for q, ln_s in refs:
        lns = [int(x) for x in re.split(r"[・、]", ln_s)]
        check(any(1 <= n <= len(lines) and q in lines[n - 1] for n in lns), f"{w}: 札のよりどころ「{q[:20]}」が記録の {ln_s} 行にありません")
        check(all(any(a <= n <= z for a, z in spans) for n in lns), f"{w}: 札のよりどころの {ln_s} 行が、このやり取りの問いか答弁の発言の中にありません")


def verify_about_bills_review(label: str, slug: str, r: dict, rv: dict, bill_number: str, bill_name_of: dict) -> str | None:
    """審査の review の about_bills {labels, tagged}（札のあるやり取りがある一括審査だけ）。labels は、まとまりの議案それぞれの
    件名のかっこの中（まとまりの順）、tagged は札のあるやり取りの札を記録の順に。札のあるやり取りと、名指しの問いが無い議案は、
    下書き（takayama/committee/drafts/）から数えたものと同じ。まとまりの最初の議案のときだけ、数の行を返す（ほかは None）"""
    nums = list(r["bill_numbers"])
    src_ex = r["shinsa"]["exchanges"]
    s_about = [about_bills_of(se) for se in src_ex]
    if not any(s_about):
        check("about_bills" not in rv, f"{label}: 札のあるやり取りが無いのに review に about_bills があります")
        return None
    gab = rv.get("about_bills") or {}
    check(isinstance(gab, dict) and set(gab) == CR_ABOUT_BILLS_KEYS, f"{label}: review の about_bills の項目が違います")
    want_labels = {n: bill_paren(bill_name_of.get((slug, n), "")) for n in nums}
    check(all(want_labels.values()), f"{label}: 件名のかっこの中が取れない議案があります {[n for n, v in want_labels.items() if not v]}")
    check(gab.get("labels") == want_labels and list((gab.get("labels") or {}).keys()) == nums, f"{label}: 札の議案の名前（件名のかっこの中）が違います")
    check(gab.get("tagged") == [x for x in s_about if x], f"{label}: review の about_bills.tagged が、やり取りの札を記録の順に並べたものと違います")
    drs = [d for d in drafts_of(slug) if d.get("committee") == r["committee"] and list(d.get("bill_numbers") or []) == nums]
    check(len(drs) == 1, f"{label}: 札を数え直す下書きが1つに決まりません（{len(drs)}）")
    d_about = [about_bills_of(e) for e in drs[0]["shinsa"].get("exchanges") or []] if len(drs) == 1 else []
    d_tagged = [x for x in d_about if x]
    d_unnamed = [n for n in nums if not any(n in x for x in d_about)]
    g_tagged = gab.get("tagged") or []
    g_unnamed = [n for n in nums if not any(n in x for x in g_tagged)]
    check(len(d_about) == len(src_ex) and d_tagged == g_tagged, f"{label}: 札のあるやり取りの数か札が、下書きから数えたものと違います（生成 {len(g_tagged)} / 下書き {len(d_tagged)}）")
    check(g_unnamed == d_unnamed, f"{label}: 名指しの問いが無い議案が、下書きから数えたものと違います（生成 {len(g_unnamed)} / 下書き {len(d_unnamed)}）")
    about_bills_totals["reviews"] += 1
    if bill_number != nums[0]:
        return None
    about_bills_totals["groups"] += 1
    about_bills_totals["bills"] += len(nums)
    about_bills_totals["tagged"] += len(d_tagged)
    about_bills_totals["unnamed"] += len(d_unnamed)
    return (
        f"    {nums[0]}〜{nums[-1]}（{len(nums)}件）: 札のあるやり取り {len(d_tagged)} / 札の無いやり取り {len(src_ex) - len(d_tagged)}"
        f"（2つ以上の議案 {sum(1 for x in d_tagged if len(x) > 1)}） / 名指しの問いが無い議案 {len(d_unnamed)}（下書きから数えた数と同じ）"
    )
# 採決のあとの協議（令和6年3月の議第39号。まとめたファイルの shinsa.after_vote。2026-12-17 追加）
CR_AFTER_VOTE_KEYS = {"announced", "opening", "statements", "decided"}
# 無くてよいもの（2026-12-18、令和5年 第7段階 F）：next_day は、まとめたファイルにあるときだけ（令和6年3月の議第39号）。
# conveyed（同じ日に委員長が理事者に述べた言葉）は、まとめたファイルにあるときだけ（令和5年9月の議第103号）
CR_AFTER_VOTE_STATEMENT_KEYS = {"no", "speaker", "speaker_is_member", "summary"}
# 話し手の肩書（副委員長の ○ の発言だけ。2026-12-18）。委員の ◆ の発言は持たない
CR_SPEAKER_TITLE_KEY = "speaker_title"
VICE_CHAIR = "副委員長"
# 委員間討議の発言に speaker_title を付けない会期（convert_sessions.py の DISCUSSION_TITLE_LEGACY_SESSIONS と同じものを、ここで別に持つ）。
# この形を入れる前にまとめたファイルがあった会期。前からの review を一字も変えないため
CR_DISCUSSION_TITLE_LEGACY_SESSIONS = {
    "reiwa5-12-teireikai", "reiwa6-03-teireikai", "reiwa6-06-teireikai", "reiwa6-09-teireikai",
    "reiwa6-12-teireikai", "reiwa7-03-teireikai", "reiwa7-06-teireikai", "reiwa7-09-teireikai",
    "reiwa7-12-teireikai", "reiwa8-03-teireikai", "reiwa8-06-teireikai", "reiwa8-09-teireikai",
}
# 討議をするかを決めた所（review.discussion.proposal。令和5年9月の議第83号・認第1号・認第5号。2026-12-18）
CR_PROPOSAL_KEYS = {"statements", "standing", "result"}
CR_PROPOSAL_RESULTS = {"held": True, "not_held": False}
proposal_totals = {"reviews": 0, "held": 0, "not_held": 0}
after_vote_totals = {"reviews": 0, "conveyed": 0, "next_day": 0}


def is_member_head(sg: dict | None, speaker: str) -> tuple[bool, str | None]:
    """委員の発言の始めの見出しか（◆ か、副委員長の ○）と、そのときの肩書（◆ は None、○ は「副委員長」）。"""
    if not sg or sg.get("speaker") != speaker:
        return False, None
    if sg["marker"] == "◆":
        return True, None
    if sg["marker"] == "○" and sg["role"] == VICE_CHAIR:
        return True, VICE_CHAIR
    return False, None


def member_head_starts(segs: list[dict], a: int, z: int) -> list[int]:
    """範囲 a〜z の、委員の発言（◆ と副委員長の ○）の始めの行。"""
    return sorted(x["start_line"] for x in segs if a <= x["start_line"] <= z and (x["marker"] == "◆" or (x["marker"] == "○" and x["role"] == VICE_CHAIR)))
TOP_ROLES = {"市長", "副市長", "教育長"}  # 記録の字のままの欄では、氏が入っていても記録の字のまま（2026-12-17）
STAFF_SUFFIX = r"(?:市長|副市長|部長|課長|室長|所長|局長|署長|消防長|教育長|参事|担当監|監|係長|職員|主幹|主査|さん|君|氏)"


def after_vote_verbatim(gav) -> set[str]:
    """生成物の採決のあとの協議のうち、記録の字のままの欄（採決の前の言葉・始めの言葉・委員長の言葉・決まったこと・翌日の言葉。
    verify_after_vote で記録の行と一字も同じことを見たもの）の字。"""
    if not isinstance(gav, dict):
        return set()
    out = {*gav.get("announced", []), gav.get("opening"), *gav.get("decided", []),
           *(x.get("text") for x in gav.get("statements", []) if x.get("chair")),
           *(x.get("text") for x in (gav.get("next_day") or {}).get("words", [])),
           *((gav.get("conveyed") or {}).get("words") or [])}
    return {t for t in out if isinstance(t, str)}


def staff_name_hits(texts: list[str], staff: list[dict], verbatim: set[str]) -> list[str]:
    """理事者・事務局の氏名（氏名そのもの、空白なし、「氏＋役職」）が入っている字があれば、その人の役職を返す（氏名は返さない）。
    記録の字のままの欄（verbatim）は、市長・副市長・教育長の氏が入っていても記録の字のまま（チャットの側の決定、2026-12-17）。
    職員などの氏名は、そこでも止める（市長と同じ氏の職員がいるので、市長・副市長・教育長の「氏＋その役職」の字を除いてから見る）。"""
    top_forms = sorted({x["name"].split("　")[0] + x["role"] for x in staff if x["role"] in TOP_ROLES and "　" in x["name"]},
                       key=len, reverse=True)

    def without_top(t: str) -> str:
        if t in verbatim:
            for form in top_forms:
                t = t.replace(form, "")
        return t

    hits: list[str] = []
    for x in staff:
        full = x["name"].replace("　", "")
        sur = x["name"].split("　")[0] if "　" in x["name"] else None
        for t0 in texts:
            if x["role"] in TOP_ROLES and t0 in verbatim:
                continue
            t = without_top(t0)
            hit = full in t or (x["name"] in t)
            if sur is not None:
                hit = hit or re.search(re.escape(sur) + STAFF_SUFFIX, t) is not None
            else:
                hit = hit or re.search(re.escape(full[:2]) + STAFF_SUFFIX, t) is not None or re.search(re.escape(full[:3]) + STAFF_SUFFIX, t) is not None
            if hit:
                hits.append(x["role"])
    return hits


def all_strings(o) -> list[str]:
    if isinstance(o, str):
        return [o]
    if isinstance(o, dict):
        return [x for v in o.values() for x in all_strings(v)]
    if isinstance(o, list):
        return [x for v in o for x in all_strings(v)]
    return []


def record_rows(f: str) -> list[str]:
    """委員会の記録の行の本文（行の頭の「記号＋見出し＋全角の空白」と、頭と終わりの全角の空白を除く）。"""
    rec = (IINKAI_DIR / f).read_text(encoding="utf-8").split("\n")
    return [re.sub(r"^[○◆◎][^　]+　", "", x.rstrip("\r")).strip("　") for x in rec]


def verify_after_vote(label: str, bill_number: str, sav: dict, gav, sh: dict, members: set[str]) -> str:
    """採決のあとの協議（まとめたファイルの shinsa.after_vote。令和6年3月の議第39号。2026-12-17 追加）。
    生成物の字のまま持つもの（採決の前の委員長の言葉・始めの言葉・委員長の言葉・決まったこと・翌日の言葉）を、記録の行で引いて比べる
    （まとめたファイルを信じない）。発言は話し手と要約がまとめたファイルと同じで、範囲の ◆・◎ がちょうど1回ずつ入る。数を数え直して返す"""
    w = f"{label} 採決のあとの協議"
    after_vote_totals["reviews"] += 1
    want_keys = CR_AFTER_VOTE_KEYS | ({"next_day"} if "next_day" in sav else set()) | ({"conveyed"} if "conveyed" in sav else set())
    check(isinstance(gav, dict) and set(gav) == want_keys, f"{w}: 項目が違います {sorted(set(gav or {}) ^ want_keys)}")
    gav = gav if isinstance(gav, dict) else {}
    f = sav["file"]
    rows = record_rows(f)
    segs = [x for x in json.loads((SPLIT_IINKAI_DIR / f.replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["segments"] if x["kind"] == "speech"]

    def seg_at(ln: int) -> dict | None:
        return next((x for x in segs if x["start_line"] <= ln <= x["end_line"]), None)

    def is_chair(ln: int) -> bool:
        sg = seg_at(ln)
        return bool(sg) and sg["marker"] == "○" and sg["role"] == "委員長"

    a, z = sav["range"]
    res_lines = [x["line"] for x in sh["results"]]
    check(sav["date"] == sh["date"] and f == sh["file"] and f.startswith(sav["date"] + "_"), f"{w}: 日か記録が、採決の記録と違います")
    check(a > max(res_lines), f"{w}: 範囲（{a}行〜）が採決の結果より後ではありません")
    # 採決の前の委員長の言葉（announced。無い下書きは空）：委員長の発言の行で、委員間討議の発言より後・採決の結果より前、記録の字のまま
    sann = sav.get("announced") or []
    dis_lines = [ln for x in sh["discussion"].get("statements") or [] for ln in (x.get("lines") or [x.get("line")]) if ln]
    for x in sann:
        check(is_chair(x["line"]) and rows[x["line"] - 1] == x["text"], f"{w}: 採決の前の委員長の言葉（{x['line']}行）が、記録の委員長の行と一字も同じではありません")
        check(max(dis_lines or [0]) < x["line"] < min(res_lines), f"{w}: 採決の前の委員長の言葉（{x['line']}行）が、委員間討議のあと・採決の結果の前にありません")
    check(gav.get("announced") == [rows[x["line"] - 1] for x in sann], f"{w}: 採決の前の委員長の言葉が、記録の行と違います")
    op = sav["opening"]
    check(a <= op["line"] <= z and is_chair(op["line"]) and gav.get("opening") == rows[op["line"] - 1] == op["text"], f"{w}: 始めの言葉が、記録の {op['line']} 行（委員長）と一字も同じではありません")
    sst, gst = sav["statements"], gav.get("statements") or []
    check(len(sst) == len(gst), f"{w}: 発言と委員長の言葉の数が違います")
    used: list[int] = []
    n_member = n_staff = n_chair = 0
    for ss, gs in zip(sst, gst):
        if ss.get("chair") is True:
            n_chair += 1
            check(set(gs) == CR_CHAIR_STATEMENT_KEYS and gs.get("chair") is True, f"{w} 委員長の言葉 {ss['line']}行: 項目が違います")
            check(a <= ss["line"] <= z and is_chair(ss["line"]) and gs.get("text") == ss["text"] and bool(ss["text"]) and ss["text"] in rows[ss["line"] - 1],
                  f"{w} 委員長の言葉 {ss['line']}行: 記録のその行（委員長の発言）にありません")
            continue
        mem = ss["speaker"] in members
        titles = set()
        for ln in ss["lines"]:
            sg = next((x for x in segs if x["start_line"] == ln), None)
            # 委員は ◆ か副委員長の ○（令和5年9月の議第103号の358行。2026-12-18）、委員でない人は ◎ の役職
            head_ok, title = is_member_head(sg, ss["speaker"]) if mem else (bool(sg) and sg["marker"] == "◎" and sg["role"] == ss["speaker"], None)
            check(head_ok and a <= ln <= z, f"{w} 発言{ss['no']}: {ln} 行が {ss['speaker']} の発言の始めではありません")
            titles.add(title)
            used.append(ln)
        check(len(titles) == 1, f"{w} 発言{ss['no']}: 行によって話し手の肩書が違います")
        title = next(iter(titles)) if len(titles) == 1 else None
        want_skeys = CR_AFTER_VOTE_STATEMENT_KEYS | ({CR_SPEAKER_TITLE_KEY} if title else set())
        check(set(gs) == want_skeys and gs.get(CR_SPEAKER_TITLE_KEY) == title, f"{w} 発言{ss['no']}: 項目か話し手の肩書が違います")
        check(gs.get("no") == ss["no"] and gs.get("speaker") == ss["speaker"] and gs.get("summary") == ss["summary"], f"{w} 発言{ss['no']}: 話し手か要約がまとめたファイルと違います")
        check(gs.get("speaker_is_member") is mem, f"{w} 発言{ss['no']}: speaker_is_member が違います")
        if mem:
            n_member += 1
        else:
            n_staff += 1
    # 範囲の ◆・◎・副委員長の ○（2026-12-18 から）がちょうど1回ずつ
    want_q = sorted(set(member_head_starts(segs, a, z)) | {x["start_line"] for x in segs if a <= x["start_line"] <= z and x["marker"] == "◎"})
    check(sorted(used) == want_q, f"{w}: 範囲の ◆・◎・副委員長の ○ の発言が、ちょうど1回ずつ入っていません")
    check([x["no"] for x in sst if not x.get("chair")] == list(range(1, n_member + n_staff + 1)), f"{w}: 発言の no が1から順ではありません")
    sdec = sav["decided"]
    for x in sdec:
        check(a <= x["line"] <= z and rows[x["line"] - 1] == x["text"], f"{w}: 決まったこと（{x['line']}行）が記録の行と一字も同じではありません")
    check(gav.get("decided") == [rows[x["line"] - 1] for x in sdec], f"{w}: 決まったことの字が記録と違います")
    # 同じ日に委員長が理事者に述べた言葉（conveyed。令和5年9月の議第103号の369行。2026-12-18 追加）：協議と同じ日の記録の、協議の範囲の中で
    # 決まったことより後の委員長の行と一字も同じ。opening・decided・委員長の言葉の行と二重にしない
    scv = sav.get("conveyed")
    n_conveyed = 0
    if scv is not None:
        gcv = gav.get("conveyed") or {}
        check(scv["date"] == sav["date"] and scv["file"] == f, f"{w}: 理事者への言葉の日か記録が、協議と違います")
        other = {op["line"], *(x["line"] for x in sdec), *(x["line"] for x in sst if x.get("chair") is True)}
        for x in scv["words"]:
            ok = a <= x["line"] <= z and is_chair(x["line"]) and x["line"] > max(y["line"] for y in sdec) and x["line"] not in other
            check(ok and rows[x["line"] - 1] == x["text"], f"{w}: 理事者への言葉（{x['line']}行）が、決まったことより後の委員長の行と一字も同じではありません")
        check(set(gcv) == {"date", "words"} and gcv.get("date") == scv["date"] and gcv.get("words") == [rows[x["line"] - 1] for x in scv["words"]],
              f"{w}: 理事者への言葉が、記録の行と違います")
        n_conveyed = len(scv["words"])
        after_vote_totals["conveyed"] += 1
    nd = sav.get("next_day")
    n_next = 0
    if nd is not None:
        after_vote_totals["next_day"] += 1
        nrows = record_rows(nd["file"])
        nsegs = [x for x in json.loads((SPLIT_IINKAI_DIR / nd["file"].replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["segments"] if x["kind"] == "speech"]
        check(nd["file"].startswith(nd["date"] + "_") and nd["date"] > sav["date"], f"{w}: 翌日の言葉の日か記録が違います")
        gnd = gav.get("next_day") or {}
        check(gnd.get("date") == nd["date"] and gnd.get("words") == [{"role": x["role"], "text": x["text"]} for x in nd["words"]], f"{w}: 翌日の言葉がまとめたファイルと違います")
        for x in nd["words"]:
            sg = next((y for y in nsegs if y["start_line"] <= x["line"] <= y["end_line"]), None)
            body = nrows[x["line"] - 1]
            # 行の頭から終わりまで記録の字のまま。長い言葉（市長の言葉）は、行の頭から「。」まではよい（頭を除いたものは止める）
            same = x["text"] == body or (body.startswith(x["text"]) and x["text"].endswith("。"))
            check(bool(sg) and sg["role"] == x["role"] and bool(x["text"]) and same, f"{w}: 翌日の言葉（{x['line']}行）が記録の行（{x['role']}）と合いません")
        n_next = len(nd["words"])
    return (
        f"    {bill_number} 採決のあとの協議: 委員の発言 {n_member} / 議会事務局などの発言 {n_staff} / 委員長の言葉 {n_chair}"
        f" / 採決の前の委員長の言葉 {len(sann)} / 決まったこと {len(sdec)} / 理事者への言葉 {n_conveyed} / 翌日の言葉 {n_next}"
    )


def verify_proposal(label: str, bill_number: str, sdis: dict, gdis: dict, f: str, members: set[str]) -> str:
    """討議をするかを決めた所（まとめたファイルの shinsa.discussion.proposal。令和5年9月の議第83号・認第1号・認第5号。2026-12-18 追加）。
    委員長の言葉と起立の行（起立を求めた言葉・〔賛成者起立〕・結果の言葉）が、記録のその行に字のままあること（まとめたファイルを信じずに
    記録から引く）。発言は話し手と要約がまとめたファイルと同じで、範囲の ◆（と副委員長の ○）がちょうど1回ずつ入ること。
    result と discussion.held が食い違わないこと。数を数え直して返す"""
    w = f"{label} 討議をするかを決めた所"
    spr = sdis["proposal"]
    gpr = gdis.get("proposal")
    check(isinstance(gpr, dict) and set(gpr) == CR_PROPOSAL_KEYS, f"{w}: 項目が違います {sorted(set(gpr or {}) ^ CR_PROPOSAL_KEYS)}")
    gpr = gpr if isinstance(gpr, dict) else {}
    res = spr["result"]
    check(res in CR_PROPOSAL_RESULTS and gpr.get("result") == res, f"{w}: result がまとめたファイルと違うか、held・not_held ではありません")
    check(CR_PROPOSAL_RESULTS.get(res) is bool(sdis["held"]) and gdis.get("held") is bool(sdis["held"]), f"{w}: result（{res}）と委員間討議の held（{sdis['held']}）が食い違います")
    rows = record_rows(f)
    segs = [x for x in json.loads((SPLIT_IINKAI_DIR / f.replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["segments"] if x["kind"] == "speech"]

    def seg_at(ln: int) -> dict | None:
        return next((x for x in segs if x["start_line"] <= ln <= x["end_line"]), None)

    def is_chair(ln: int) -> bool:
        sg = seg_at(ln)
        return bool(sg) and sg["marker"] == "○" and sg["role"] == "委員長"

    a, z = spr["lines"]
    sst, gst = spr["statements"], gpr.get("statements") or []
    check(len(sst) == len(gst), f"{w}: 発言と委員長の言葉の数が違います")
    used: list[int] = []
    chair_lines: list[int] = []
    order: list[int] = []
    n_member = n_chair = 0
    for ss, gs in zip(sst, gst):
        if ss.get("chair") is True:
            n_chair += 1
            check(set(gs) == CR_CHAIR_STATEMENT_KEYS and gs.get("chair") is True, f"{w} 委員長の言葉 {ss['line']}行: 項目が違います")
            check(a <= ss["line"] <= z and is_chair(ss["line"]) and gs.get("text") == ss["text"] and bool(ss["text"]) and ss["text"] in rows[ss["line"] - 1],
                  f"{w} 委員長の言葉 {ss['line']}行: 記録のその行（委員長の発言）にありません")
            chair_lines.append(ss["line"])
            order.append(ss["line"])
            continue
        n_member += 1
        check(ss["speaker"] in members, f"{w} 発言{ss['no']}: 発言した人が出席者の一覧の委員にいません")
        titles = set()
        for ln in ss["lines"]:
            ok, title = is_member_head(next((x for x in segs if x["start_line"] == ln), None), ss["speaker"])
            check(ok and a <= ln <= z, f"{w} 発言{ss['no']}: {ln} 行が {ss['speaker']} の発言（◆ か副委員長の ○）の始めではありません")
            titles.add(title)
            used.append(ln)
        check(len(titles) == 1, f"{w} 発言{ss['no']}: 行によって話し手の肩書が違います")
        title = next(iter(titles)) if len(titles) == 1 else None
        want_skeys = CR_STATEMENT_KEYS | ({CR_SPEAKER_TITLE_KEY} if title else set())
        check(set(gs) == want_skeys and gs.get(CR_SPEAKER_TITLE_KEY) == title, f"{w} 発言{ss['no']}: 項目か話し手の肩書が違います")
        check(gs.get("no") == ss["no"] and gs.get("speaker") == ss["speaker"] and gs.get("summary") == ss["summary"], f"{w} 発言{ss['no']}: 話し手か要約がまとめたファイルと違います")
        order.append(min(ss["lines"]))
    check(order == sorted(order), f"{w}: 発言と委員長の言葉が記録の順ではありません")
    check(sorted(used) == member_head_starts(segs, a, z), f"{w}: 範囲の ◆・副委員長の ○ の発言が、ちょうど1回ずつ入っていません")
    check([x["no"] for x in sst if not x.get("chair")] == list(range(1, n_member + 1)), f"{w}: 発言の no が1から順ではありません")
    # 起立の行：範囲の中、記録の順、委員長の行か〔…〕の行で、行と一字も同じ。委員長の言葉の行と二重にしない。終わりは結果の言葉（委員長）
    sstd = spr["standing"]
    std_lines = [x["line"] for x in sstd]
    check(bool(sstd) and std_lines == sorted(set(std_lines)) and all(a <= ln <= z for ln in std_lines) and min(std_lines) > max(order or [0]),
          f"{w}: 起立の行が、範囲の中の、発言と委員長の言葉より後の記録の順ではありません")
    check(not set(std_lines) & set(chair_lines), f"{w}: 起立の行が委員長の言葉の行と重なっています")
    for x in sstd:
        body = rows[x["line"] - 1]
        check((is_chair(x["line"]) or (body.startswith("〔") and body.endswith("〕"))) and body == x["text"],
              f"{w}: 起立の行（{x['line']}行）が、記録の委員長の行か〔…〕の行と一字も同じではありません")
    check(bool(sstd) and is_chair(std_lines[-1]), f"{w}: 起立の行の終わりが、委員長の結果の言葉ではありません")
    check(gpr.get("standing") == [rows[x["line"] - 1] for x in sstd], f"{w}: 起立の行の字が記録と違います")
    proposal_totals["reviews"] += 1
    proposal_totals[res] += 1
    return (
        f"    {bill_number} 討議をするかを決めた所: 結果 {res} / 委員の発言 {n_member} / 委員長の言葉 {n_chair} / 起立の行 {len(sstd)}"
    )


# 請願の審査（まとめたファイルの shinsa.petition。令和5年6月の福祉文教 請願第1号。2026-12-18、令和5年 第11段階 F）
CR_PETITIONER = "請願者（参考人）"
CR_INTRODUCER = "紹介議員"
# 答えた人の種類（請願の審査の答えだけ）。ほかの議案の答弁の役職に、この2つは出ない
CR_PETITION_ANSWER_KINDS = (CR_PETITIONER, CR_INTRODUCER)
CR_PETITION_RESULTS = ("採択", "不採択")
CR_WITNESS_ROLE = "参考人"
CR_CHAIR_TITLE = "委員長"
petition_totals = {"reviews": 0, "hearing": 0, "hearing_petitioner": 0, "hearing_introducer": 0, "answered": 0, "unanswered": 0}
hidden_totals = {"sessions": [], "names": 0, "rows": 0}
cq_totals = {"n": 0}


def table_bill(slug: str, committee: str, nums: list[str]) -> dict | None:
    """委員会の表（committee_tool.py の SESSIONS）の、その審査の議案。表に無い会期・議案は None"""
    for c in (ct.SESSIONS.get(slug) or {}).values():
        if c["name"] == committee:
            return next((b for b in c["bills"] if b["bill_numbers"] == list(nums)), None)
    return None


def expected_petition_answer(sa: dict, f: str, introducers: list[str], w: str) -> dict | None:
    """まとめたファイルの請願の審査の答え → 生成物の答え（種類と氏名を分ける）。行は記録のその種類の発言の始め（記録から確かめる）"""
    segs = {x["start_line"]: x for x in json.loads((SPLIT_IINKAI_DIR / f.replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["segments"] if x["kind"] == "speech"}
    if sa["role"] == CR_PETITIONER:
        check(all(ln in segs and segs[ln]["marker"] == "◎" and segs[ln]["role"] == CR_WITNESS_ROLE for ln in sa["lines"]), f"{w}: 請願者の答えの行が、記録の ◎ 参考人の発言の始めではありません")
        return {"role": CR_PETITIONER, "summary": sa["summary"]}
    m = re.fullmatch(r"紹介議員（(.+)委員）", sa["role"])
    check(bool(m) and m.group(1) in introducers, f"{w}: 答えた人「{sa['role']}」が、請願者（参考人）でも紹介議員でもありません")
    if not m:
        return None
    name = m.group(1)
    check(all(ln in segs and segs[ln]["marker"] == "◆" and segs[ln]["speaker"] == name for ln in sa["lines"]), f"{w}: 紹介議員の答えの行が、記録のその委員の ◆ の発言の始めではありません")
    return {"role": CR_INTRODUCER, "speaker": name, "summary": sa["summary"]}


def petition_speech_once(w: str, f: str, rng: list[int], used: list[int]) -> None:
    """範囲の ◆・◎ の発言の始めが、used（下書きのどこかの欄の行）にちょうど1回ずつ入っていること"""
    segs = [x for x in json.loads((SPLIT_IINKAI_DIR / f.replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["segments"] if x["kind"] == "speech"]
    a, z = rng
    starts = sorted(x["start_line"] for x in segs if a <= x["start_line"] <= z and x["marker"] in ("◆", "◎"))
    check(sorted(used) == starts, f"{w}: 範囲の ◆・◎ が、ちょうど1回ずつ入っていません（足りない {sorted(set(starts) - set(used))} / 余る・重なる {sorted(set(x for x in used if used.count(x) > 1 or x not in starts))}）")


def petition_unanswered_of(w: str, f: str, xs: list[dict], members: set[str]) -> list[dict]:
    """答えの無い発言・問いの話し手を、記録の見出しから組み立てる（委員の ◆ は氏名、請願者の ◎ は「請願者（参考人）」）"""
    segs = {x["start_line"]: x for x in json.loads((SPLIT_IINKAI_DIR / f.replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["segments"] if x["kind"] == "speech"}
    out = []
    for x in xs:
        sg = [segs.get(ln) for ln in x["lines"]]
        ok = bool(sg) and all(sg)
        if ok and all(y["marker"] == "◆" for y in sg) and len({y["speaker"] for y in sg}) == 1 and sg[0]["speaker"] in members:
            out.append({"speaker": sg[0]["speaker"], "speaker_is_member": True})
        elif ok and all(y["marker"] == "◎" and y["role"] == CR_WITNESS_ROLE for y in sg):
            out.append({"speaker": CR_PETITIONER, "speaker_is_member": False})
        else:
            check(False, f"{w} 答えの無い発言 {x['lines']}: 委員の ◆ でも請願者の ◎ でもありません")
    return out


def cs_result_in(result: str, line: str) -> bool:
    """採決の最後の行に結果の字があるか（変換とは別に書く）。「採択」は「不採択」の字を除いた残りに。"""
    if result == "採択":
        return "採択" in line.replace("不採択", "")
    return bool(result) and result in line


def verify_petition(label: str, r: dict, rv: dict, members: set[str]) -> tuple[dict | None, str]:
    """請願の審査（まとめたファイルの shinsa.petition）。期待する review.petition を、まとめたファイルと記録から組み立てて比べる。
    字のままの欄（参考人招致の始めと終わりの言葉・審査の日の始めの言葉と質疑を終える言葉・採決の行）は記録のその行にある。
    参考人招致の回・2回目の論点整理の回・審査の日の範囲の ◆・◎ は、ちょうど1回ずつ（挨拶の欄を含めて）。
    答えた人の種類は「請願者（参考人）」か「紹介議員」（紹介議員は氏名を付ける）。返すのは期待する petition と、照合の表の1行"""
    w = f"{label} 請願の審査"
    sh = r["shinsa"]
    sp = sh["petition"]
    hr = sp["hearing"]
    tb = table_bill(r["session"], r["committee"], r["bill_numbers"]) or {}
    tp = tb.get("petition") or {}
    check(bool(tp), f"{w}: 表（committee_tool.py）にこの議案の petition がありません")
    check(sp["result"] in CR_PETITION_RESULTS and sp["result"] == tp.get("result"), f"{w}: result「{sp['result']}」が表と違うか、採択・不採択のどれでもありません")
    check(sp["introducers"] == tp.get("introducers") and all(x in members for x in sp["introducers"]), f"{w}: 紹介議員が表と違うか、出席者の一覧の委員にいません")
    th = tp.get("hearing") or {}
    check(hr["date"] == th.get("shinsa", {}).get("date") and hr["file"] == th.get("shinsa", {}).get("file") and hr["range"] == th.get("range"), f"{w}: 参考人招致の日・記録・範囲が表と違います")
    hrows = record_rows(hr["file"])
    srows = record_rows(sh["file"])
    # 字のままの欄：参考人招致の始めと終わりの言葉は行と一字も同じ、審査の日の始めの言葉は行の中の文、質疑を終える言葉は行の中の字、採決の行は行と一字も同じ
    for key in ("opening", "closing"):
        for x in hr[key]:
            check(hrows[x["line"] - 1] == x["text"], f"{w}: 参考人招致の {key} が記録の {x['line']} 行と一字も同じではありません")
    check([x["line"] for x in hr["opening"]] == th.get("opening_lines") and [x["line"] for x in hr["closing"]] == th.get("closing_lines"), f"{w}: 参考人招致の始めと終わりの言葉の行が表と違います")
    for x in sp["opening"]:
        check(x["line"] in tp.get("opening_lines", []) and bool(x["text"]) and x["text"] in srows[x["line"] - 1], f"{w}: 審査の日の始めの言葉が、記録の {x['line']} 行（表の opening_lines）にありません")
    check(sp["close"]["line"] == tp.get("close_line") and bool(sp["close"]["text"]) and sp["close"]["text"] in srows[sp["close"]["line"] - 1], f"{w}: 質疑を終える言葉が、記録の {sp['close']['line']} 行にありません")
    for x in sh["results"]:
        check(srows[x["line"] - 1] == x["text"], f"{w}: 採決の行が記録の {x['line']} 行と一字も同じではありません")
    check(bool(sh["results"]) and cs_result_in(sp["result"], sh["results"][-1]["text"]), f"{w}: 採決の最後の行に「{sp['result']}」がありません")
    # 範囲の ◆・◎ がちょうど1回ずつ（参考人招致の回は挨拶の欄を含めて。2回目の論点整理の回は委員の発言。審査の日はやり取り・答えの無い問い・委員間討議）
    used_h = list(hr["explanation"]["lines"])
    for e in hr["exchanges"]:
        used_h += e["question_lines"] + [ln for a in e["answers"] for ln in a["lines"]]
    used_h += [ln for x in hr["unmatched"] + hr["greetings"] for ln in x["lines"]]
    petition_speech_once(f"{w} 参考人招致", hr["file"], hr["range"], used_h)
    trm = tp.get("ronten_more_statements") or {}
    petition_speech_once(f"{w} 2回目の論点整理", trm.get("shinsa", {}).get("file", ""), trm.get("range", [0, -1]), [ln for x in sp["ronten_more_statements"] for ln in x["lines"]])
    used_s = [ln for e in sh["exchanges"] for ln in e["question_lines"] + [x for a in e["answers"] for x in a["lines"]]]
    used_s += [ln for x in sh.get("unmatched") or [] for ln in x["lines"]]
    used_s += [ln for x in sh["discussion"].get("statements") or [] if not x.get("chair") for ln in x["lines"]]
    petition_speech_once(f"{w} 審査の日", sh["file"], sh["range"], used_s)
    # 挨拶の欄は、記録の短い「ありがとう」の発言だけ（数えない・画面に出さない）
    hsegs = {x["start_line"]: x for x in json.loads((SPLIT_IINKAI_DIR / hr["file"].replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["segments"] if x["kind"] == "speech"}
    for x in hr["greetings"]:
        for ln in x["lines"]:
            sg = hsegs.get(ln)
            body = "".join(re.sub(r"^[○◆◎][^　]+　", "", t).strip("　") for t in sg["text"].split("\r\n")) if sg else ""
            check(bool(sg) and len(body) <= ct.GREETING_MAX and "ありがとう" in body, f"{w}: 挨拶の欄の {ln} 行が、短い「ありがとう」の発言ではありません")
    # 期待する petition（行番号・ファイル・range・reason・挨拶の欄は持たない）
    check(set(hr["explanation"]) == {"lines", "speaker", "summary"} and hr["explanation"]["speaker"] == CR_PETITIONER, f"{w}: 請願者の説明の話し手が「{CR_PETITIONER}」ではありません")
    check(all(ln in hsegs and hsegs[ln]["marker"] == "◎" and hsegs[ln]["role"] == CR_WITNESS_ROLE for ln in hr["explanation"]["lines"]), f"{w}: 請願者の説明の行が ◎ 参考人の発言の始めではありません")
    hex_ = []
    n_pet = n_int = 0
    for e in hr["exchanges"]:
        we = f"{w} 参考人招致のやり取り{e['no']}"
        titles = {hsegs[ln]["role"] for ln in e["question_lines"] if ln in hsegs and hsegs[ln]["speaker"] == e["questioner"]}
        check(len(titles) == 1 and titles <= {"委員", "副委員長"} and e["questioner"] in members, f"{we}: 尋ねた人が委員の発言の見出しと合いません")
        ans = [expected_petition_answer(a, hr["file"], sp["introducers"], we) for a in e["answers"]]
        n_pet += any(a and a["role"] == CR_PETITIONER for a in ans)
        n_int += any(a and a["role"] == CR_INTRODUCER for a in ans)
        hex_.append({"no": e["no"], "questioner": e["questioner"], "questioner_title": next(iter(titles), None), "question": e["question_summary"], "answers": ans})
    want = {
        "result": sp["result"],
        "introducers": list(sp["introducers"]),
        "hearing": {
            "date": hr["date"],
            "opening": [x["text"] for x in hr["opening"]],
            "explanation": {"role": CR_PETITIONER, "summary": hr["explanation"]["summary"]},
            "exchanges": hex_,
            "unanswered": petition_unanswered_of(f"{w} 参考人招致", hr["file"], hr["unmatched"], members),
            "closing": [x["text"] for x in hr["closing"]],
        },
        "ronten_more_statements": [{"no": x["no"], "speaker": x["speaker"], "summary": x["summary"]} for x in sp["ronten_more_statements"]],
        "opening": [x["text"] for x in sp["opening"]],
        "unanswered": petition_unanswered_of(f"{w} 審査の日", sh["file"], sh.get("unmatched") or [], members),
        "close": sp["close"]["text"],
    }
    check(rv.get("petition") == want, f"{w}: review.petition が、まとめたファイルと記録から組み立てたものと違います")
    for e in want["hearing"]["exchanges"]:
        check(all(a and a["role"] in CR_PETITION_ANSWER_KINDS for a in e["answers"]), f"{w}: 参考人招致の答えた人の種類が、請願者（参考人）・紹介議員のどちらでもありません")
    petition_totals["reviews"] += 1
    petition_totals["hearing"] += len(hex_)
    petition_totals["hearing_petitioner"] += n_pet
    petition_totals["hearing_introducer"] += n_int
    petition_totals["answered"] += len(sh["exchanges"])
    petition_totals["unanswered"] += len(want["unanswered"])
    return want, (
        f"    {r['bill_numbers'][0]}: 請願の審査（結果 {sp['result']}）/ 参考人招致のやり取り {len(hex_)}（請願者への問い {n_pet}・紹介議員への問い {n_int}）"
        f"/ 答えの無い発言 {len(want['hearing']['unanswered'])} / 2回目の論点整理の発言 {len(want['ronten_more_statements'])}"
        f" / 審査の日の質疑 {len(sh['exchanges']) + len(want['unanswered'])}（答えのあるもの {len(sh['exchanges'])}・答えの無い問い {len(want['unanswered'])}）"
    )


def verify_hidden_names(gen: dict) -> str:
    """下書きに出さない氏名（委員会の表の hidden_names。請願者・医師・病院長）が、その会期の生成物（議案・一般質問・委員会の審査の
    すべての欄）に無いこと。氏名は committee_tool.py の hidden_names と同じに、表の記録の位置から実行時に取り出す（ここにも書かない）。
    当たるのは、hidden_names を持つ委員会の会期の分だけ（ほかの会期の、同じ氏の別の話で止まらないように）。知らせる文に氏名を出さない"""
    for slug, cs in ct.SESSIONS.items():
        words: dict[str, set[str]] = {}
        for c in cs.values():
            got, errs = ct.hidden_names(c)
            for e in errs:
                check(False, f"出さない氏名 {slug}: {e}")
            for who, ws in got.items():
                words.setdefault(who, set()).update(ws)
        if not words:
            continue
        rows = [b for b in gen["bills"] if b["session_slug"] == slug]
        rows += [q for q in gen["generalQuestions"] if q["session_slug"] == slug]
        rows += [x for x in gen.get("committeeReviews", []) if x["session_slug"] == slug]
        for row in rows:
            # 値もキーも（JSON の字のまま全部）
            texts = [json.dumps(row, ensure_ascii=False)]
            where = f"{slug} {row.get('bill_number') or row.get('questioner_name') or ''}"
            for who, ws in words.items():
                if any(wd in t for t in texts for wd in ws):
                    check(False, f"出さない氏名 {where}: {who}の氏名（または氏）が入っています")
        hidden_totals["sessions"].append(slug)
        hidden_totals["names"] += sum(len(ws) for ws in words.values())
        hidden_totals["rows"] += len(rows)
    if ct.hidden_redacted_note():
        return "  " + ct.hidden_redacted_note()
    return (
        f"  出さない氏名（委員会の表の hidden_names）：{len(hidden_totals['sessions'])} 会期（{'・'.join(hidden_totals['sessions'])}）の"
        f"議案・一般質問・委員会の審査 {hidden_totals['rows']} 行のすべての欄に、記録から取り出した {hidden_totals['names']} 個の字が無い"
    )


def verify_committee_reviews(gen: dict) -> str:
    """委員会の審査の照合。期待する値は、まとめたファイル（*.committee.json）からここで別に組み立てる。"""
    gen_rs = gen.get("committeeReviews", [])
    bill_keys = {(b["session_slug"], b["bill_number"]) for b in gen["bills"]}
    bill_name_of = {(b["session_slug"], b["bill_number"]): b["name"] for b in gen["bills"]}
    by_key = {}
    for g in gen_rs:
        k = (g.get("session_slug"), g.get("bill_number"), g.get("committee_name"))
        check(k not in by_key, f"委員会の審査が重なっています: {k}")
        by_key[k] = g
    n_reviews = n_ex = n_ans = n_staff = 0
    count_lines: list[str] = []
    matched: set = set()
    for path in sorted(COMMITTEE_DIR.glob("*.committee.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        slug = raw["session_slug"]
        for r in raw["reviews"]:
          nums = r["bill_numbers"]
          check(bool(nums), f"委員会の審査 {slug} {r['committee']}: bill_numbers が空です")
          want_joint = "・".join(nums) if len(nums) > 1 else None
          group_rows = []
          for bill_number in nums:
            k = (slug, bill_number, r["committee"])
            label = f"委員会の審査 {slug} {bill_number}"
            g = by_key.get(k)
            check(g is not None, f"{label}: 生成物にありません")
            if g is None:
                continue
            matched.add(k)
            n_reviews += 1
            group_rows.append(g)
            check(k[:2] in bill_keys, f"{label}: 議案がありません")
            check(set(g) == CR_TOP_KEYS, f"{label}: 持ってよい項目と違います {sorted(set(g) ^ CR_TOP_KEYS)}")
            check(g.get("joint_key") == want_joint, f"{label}: joint_key が違います（生成 {g.get('joint_key')} / まとめ {want_joint}）")
            # 論点整理の回が無い委員会（予算決算特別委員会）は ronten が null。ronten_date も null
            srt = r.get("ronten")
            check(g.get("ronten_date") == (srt["date"] if srt else None), f"{label}: ronten_date が違います")
            sparts = r["shinsa"].get("parts") or []
            if sparts:
                # 区切りを持つ議案：審査の日は区切りの日（記録の順に、重ねずに）
                want_dates = sorted({x["date"] for x in sparts})
            else:
                want_dates = [r["shinsa"]["date"]]
            check(g.get("shinsa_dates") == want_dates, f"{label}: shinsa_dates が違います")

            # 出席者の一覧：委員と、理事者・事務局（区切りを持つ議案は、区切りの日の記録も合わせる）
            members: set[str] = set()
            staff: list[dict] = []
            smore = (srt or {}).get("more") or []
            roster_files = ([srt["file"]] if srt else []) + [m["file"] for m in smore] + [r["shinsa"]["file"]]
            # 連合審査会の議案（令和6年12月の議第100号）は、連合審査会の記録の出席者（2つの委員会の委員）も合わせる
            srg = r["shinsa"].get("rengou")
            if srg and srg["file"] not in roster_files:
                roster_files.append(srg["file"])
            roster_files += [x["file"] for x in sparts if x["file"] not in roster_files]
            # 採決のあとの協議がある議案（令和6年3月の議第39号）は、翌日の言葉の記録の出席者も合わせる（市長などの氏名が入っていないかを見るため）
            snd = (r["shinsa"].get("after_vote") or {}).get("next_day")
            if snd and snd["file"] not in roster_files:
                roster_files.append(snd["file"])
            for f in roster_files:
                roster = json.loads((SPLIT_IINKAI_DIR / f.replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["roster"]
                for x in roster:
                    if x["group"] == "出席議員":
                        members.add(x["name"].replace("　", ""))
                    else:
                        staff.append(x)
            n_staff = max(n_staff, len(staff))

            rv = g.get("review") or {}
            want_rkeys = CR_REVIEW_KEYS if (srt and srt["points"]) else CR_REVIEW_KEYS - {"other"}
            # 論点整理の回が無い委員会だけ、印 has_ronten: false を持つ（常任委員会は持たない）
            if not srt:
                want_rkeys = want_rkeys | {"has_ronten"}
                check(rv.get("has_ronten") is False, f"{label}: 論点整理の回が無い委員会の印 has_ronten が false ではありません")
                check(rv.get("points") == [] and rv.get("ronten_sources") == [] and rv.get("honkaigi_shitsugi") is None,
                      f"{label}: 論点整理の回が無いのに、論点・委員長のまとめ・本会議の質疑が入っています")
                check(g.get("point_count") == 0 and g.get("no_question_point_count") == 0, f"{label}: 論点整理の回が無いのに論点の数があります")
                for se in r["shinsa"]["exchanges"]:
                    check(not se.get("points") and se.get("point_clue") is None, f"{label} やり取り{se['no']}: 論点整理の回が無いのに論点の札があります")
            # 質疑が0問の議案だけ、委員長の言葉（no_question）を持つ
            snq = r["shinsa"].get("no_question")
            if snq:
                want_rkeys = want_rkeys | {"no_question"}
            if sparts:
                want_rkeys = want_rkeys | CR_PART_REVIEW_KEYS
            if smore:
                want_rkeys = want_rkeys | {"ronten_rounds"}
            if srg:
                want_rkeys = want_rkeys | {"rengou"}
            skz = r["shinsa"].get("keizoku")
            if skz:
                want_rkeys = want_rkeys | {"keizoku"}
            sca = r["shinsa"].get("chair_after")
            if sca:
                want_rkeys = want_rkeys | {"chair_after"}
            sav = r["shinsa"].get("after_vote")
            if sav:
                want_rkeys = want_rkeys | {"after_vote"}
            s_about = [about_bills_of(se) for se in r["shinsa"]["exchanges"]]
            if any(s_about):
                want_rkeys = want_rkeys | {"about_bills"}
            sres = r["shinsa"]["results"]
            if any(x.get("bill_result") is False for x in sres):
                want_rkeys = want_rkeys | {"result_kinds"}
            # 請願の審査（令和5年6月の請願第1号。2026-12-18）だけ petition を持つ
            spt = r["shinsa"].get("petition")
            if spt:
                want_rkeys = want_rkeys | {"petition"}
            check(set(rv) == want_rkeys, f"{label}: review の項目が違います {sorted(set(rv) ^ want_rkeys)}")
            if r["shinsa"]["exchanges"]:
                check(not snq, f"{label}: やり取りがあるのに、まとめたファイルに no_question があります")
            else:
                check(bool(snq), f"{label}: やり取りが無いのに、まとめたファイルに no_question（委員長の言葉）がありません")
                if snq:
                    check(rv.get("no_question") == snq["text"], f"{label}: 質疑が0問の委員長の言葉がまとめたファイルと違います")
            check(rv.get("joint_bills") == list(nums), f"{label}: joint_bills が違います")
            # 論点整理の回があって本会議の質疑の言葉が記録に無い議案（令和7年3月の議第12号）は null
            check(rv.get("honkaigi_shitsugi") == (srt["honkaigi_shitsugi"]["text"] if srt and srt.get("honkaigi_shitsugi") else None), f"{label}: 本会議の質疑の文が違います")
            # 採決のあとの理事者の発言：役職と要約がまとめたファイルと同じ。行は記録の理事者（◎）の発言の始めで、見出しの役職と同じ
            safter = r["shinsa"].get("after") or []
            gafter = rv.get("after")
            check(isinstance(gafter, list) and len(gafter) == len(safter), f"{label}: 採決のあとの発言の数が違います")
            if safter:
                asegs = {x["start_line"]: x for x in json.loads((SPLIT_IINKAI_DIR / r["shinsa"]["file"].replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["segments"] if x["kind"] == "speech"}
                last_result = max(x["line"] for x in r["shinsa"]["results"])
                for sa, ga in zip(safter, gafter or []):
                    check(set(ga) == CR_AFTER_KEYS, f"{label} 採決のあとの発言: 項目が違います {sorted(set(ga))}")
                    check(ga.get("role") == sa["role"] and ga.get("summary") == sa["summary"], f"{label} 採決のあとの発言: 役職か要約がまとめたファイルと違います")
                    for ln in sa["lines"]:
                        sg = asegs.get(ln)
                        check(bool(sg) and sg["marker"] == "◎" and sg["role"] == sa["role"], f"{label} 採決のあとの発言: {ln} 行が {sa['role']} の発言の始めではありません")
                        check(ln > last_result, f"{label} 採決のあとの発言: {ln} 行が採決の結果より後ではありません")
            all_src = [x["text"] for x in srt["sources"]] + [x["text"] for m in smore for x in m["sources"]] if srt else []
            check(rv.get("ronten_sources") == all_src, f"{label}: 委員長のまとめの全文が違います")
            want_round: dict[int, int] = {}
            if smore:
                # 回ごとに：日・議案・まとめの全文がまとめたファイルと同じで、まとめの文は記録のその行と一字も同じ
                more_bills = [n for m in smore for n in m["bill_numbers"]]
                # 同じ議案の論点整理の回が2つ（令和6年12月の議第106号・議第100号。ronten.more の議案がまとまりの議案と同じ）なら、
                # 1つ目の回の議案もまとまりの議案。そうでなければ（令和7年6月の議第63・68・69号）まとまりから more の議案を引いたもの
                same_bills = all(list(m["bill_numbers"]) == list(nums) for m in smore)
                main_bills = list(nums) if same_bills else [n for n in nums if n not in more_bills]
                want_rounds = [{"date": srt["date"], "bills": main_bills, "sources": [x["text"] for x in srt["sources"]]}]
                want_rounds += [{"date": m["date"], "bills": list(m["bill_numbers"]), "sources": [x["text"] for x in m["sources"]]} for m in smore]
                with_committee = any("committee" in m for m in smore)
                if with_committee:
                    want_rounds[0]["committee"] = r["committee"]
                    for wr_, m in zip(want_rounds[1:], smore):
                        wr_["committee"] = m.get("committee")
                hs = [(x.get("honkaigi_shitsugi") or {}).get("text") for x in [srt, *smore]]
                if len(set(hs)) != 1:
                    for wr_, h in zip(want_rounds, hs):
                        wr_["honkaigi_shitsugi"] = h
                # 同じ日の回は、委員会か議案が違えばよい（令和5年12月の総務環境 議第106〜108号。2026-12-18）
                check(len({(x["date"], x.get("committee"), tuple(x["bills"])) for x in want_rounds}) == len(want_rounds), f"{label}: 論点整理の回の日・委員会・議案が重なっています")
                grounds = rv.get("ronten_rounds")
                check(isinstance(grounds, list) and len(grounds) == len(want_rounds), f"{label}: 論点整理の回の数が違います")
                for i, (wr, gr) in enumerate(zip(want_rounds, grounds or []), start=1):
                    w = f"{label} 論点整理の回{i}"
                    want_round_keys = set(wr)
                    check(set(gr) == want_round_keys, f"{w}: 項目が違います {sorted(set(gr) ^ want_round_keys)}")
                    check(want_round_keys - CR_ROUND_KEYS <= {CR_ROUND_HONKAIGI_KEY, CR_COMMITTEE_KEY}, f"{w}: 想定外の項目")
                    if CR_COMMITTEE_KEY in wr:
                        check(gr.get("committee") == wr["committee"], f"{w}: 委員会がまとめたファイルと違います（生成 {gr.get('committee')} / まとめ {wr['committee']}）")
                    if CR_ROUND_HONKAIGI_KEY in wr:
                        check(gr.get("honkaigi_shitsugi") == wr["honkaigi_shitsugi"], f"{w}: 本会議の質疑の文がまとめたファイルと違います")
                    check(gr.get("date") == wr["date"] and gr.get("bills") == wr["bills"], f"{w}: 日か議案がまとめたファイルと違います（生成 {gr.get('date')} {gr.get('bills')} / まとめ {wr['date']} {wr['bills']}）")
                    check(gr.get("sources") == wr["sources"], f"{w}: 委員長のまとめの全文がまとめたファイルと違います")
                    rsrc = (srt if i == 1 else smore[i - 2])
                    rec = (IINKAI_DIR / rsrc["file"]).read_text(encoding="utf-8").split("\n")
                    check(rsrc["file"].startswith(wr["date"]), f"{w}: 記録のファイルの日が回の日と違います")
                    for x in rsrc["sources"]:
                        # 行の頭の発言の見出し（「○石原正裕委員長　」）は外して比べる（令和6年12月の議第100号・議第106号のまとめは見出しの行から始まる）
                        check(re.sub(r"^[○◆◎][^　]+　", "", rec[x["line"] - 1].rstrip("\r")).lstrip("　") == x["text"], f"{w}: まとめの文が記録の {x['line']} 行と一字も同じではありません")
                    if CR_ROUND_HONKAIGI_KEY in wr and rsrc.get("honkaigi_shitsugi"):
                        hx = rsrc["honkaigi_shitsugi"]
                        check(bool(hx.get("text")) and hx["text"] in rec[hx["line"] - 1], f"{w}: 本会議の質疑の文が記録の {hx['line']} 行にありません")
                for i, m in enumerate(smore, start=2):
                    for no in m["point_nos"]:
                        want_round[no] = i
            check(rv.get("results") == [x["text"] for x in r["shinsa"]["results"]], f"{label}: 結果の文が違います")
            # 議案の結果でない採決の印（まとめたファイルの bill_result: false と kind。令和6年12月の議第100号の継続審査の採決）。
            # 印の行は、その採決の言葉（「継続審査」）を記録の文字のまま含み、印の無い行は含まない
            # （まとめたファイルを信じずに、どの議案の結果の文からも確かめる。印が外れたら、ここで止まる）
            want_kinds = [x.get("kind") if x.get("bill_result") is False else None for x in sres]
            g_kinds = rv.get("result_kinds") if "result_kinds" in rv else [None] * len(sres)
            if "result_kinds" in want_rkeys:
                check(g_kinds == want_kinds, f"{label}: 議案の結果でない採決の印がまとめたファイルと違います（生成 {g_kinds} / まとめ {want_kinds}）")
                check(any(k is None for k in g_kinds or []), f"{label}: 議案の結果（印の無い行）がありません")
            for x, kd in zip(sres, g_kinds or []):
                word = CR_RESULT_KIND_WORD.get(kd) if kd else None
                check(kd is None or word is not None, f"{label}: 議案の結果でない採決の kind「{kd}」が想定外")
                if kd:
                    check(bool(word) and word in x["text"], f"{label}: 議案の結果でない採決の印の行（{x['line']} 行）に「{word}」がありません")
                else:
                    check(not any(wd in x["text"] for wd in CR_RESULT_KIND_WORD.values()), f"{label}: {x['line']} 行は議案の結果でない採決の言葉を含むのに、印がありません")
            if srg:
                # 連合審査会：名前と日がまとめたファイルと同じ。説明を省いた言葉・質疑が無かった言葉は、委員会の審査の日の記録のその行の本文と一字も同じ
                grg = rv.get("rengou") or {}
                check(set(grg) == CR_RENGOU_KEYS, f"{label}: 連合審査会の項目が違います {sorted(set(grg) ^ CR_RENGOU_KEYS)}")
                check(grg.get("name") == srg["name"] and grg.get("date") == srg["date"], f"{label}: 連合審査会の名前か日がまとめたファイルと違います")
                check(srg["file"].startswith(srg["date"] + "_") and srg["date"] in r["shinsa"]["dates" if "dates" in r["shinsa"] else "date"], f"{label}: 連合審査会の記録の日が、連合審査会の日・審査の日と合いません")
                srec = (IINKAI_DIR / r["shinsa"]["file"]).read_text(encoding="utf-8").split("\n")
                for key in ("skipped_explanation", "no_question_words"):
                    sx = r["shinsa"].get(key) or {}
                    body = re.sub(r"^[○◆◎][^　]+　", "", srec[sx.get("line", 1) - 1].rstrip("\r")).strip("　")
                    check(grg.get(key) == sx.get("text") == body, f"{label}: 連合審査会の {key} が、委員会の審査の日の記録の {sx.get('line')} 行と一字も同じではありません")
            else:
                check("rengou" not in rv, f"{label}: 連合審査会でないのに rengou があります")
            sdis = r["shinsa"]["discussion"]
            gdis = rv.get("discussion") or {}
            want_dkeys = CR_DISCUSSION_KEYS | ({"proposal"} if sdis.get("proposal") else set())
            check(isinstance(gdis, dict) and set(gdis) == want_dkeys, f"{label}: 委員間討議の項目が違います {sorted(set(gdis or {}) ^ want_dkeys)}")
            check(gdis.get("held") is bool(sdis["held"]), f"{label}: 委員間討議の held が違います")
            check(gdis.get("quotes") == [x["text"] for x in sdis["quotes"]], f"{label}: 委員間討議の始めの文が違います")
            check(gdis.get("closing") == (sdis["closing"]["text"] if sdis.get("closing") else None), f"{label}: 委員間討議の終わりの文が違います")
            sst = sdis.get("statements") or []
            gst = gdis.get("statements") or []
            check(len(gst) == len(sst), f"{label}: 委員間討議の発言の数が違います")
            all_lines = json.loads((SPLIT_IINKAI_DIR / r["shinsa"]["file"].replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))
            all_segs = [x for x in all_lines["segments"] if x["kind"] == "speech"]
            for ss, gs in zip(sst, gst):
                if ss.get("chair") is True:
                    # 委員長の言葉：生成物は {chair: true, text} だけ。文はまとめたファイルと一字も同じで、
                    # 記録のその行（委員長の ○ の発言の中の行）にそのままある（まとめたファイルを信じずに記録から確かめる）
                    w = f"{label} 討議の委員長の言葉 {ss.get('line')}行"
                    check(set(gs) == CR_CHAIR_STATEMENT_KEYS and gs.get("chair") is True, f"{w}: 項目が違います {sorted(set(gs))}")
                    check(gs.get("text") == ss.get("text"), f"{w}: 文がまとめたファイルと違います")
                    seg = next((x for x in all_segs if x["start_line"] <= ss["line"] <= x["end_line"]), None)
                    check(bool(seg) and seg["marker"] == "○" and seg["role"] == "委員長", f"{w}: 委員長の発言の中の行ではありません")
                    if seg:
                        row = seg["text"].splitlines()[ss["line"] - seg["start_line"]]
                        body = re.sub(r"^[○◆◎][^　]+　", "", row).strip("　")
                        check(bool(gs.get("text")) and gs.get("text") in body, f"{w}: 文が記録のその行にありません")
                    continue
                # 話し手の肩書（副委員長の ○ の発言だけ speaker_title。2026-12-18）。前からの会期は持たない
                want_title = None
                if slug not in CR_DISCUSSION_TITLE_LEGACY_SESSIONS:
                    heads = [is_member_head(next((x for x in all_segs if x["start_line"] == ln), None), ss["speaker"]) for ln in ss.get("lines") or []]
                    check(bool(heads) and all(h[0] for h in heads) and len({h[1] for h in heads}) == 1, f"{label} 討議{ss['no']}: 行が委員（◆ か副委員長の ○）の発言の始めではありません")
                    want_title = heads[0][1] if heads else None
                check(set(gs) == CR_STATEMENT_KEYS | ({CR_SPEAKER_TITLE_KEY} if want_title else set()) and gs.get(CR_SPEAKER_TITLE_KEY) == want_title,
                      f"{label} 討議{ss['no']}: 項目か話し手の肩書が違います")
                check(gs.get("no") == ss["no"] and gs.get("speaker") == ss["speaker"] and gs.get("summary") == ss["summary"],
                      f"{label} 討議{ss['no']}: 発言の要約か発言した委員がまとめたファイルと違います")
                check(gs.get("speaker") in members, f"{label} 討議{ss['no']}: 発言した委員が出席者の一覧にいません")
            if sdis.get("proposal"):
                count_lines.append(verify_proposal(label, bill_number, sdis, gdis, r["shinsa"]["file"], members))
            # 尋ねた人の肩書（記録の見出し）。区切りを持つ議案は、やり取りの区切りの日の記録で確かめる
            def speech_segs(f: str) -> dict:
                return {x["start_line"]: x for x in json.loads((SPLIT_IINKAI_DIR / f.replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["segments"] if x["kind"] == "speech"}

            segs_of = {f: speech_segs(f) for f in {r["shinsa"]["file"]} | {x["file"] for x in sparts} | ({srg["file"]} if srg else set())}
            part_file = {x["no"]: x["file"] for x in sparts}
            # 連合審査会の議案は、やり取りの行は連合審査会の記録（委員間討議・結果は委員会の審査の日の記録）
            segs = segs_of[srg["file"] if srg else r["shinsa"]["file"]]
            # 問いをした委員の委員会（連合審査会の議案だけ）：その委員会の論点整理の回の記録の出席者の一覧で決める
            # （まとめたファイルの questioner_committee を信じずに、委員会ごとの記録から確かめる）
            committee_roster: dict[str, set[str]] = {}
            if srg and srt:
                for rf, cname in [(srt["file"], r["committee"])] + [(m["file"], m.get("committee")) for m in smore]:
                    if not cname:
                        continue
                    rr = json.loads((SPLIT_IINKAI_DIR / rf.replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["roster"]
                    committee_roster.setdefault(cname, set()).update(x["name"].replace("　", "") for x in rr if x["group"] == "出席議員")

            def seg_body(seg: dict) -> str:
                return "".join(re.sub(r"^[○◆◎][^　]+　", "", ln).strip("　") for ln in seg["text"].split("\r\n"))

            def seg_row(f: str, line: int) -> tuple[dict | None, str | None]:
                seg = next((x for x in segs_of[f].values() if x["start_line"] <= line <= x["end_line"]), None)
                if not seg:
                    return None, None
                row = seg["text"].split("\r\n")[line - seg["start_line"]]
                return seg, re.sub(r"^[○◆◎][^　]+　", "", row).strip("　")

            src_ex = r["shinsa"]["exchanges"]
            if sparts:
                # 審査の方法（委員長の言葉）：まとめたファイルと一字も同じで、記録のその行（委員長の発言の中）にそのままある
                sm = r["overall"]["method"]
                check(rv.get("method") == sm["text"], f"{label}: 審査の方法の文がまとめたファイルと違います")
                if sm["file"] not in segs_of:
                    segs_of[sm["file"]] = speech_segs(sm["file"])
                mseg, mrow = seg_row(sm["file"], sm["line"])
                check(bool(mseg) and mseg["marker"] == "○" and mseg["role"] == "委員長" and mrow == rv.get("method"),
                      f"{label}: 審査の方法の文が記録の {sm['line']} 行（委員長の発言）と一字も同じではありません")
                # 区切り：記録の順、名前は区切りの始めの委員長の言葉（記録の行）にそのままある、
                # 説明した人は記録の ◎ の見出しの役職、やり取りの数と尋ねた委員は数え直す
                gparts = rv.get("parts") or []
                check(len(gparts) == len(sparts), f"{label}: 区切りの数が違います")
                check([x["no"] for x in sparts] == list(range(1, len(sparts) + 1)), f"{label}: 区切りの no が1から順ではありません")
                seq = 0
                for sp_, gp_ in zip(sparts, gparts):
                    w = f"{label} 区切り{sp_['no']}"
                    # 質疑が無い区切り（令和7年3月の議第40号の区切り7）だけ、委員長の言葉 no_question を持つ
                    snq_p = sp_.get("no_question")
                    want_pk = CR_PART_KEYS | ({"no_question"} if snq_p else set())
                    check(set(gp_) == want_pk, f"{w}: 項目が違います {sorted(set(gp_) ^ want_pk)}")
                    if snq_p:
                        check(gp_.get("no_question") == snq_p["text"], f"{w}: 質疑が無い区切りの委員長の言葉がまとめたファイルと違います")
                        qseg, qrow = seg_row(sp_["file"], snq_p["line"])
                        check(bool(qseg) and qseg["marker"] == "○" and qseg["role"] == "委員長" and qrow == snq_p["text"],
                              f"{w}: 質疑が無い区切りの委員長の言葉が、記録の {snq_p['line']} 行（委員長の発言）と一字も同じではありません")
                        check(snq_p["line"] == sp_["close"]["line"], f"{w}: 質疑が無い区切りの委員長の言葉の行が、区切りの close と違います")
                        check(not [e for e in src_ex if e["part"] == sp_["no"]], f"{w}: 質疑が無い区切りなのに、やり取りがあります")
                    check(gp_.get("no") == sp_["no"] and gp_.get("label") == sp_["label"] and gp_.get("date") == sp_["date"],
                          f"{w}: no・名前・日がまとめたファイルと違います")
                    oseg, orow = seg_row(sp_["file"], sp_["open"]["line"])
                    check(bool(oseg) and oseg["marker"] == "○" and oseg["role"] == "委員長" and bool(orow) and sp_["label"] in orow,
                          f"{w}: 区切りの名前が、記録の {sp_['open']['line']} 行（区切りの始めの委員長の言葉）にありません")
                    want_ex = []
                    for x in sp_["explanation"]:
                        for ln in x["lines"]:
                            sg = segs_of[sp_["file"]].get(ln)
                            check(bool(sg) and sg["marker"] == "◎" and sg["role"] == x["role"], f"{w}: 説明した人の役職が記録の {ln} 行の見出しと違います")
                        want_ex.append(x["role"])
                    check(gp_.get("explainers") == want_ex, f"{w}: 説明した人が違います")
                    es = [e for e in src_ex if e["part"] == sp_["no"]]
                    check([e["seq"] for e in es] == list(range(seq + 1, seq + len(es) + 1)) and [e["no"] for e in es] == list(range(1, len(es) + 1)),
                          f"{w}: やり取りの番号（議案を通した番号・区切りの中の番号）が順ではありません")
                    seq += len(es)
                    check(gp_.get("exchange_count") == len(es), f"{w}: やり取りの数が違います")
                    who_p = []
                    for e in es:
                        if e["questioner"] not in who_p:
                            who_p.append(e["questioner"])
                    check(gp_.get("questioners") == who_p, f"{w}: 尋ねた委員が違います")
                check(seq == len(src_ex), f"{label}: 区切りのやり取りの合計がやり取りの数と違います")
            gex = rv.get("exchanges") or []
            check(len(gex) == len(src_ex), f"{label}: やり取りの数が違います（生成 {len(gex)} / まとめ {len(src_ex)}）")
            n_src_ans = sum(len(e["answers"]) for e in src_ex)
            check(sum(len(e.get("answers") or []) for e in gex) == n_src_ans, f"{label}: 答弁の数が違います")
            n_ex += len(src_ex)
            n_ans += n_src_ans
            for i_ex, (se, ge) in enumerate(zip(src_ex, gex)):
                w = f"{label} {'区切り' + str(se['part']) + ' ' if sparts else ''}やり取り{se['no']}"
                if sparts:
                    segs = segs_of[part_file[se["part"]]]
                # 質疑の途中の委員長の言葉（9月から）：まとめたファイルに chair があるやり取りだけ、chair を持つ
                sch = se.get("chair") or []
                want_keys = CR_EXCHANGE_KEYS | ({"chair"} if sch else set()) | (CR_PART_EXCHANGE_KEYS if sparts else set()) | ({"questioner_committee"} if srg else set())
                if s_about[i_ex]:
                    want_keys = want_keys | {"about_bills"}
                check(set(ge) == want_keys, f"{w}: 項目が違います {sorted(set(ge) ^ want_keys)}")
                ab_file = part_file[se["part"]] if sparts else r["shinsa"]["file"]
                verify_about_bills_exchange(w, se, ge, nums, segs, lambda f=ab_file: record_lines_of(f))
                if srg:
                    in_roster = [c for c, names in committee_roster.items() if se["questioner"] in names]
                    check(ge.get("questioner_committee") == se.get("questioner_committee"), f"{w}: questioner_committee がまとめたファイルと違います")
                    check(in_roster == [ge.get("questioner_committee")], f"{w}: 問いをした委員の委員会「{ge.get('questioner_committee')}」が、論点整理の回の記録の出席者の一覧 {in_roster} と合いません")
                if sparts:
                    # review の no は議案を通した番号、part_no は区切りの中の番号
                    check(ge.get("part") == se["part"] and ge.get("part_no") == se["no"], f"{w}: part・part_no が違います")
                if sch:
                    qmin, qmax = min(se["question_lines"]), max(se["question_lines"])
                    want_ch = []
                    for c in sch:
                        seg = segs.get(c["line"])
                        # 記録の発言（委員長の ○）の本文と一字も違わないこと（まとめたファイルの文を信じずに、記録から組み立てる）
                        check(bool(seg) and seg["marker"] == "○" and seg["role"] == "委員長", f"{w}: 委員長の言葉の行 {c['line']} が委員長の発言ではありません")
                        body = "".join(re.sub(r"^[○◆◎][^　]+　", "", ln).strip("　") for ln in seg["text"].split("\r\n")) if seg else None
                        check(c["text"] == body, f"{w}: 委員長の言葉が記録の発言と違います")
                        pos = "before" if c["line"] < qmin else "during" if qmin < c["line"] < qmax else None
                        if c.get("position") == "after":
                            # 答弁のあとの委員長の言葉（3月の議第28号から）：最後の答弁より後で、次のやり取りの問いより前（同じ記録の中）
                            alast = max([ln for a in se["answers"] for ln in a["lines"]] + [qmax])
                            nxt = src_ex[i_ex + 1] if i_ex + 1 < len(src_ex) else None
                            same_file = nxt is not None and (not sparts or part_file[nxt["part"]] == part_file[se["part"]])
                            if c["line"] < alast:
                                # late でない答弁のあとで、そのあとに late の答弁があるもの（令和6年3月の議第40号 やり取り10 の234・238行。
                                # 2026-12-17 追加）：生成物は between で、after_answer は言葉より後に始まる最初の late の答弁より前の答弁の数
                                k = next((j for j, a in enumerate(se["answers"]) if a.get("late") and min(a["lines"]) > c["line"]), None)
                                on_time = max([ln for a in se["answers"] if not a.get("late") for ln in a["lines"]] + [qmax])
                                check(k is not None and k >= 1 and c["line"] > on_time
                                      and all(max(a["lines"]) < c["line"] for a in se["answers"][:k])
                                      and (not same_file or c["line"] < min(nxt["question_lines"])),
                                      f"{w}: 答弁のあとの委員長の言葉（{c['line']} 行）が、late でない答弁のあと・late の答弁の前にありません")
                                want_ch.append({"position": "between", "after_answer": k, "text": body})
                                continue
                            ok = c["line"] > alast and (not same_file or c["line"] < min(nxt["question_lines"]))
                            check(ok, f"{w}: 答弁のあとの委員長の言葉（{c['line']} 行）が、答弁のあと・次の問いの前にありません")
                            pos = "after"
                        elif c.get("position") == "before_answer":
                            # 問いのあと・答弁の前の委員長の言葉（令和7年9月の認第1号から）：最後の問いより後で、最初の答弁（late でない）より前
                            afirst = min(ln for a in se["answers"] if not a.get("late") for ln in a["lines"])
                            check(qmax < c["line"] < afirst, f"{w}: 答弁の前の委員長の言葉（{c['line']} 行）が、問いのあと・答弁の前にありません")
                            want_ch.append({"position": "before_answer", "text": body})
                            continue
                        elif c.get("position") == "between":
                            # 2つの答弁のあいだの委員長の言葉（令和7年9月の認第1号から）：行番号の代わりに、
                            # その言葉より前に終わっている答弁の数（after_answer）。その次の答弁は、言葉より後に始まる
                            ans_src = [a for a in se["answers"] if not a.get("late")]
                            before = [a for a in ans_src if max(a["lines"]) < c["line"]]
                            after_ = [a for a in ans_src if min(a["lines"]) > c["line"]]
                            check(len(before) >= 1 and len(after_) >= 1 and len(before) + len(after_) == len(ans_src)
                                  and ans_src[: len(before)] == before,
                                  f"{w}: 答弁の途中の委員長の言葉（{c['line']} 行）が、2つの答弁のあいだにありません")
                            want_ch.append({"position": "between", "after_answer": len(before), "text": body})
                            continue
                        elif c.get("position") == "before_late":
                            # late の答弁のすぐ前の委員長の言葉（令和6年9月の議第81号の121〜122行）：記録で、言葉の次の発言が
                            # その late の答弁の最初の行。生成物は between で、after_answer はその答弁より前の答弁の数
                            k = next((j for j, a in enumerate(se["answers"]) if a.get("late") and min(a["lines"]) > c["line"]), None)
                            nseg = min((x for x in segs if x > c["line"]), default=None)
                            check(k is not None and k >= 1 and nseg == min(se["answers"][k]["lines"]),
                                  f"{w}: late の答弁の前の委員長の言葉（{c['line']} 行）の次の発言が、その late の答弁ではありません")
                            want_ch.append({"position": "between", "after_answer": k, "text": body})
                            continue
                        else:
                            check("position" not in c, f"{w}: 委員長の言葉の position が after・before_answer・between・before_late ではありません")
                        check(pos is not None, f"{w}: 委員長の言葉（{c['line']} 行）の位置が、問いの前でも途中でもありません")
                        want_ch.append({"position": pos, "text": body})
                    check(ge.get("chair") == want_ch, f"{w}: chair（委員長の言葉と問いとの前後）が違います")
                check(ge.get("no") == (se["seq"] if sparts else se["no"]) and ge.get("questioner") == se["questioner"], f"{w}: 番号か尋ねた委員が違います")
                check(ge.get("questioner") in members, f"{w}: 尋ねた委員が出席者の一覧にいません")
                titles = {segs[ln]["role"] for ln in se["question_lines"] if ln in segs}
                # 委員長の問い（令和5年6月の議第55号の262行。2026-12-18）：まとめたファイルの chair_question の印があり、問いの行が
                # 表（committee_tool.py）の chair_question_lines にあるやり取りだけ、肩書「委員長」を通す
                cq_lines = set((table_bill(slug, r["committee"], nums) or {}).get("chair_question_lines") or [])
                is_cq = se.get("chair_question") is True
                check(not is_cq or (bool(cq_lines) and set(se["question_lines"]) <= cq_lines),
                      f"{w}: chair_question の印があるのに、問いの行が表の chair_question_lines にありません")
                check(is_cq or not (set(se["question_lines"]) & cq_lines), f"{w}: 表の chair_question_lines の行の問いに、chair_question の印がありません")
                cq_totals["n"] += is_cq
                ok_titles = ("委員", "副委員長", CR_CHAIR_TITLE) if is_cq else ("委員", "副委員長")
                check(len(titles) == 1 and ge.get("questioner_title") in ok_titles and {ge.get("questioner_title")} == titles
                      and (ge.get("questioner_title") == CR_CHAIR_TITLE) is is_cq,
                      f"{w}: questioner_title「{ge.get('questioner_title')}」が記録の見出し {sorted(titles)} と違うか、委員長の問いの印と合いません")
                check(ge.get("points") == (se.get("points") or []), f"{w}: 論点の札が違います")
                want_q = se["question_quote"] or se["question_summary"]
                check(ge.get("question") == want_q, f"{w}: 問いの文がまとめたファイルと違います")
                check(ge.get("question_is_quote") is bool(se["question_quote"]), f"{w}: question_is_quote が違います")
                ans = ge.get("answers") or []
                check(len(ans) == len(se["answers"]), f"{w}: 答弁の数が違います")
                ex_file = srg["file"] if srg else (part_file[se["part"]] if sparts else r["shinsa"]["file"])
                for sa, ga in zip(se["answers"], ans):
                    if spt:
                        # 請願の審査の答え（紹介議員）：種類と氏名を分けたもの
                        check(ga == expected_petition_answer(sa, ex_file, spt["introducers"], w), f"{w}: 答えた人の種類・氏名か要約が、まとめたファイルと記録から組み立てたものと違います")
                        check(ga.get("role") in CR_PETITION_ANSWER_KINDS, f"{w}: 答えた人の種類が、請願者（参考人）・紹介議員のどちらでもありません")
                        continue
                    check(ga.get("role") not in CR_PETITION_ANSWER_KINDS, f"{w}: 請願の審査でない議案の答弁の役職が「{ga.get('role')}」です")
                    # 審査の日と別の日の委員会での答弁（source_date・source_file。令和7年12月の議第111号の12月17日の訂正）だけ date を持つ
                    sdate = sa.get("source_date")
                    if sdate and sa.get("source_file") == ex_file:
                        # 同じ日の記録の、議案の範囲の外の答弁（令和6年3月の産業建設 議第6号の421行。2026-12-17 追加）：date を持たない。
                        # late で、ファイルの日が source_date で、行はその記録の ◎ の発言の始めで役職が同じ
                        check(set(ga) == CR_ANSWER_KEYS, f"{w}: 同じ日の記録の答弁が date を持っています")
                        check(ga.get("role") == sa["role"] and ga.get("summary") == sa["summary"], f"{w}: 答弁の役職か要約がまとめたファイルと違います")
                        check(sa.get("late") is True and ex_file.startswith(sdate + "_"), f"{w}: 同じ日の記録の答弁が late でないか、source_date が記録の日と違います")
                        for ln in sa["lines"]:
                            sg = segs.get(ln)
                            check(bool(sg) and sg["marker"] == "◎" and sg["role"] == sa["role"], f"{w}: 同じ日の記録の {ln} 行が {sa['role']} の発言の始めではありません")
                        continue
                    check(set(ga) == CR_ANSWER_KEYS | ({"date"} if sdate else set()), f"{w}: 答弁の項目が違います")
                    check(ga.get("role") == sa["role"] and ga.get("summary") == sa["summary"], f"{w}: 答弁の役職か要約がまとめたファイルと違います")
                    if sdate:
                        sfile = sa.get("source_file") or ""
                        check(ga.get("date") == sdate and sa.get("late") is True and sfile.startswith(sdate + "_"),
                              f"{w}: 別の日の答弁の日（{ga.get('date')}）が、まとめたファイルの source_date・source_file と合わないか、late ではありません")
                        check(sfile != r["shinsa"]["file"], f"{w}: 別の日の答弁の source_file が、審査の日の記録と同じです")
                        osegs = {x["start_line"]: x for x in json.loads((SPLIT_IINKAI_DIR / sfile.replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))["segments"] if x["kind"] == "speech"}
                        for ln in sa["lines"]:
                            sg = osegs.get(ln)
                            check(bool(sg) and sg["marker"] == "◎" and sg["role"] == sa["role"], f"{w}: 別の日の記録の {ln} 行が {sa['role']} の発言の始めではありません")
                su = se.get("untouched")
                if isinstance(su, list):
                    check(len(su) <= 1, f"{w}: untouched が2つ以上あります")
                    su = su[0] if su else None
                gu = ge.get("untouched")
                if su:
                    check(isinstance(gu, dict) and set(gu) == CR_UNTOUCHED_KEYS, f"{w}: untouched の項目が違います")
                    if isinstance(gu, dict):
                        check(gu.get("asked") == re.findall(r"「([^「」]+)」", su["asked"]), f"{w}: untouched の問いの言葉が違います")
                        check(gu.get("answered") == re.findall(r"「([^「」]+)」", su["answered"]), f"{w}: untouched の答弁の言葉が違います")
                else:
                    check(gu is None, f"{w}: まとめたファイルに無い untouched があります")

            ab_line = verify_about_bills_review(label, slug, r, rv, bill_number, bill_name_of)
            if ab_line:
                count_lines.append(ab_line)
            gpts = rv.get("points") or []
            spts = srt["points"] if srt else []
            check(len(gpts) == len(spts), f"{label}: 論点の数が違います")
            for sp, gp in zip(spts, gpts):
                w = f"{label} 論点{sp['no']}"
                p_committee = smore and any("committee" in m for m in smore)
                want_pkeys = CR_POINT_KEYS | ({"round"} if smore else set()) | ({"committee"} if p_committee else set())
                check(set(gp) == want_pkeys, f"{w}: 項目が違います {sorted(set(gp) ^ want_pkeys)}")
                if p_committee:
                    # 論点の委員会：その論点の回の委員会で、まとめたファイルの論点の committee と同じ。論点の文はその回のまとめの中にある
                    rno = want_round.get(sp["no"], 1)
                    rsrc_p = srt if rno == 1 else smore[rno - 2]
                    want_c = r["committee"] if rno == 1 else rsrc_p.get("committee")
                    check(gp.get("committee") == want_c == sp.get("committee"), f"{w}: 論点の委員会が違います（生成 {gp.get('committee')} / 回 {want_c} / まとめ {sp.get('committee')}）")
                    check(sp["text"] in "".join(x["text"] for x in rsrc_p["sources"]), f"{w}: 論点の文が、その回（{want_c}）の委員長のまとめにありません")
                if smore:
                    check(gp.get("round") == want_round.get(sp["no"], 1), f"{w}: 論点の回が違います（生成 {gp.get('round')} / まとめ {want_round.get(sp['no'], 1)}）")
                check(gp.get("no") == sp["no"] and gp.get("text") == sp["text"], f"{w}: 論点の文がまとめたファイルと違います")
                check(gp.get("missing") == sp.get("missing"), f"{w}: missing がまとめたファイルと違います")
                es = [e for e in src_ex if sp["no"] in (e.get("points") or [])]
                check(gp.get("count") == len(es), f"{w}: 質疑の数が違います（生成 {gp.get('count')} / 数えた {len(es)}）")
                who = []
                for e in es:
                    if e["questioner"] not in who:
                        who.append(e["questioner"])
                check(gp.get("questioners") == who, f"{w}: 尋ねた委員が違います")
                srel = sp.get("related") or []
                grel = gp.get("related") or []
                check(len(grel) == len(srel), f"{w}: 関わる発言の数が違います")
                for sx, gx in zip(srel, grel):
                    check(set(gx) == CR_RELATED_KEYS, f"{w}: 関わる発言の項目が違います")
                    check(gx.get("speaker") == sx["speaker"] and gx.get("quote") == sx["quote"], f"{w}: 関わる発言がまとめたファイルと違います")
                    check(gx.get("speaker_is_member") is (sx["speaker"] in members), f"{w}: speaker_is_member が違います")
            if spts:
                others = [e for e in src_ex if not e.get("points")]
                who = []
                for e in others:
                    if e["questioner"] not in who:
                        who.append(e["questioner"])
                check(rv.get("other") == {"count": len(others), "questioners": who}, f"{label}: 論点のほかの質疑の数か尋ねた委員が違います")

            # 一覧と札に使う数（まとめたファイルから数え直す）と、委員会の順
            # 請願の審査は、review.petition を組み立てて比べる（数の前に）
            want_pt, pt_line = verify_petition(label, r, rv, members) if spt else (None, "")
            if pt_line:
                count_lines.append(pt_line)
            want_counts = {
                # 請願の審査は、審査の日の答えの無い問いも質疑の数に入れる（参考人招致のやり取りは入れない）
                "exchange_count": len(src_ex) + len((want_pt or {}).get("unanswered") or []),
                "point_count": len(spts),
                "no_question_point_count": sum(1 for sp in spts if not any(sp["no"] in (e.get("points") or []) for e in src_ex)),
                "untouched_count": sum(1 for e in src_ex if e.get("untouched")),
                # 委員の発言だけ（委員長の言葉は数えない）
                "discussion_statement_count": sum(1 for ss in sst if not ss.get("chair")),
                # 審査の区切りの数（区切りを持たない議案は 0）
                "part_count": len(sparts),
            }
            for ck, cv in want_counts.items():
                check(g.get(ck) == cv, f"{label}: {ck} が違います（生成 {g.get(ck)} / 数えた {cv}）")
            check(g.get("committee_order") == CR_COMMITTEE_ORDER.get(r["committee"], 9), f"{label}: committee_order が違います")
            count_lines.append(
                f"    {bill_number}: やり取り {want_counts['exchange_count']} / 論点 {want_counts['point_count']}"
                f" / 質疑0の論点 {want_counts['no_question_point_count']} / はい・いいえ {want_counts['untouched_count']}"
                f" / 討議の発言 {want_counts['discussion_statement_count']}"
                + (f" / 区切り {want_counts['part_count']}" if sparts else "")
                + f" / 委員会の順 {g.get('committee_order')}"
            )

            # 閉会中の継続審査（令和6年9月の議第97・98号。まとめたファイルの shinsa.keizoku）：決した言葉・採決の言葉は本会議の会議録、
            # 委員長の言葉は委員会の記録の、その行の本文と一字も同じ。日はファイルの日と同じ。決した日 ＜ 委員長の言葉の日 ＜ 採決の日。
            # 採決の会期の名前は、生成した会期の一覧にあり、その会期の日の中に採決の日があること
            if skz:
                gkz = rv.get("keizoku") or {}

                def kz_body(dirp: Path, x: dict) -> str:
                    rec = (dirp / x["file"]).read_text(encoding="utf-8").split("\n")
                    return re.sub(r"^[○◆◎][^　]+　", "", rec[x["line"] - 1].rstrip("\r")).strip("　")

                want_kz = {
                    "decision": {"date": skz["decision"]["date"], "text": kz_body(KAIGIROKU_DIR, skz["decision"])},
                    "chair_words": [{"date": x["date"], "text": kz_body(IINKAI_DIR, x)} for x in skz["chair_words"]],
                    "vote": {"date": skz["vote"]["date"], "session": skz["vote"]["session"], "text": kz_body(KAIGIROKU_DIR, skz["vote"])},
                }
                check(gkz == want_kz, f"{label}: 継続審査の言葉が、記録の行と一字も同じではないか、日・会期が違います")
                for x in [skz["decision"], *skz["chair_words"], skz["vote"]]:
                    check(x["file"].startswith(x["date"] + "_"), f"{label}: 継続審査の {x['file']} の日が {x['date']} ではありません")
                    check(x["text"] == kz_body(KAIGIROKU_DIR if x in (skz["decision"], skz["vote"]) else IINKAI_DIR, x), f"{label}: まとめたファイルの継続審査の {x['file']} {x['line']} 行の言葉が記録と違います")
                cw_dates = [x["date"] for x in skz["chair_words"]]
                check(skz["decision"]["date"] < min(cw_dates) and max(cw_dates) < skz["vote"]["date"], f"{label}: 継続審査の日の並びが違います")
                # 会期の一覧の名前は「令和6年第5回定例会（12月定例会）」の形。括弧の前が採決の会期の名前と同じもの
                vs = next((x for x in gen["sessions"] if re.sub(r"（[^）]*）$", "", x["name"]) == skz["vote"]["session"]), None)
                check(vs is not None and vs["start_date"] <= skz["vote"]["date"] <= vs["end_date"], f"{label}: 採決の会期「{skz['vote']['session']}」が会期の一覧に無いか、採決の日がその会期の外です")
                check(vs is None or vs["slug"] != slug, f"{label}: 継続審査の採決の会期が、議案の会期と同じです")
            else:
                check("keizoku" not in rv, f"{label}: 継続審査でないのに keizoku があります")
            # 採決のあとの委員長の言葉（まとめたファイルの shinsa.chair_after）：委員会の審査の日の記録の、その行の本文と一字も同じで、
            # 結果の行より後
            if sca:
                crec = (IINKAI_DIR / r["shinsa"]["file"]).read_text(encoding="utf-8").split("\n")
                check(rv.get("chair_after") == [re.sub(r"^[○◆◎][^　]+　", "", crec[x["line"] - 1].rstrip("\r")).strip("　") for x in sca] == [x["text"] for x in sca],
                      f"{label}: 採決のあとの委員長の言葉が、記録の行と一字も同じではありません")
                check(min(x["line"] for x in sca) > max(x["line"] for x in sres), f"{label}: 採決のあとの委員長の言葉が、結果の行より後ではありません")
            else:
                check("chair_after" not in rv, f"{label}: 採決のあとの委員長の言葉が無いのに chair_after があります")
            if sav:
                count_lines.append(verify_after_vote(label, bill_number, sav, rv.get("after_vote"), r["shinsa"], members))
            else:
                check("after_vote" not in rv, f"{label}: 採決のあとの協議が無いのに after_vote があります")

            # search_text：論点の文・missing・関わる発言の言葉、やり取りごとに委員の氏名・問い・役職・要約を改行でつなぐ
            # 区切りを持つ議案は、頭に審査の方法の文、区切りの名前をその区切りの最初のやり取りの前に
            parts: list[str] = [r["overall"]["method"]["text"]] if sparts else []
            parts += all_src
            # 請願の審査（ある議案だけ）：参考人招致の始めの言葉・請願者の説明・やり取り・終わりの言葉、2回目の論点整理の発言、審査の日の始めの言葉
            if want_pt:
                wh = want_pt["hearing"]
                parts += wh["opening"] + [wh["explanation"]["role"], wh["explanation"]["summary"]]
                for e in wh["exchanges"]:
                    parts += [e["questioner"], e["question"]]
                    for a in e["answers"]:
                        parts += [a["role"]] + ([a["speaker"]] if "speaker" in a else []) + [a["summary"]]
                parts += wh["closing"]
                for x in want_pt["ronten_more_statements"]:
                    parts += [x["speaker"], x["summary"]]
                parts += want_pt["opening"]
            plabel = {x["no"]: x["label"] for x in sparts}
            # 討議をするかを決めた所（ある議案だけ）：委員の氏名と要約・委員長の言葉を記録の順に、そのあとに起立の行。委員間討議の発言より前
            spr_ = sdis.get("proposal") or {}
            for ss in spr_.get("statements") or []:
                parts.extend([ss["text"]] if ss.get("chair") else [ss["speaker"], ss["summary"]])
            parts.extend(x["text"] for x in spr_.get("standing") or [])
            for ss in sst:
                if ss.get("chair"):
                    parts.append(ss["text"])
                    continue
                parts.extend([ss["speaker"], ss["summary"]])
            for sp in spts:
                parts.append(sp["text"])
                if sp.get("missing"):
                    parts.append(sp["missing"])
                parts.extend(x["quote"] for x in sp.get("related") or [])
            parts.extend(x["text"] for x in sca or [])
            # 採決のあとの協議（ある議案だけ）：発言の話し手と要約・委員長の言葉を記録の順に、そのあとに決まったことの字
            for ss in (sav or {}).get("statements") or []:
                parts.extend([ss["text"]] if ss.get("chair") else [ss["speaker"], ss["summary"]])
            parts.extend(x["text"] for x in (sav or {}).get("decided") or [])
            parts.extend(x["text"] for x in ((sav or {}).get("conveyed") or {}).get("words") or [])
            for se in src_ex:
                if sparts and se["no"] == 1:
                    parts.append(plabel[se["part"]])
                parts.append(se["questioner"])
                parts.extend(c["text"] for c in se.get("chair") or [])
                parts.append(se["question_quote"] or se["question_summary"])
                for sa in se["answers"]:
                    if spt:
                        ea = expected_petition_answer(sa, r["shinsa"]["file"], spt["introducers"], label) or {}
                        parts.extend([ea.get("role"), *([ea["speaker"]] if "speaker" in ea else []), ea.get("summary")])
                        continue
                    parts.extend([sa["role"], sa["summary"]])
            if want_pt:
                parts.append(want_pt["close"])
            check(g.get("search_text") == "\n".join(str(x) for x in parts), f"{label}: search_text が決まりどおりではありません")

            # 行番号や、画面に出さない項目の名残が無い
            texts = all_strings(g)
            for t in texts:
                check(not re.search(r"（\d+(?:[・、]\d+)*行）", t), f"{label}: 行番号の書き方「（…行）」が入っています: {t[:30]}")
            # 理事者・事務局の氏名（氏名そのもの、空白なし、「氏＋役職」）。記録の字のままの欄は after_vote_verbatim
            for role in staff_name_hits(texts, staff, after_vote_verbatim(rv.get("after_vote"))):
                check(False, f"{label}: 理事者・事務局の氏名が入っています（{role}）")
          # 一括審査：まとまりの行は、議案番号のほかは全部同じ（review・数・日付・委員会の順）
          if len(group_rows) > 1:
              def same_part(x: dict) -> dict:
                  return {kk: vv for kk, vv in x.items() if kk != "bill_number"}
              for gx in group_rows[1:]:
                  check(same_part(gx) == same_part(group_rows[0]),
                        f"委員会の審査 {slug} {want_joint}: 一括審査の行のあいだで中身が違います（{gx.get('bill_number')}）")
    for k in by_key:
        check(k in matched, f"委員会の審査 {k}: まとめたファイルにありません")
    return (
        f"  委員会の審査 {n_reviews} 件 / やり取り {n_ex} / 答弁の要約 {n_ans}。"
        f"文はまとめたファイルと一字も違わず、数と尋ねた委員は数えたものと同じ。理事者・事務局の氏名 0（一覧 {n_staff} 人で確かめた）\n"
        f"  どの議案についての問いかの札：札を持つ審査 {about_bills_totals['reviews']}（一括審査 {about_bills_totals['groups']} まとまり・{about_bills_totals['bills']} 件）"
        f" / 札のあるやり取り {about_bills_totals['tagged']} / 名指しの問いが無い議案 {about_bills_totals['unnamed']}。札の番号はまとまりの議案の中、数は下書きから数えた数と同じ\n"
        f"  討議をするかを決めた所を持つ審査 {proposal_totals['reviews']}（討議をした {proposal_totals['held']}・しなかった {proposal_totals['not_held']}）。"
        "委員長の言葉と起立の行は記録の行と一字も同じ、範囲の ◆・副委員長の ○ はちょうど1回ずつ、result と held は食い違わない\n"
        f"  採決のあとの協議を持つ審査 {after_vote_totals['reviews']}（同じ日の理事者への言葉を持つもの {after_vote_totals['conveyed']}・翌日の言葉を持つもの {after_vote_totals['next_day']}）\n"
        f"  請願の審査 {petition_totals['reviews']}（参考人招致のやり取り {petition_totals['hearing']}（請願者への問い {petition_totals['hearing_petitioner']}・紹介議員への問い {petition_totals['hearing_introducer']}）、"
        f"審査の日の質疑 {petition_totals['answered'] + petition_totals['unanswered']}（答えのあるもの {petition_totals['answered']}・答えの無い問い {petition_totals['unanswered']}））。"
        "字のままの欄は記録の行にあり、範囲の ◆・◎ はちょうど1回ずつ（挨拶の欄を含めて）、答えた人の種類は請願者（参考人）・紹介議員\n"
        f"  委員長の問い（表の chair_question_lines）{cq_totals['n']}（尋ねた人の肩書「委員長」は、印があり表の行の問いだけ）\n"
        + "\n".join(count_lines)
    )


if __name__ == "__main__":
    main()
