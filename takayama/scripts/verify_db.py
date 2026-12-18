"""
DB の中身を、匿名の鍵（anon）で読んで、生成物と照らす（高山市版、2026-12-09）。

  python takayama/scripts/verify_db.py                          全体の確かめ（本番に入れたあとは、これを流す）
  python takayama/scripts/verify_db.py --sessions <slug>[,<slug>…]   指した会期の分だけを比べる速い確かめ

- 向き先は環境変数 VERIFY_SUPABASE_URL・VERIFY_SUPABASE_ANON_KEY。
  無ければ、リポジトリの .env の NEXT_PUBLIC_SUPABASE_URL・NEXT_PUBLIC_SUPABASE_ANON_KEY（手元の DB）。
- 使うのは匿名の鍵だけ。service role の鍵は読まない・使わない。鍵の値は画面に出さない。
- 標準ライブラリだけで書いてある（PostgREST に HTTP で問い合わせる）。

照らすもの（生成物 packages/seed/main/takayama-data.generated.ts と比べる）：

1. 件数：会期、議案、議案の中身、タグ、議案とタグの組、一般質問、委員会の審査
2. 議案ごと：id（生成物の UUID v5）、会期と番号、名前、状態、経過の1行、公開の状態と日時、PDF、区分（タグ）、
   中身（やさしい版・くわしい版の題・要約・本文）が一字も同じ
3. 一般質問ごと：id（生成物の UUID v5）・議員名・会派・議席番号・日・順番・要約・題と小項目と答弁の要約（topics）・
   search_text・出典が一字も同じ
4. 委員会の審査ごと：review の中身、数の列、search_text、日付が同じ
   （請願の審査（令和5年6月の請願第1号。2026-12-18）は、DB の値だけで形と数を見る：答えた人の種類は請願者（参考人）・紹介議員、
   質疑の数は審査の日のやり取りと答えの無い問いの和で、参考人招致のやり取りは入れない。委員長の問いは表の chair_question_lines の議案だけ）
4b. 下書きに出さない氏名（委員会の表の hidden_names。請願者・医師・病院長）が、その会期の議案・議案の中身・一般質問・委員会の審査の
   DB の行のどこにも無い（氏名は committee_tool.py の hidden_names と同じに、記録の位置から実行時に取り出す。ここにも書かない）
5. 一般質問の原文の列（raw_text・answer_raw_text）を名指しで読むと、断られる
6. 読めてはいけない表（プレビューの札、インタビューなど）が、0行か、断られる
7. 書き込み（足す）を1つの表に試し、断られる。
   通ってしまったら、足した行をすぐ消して、止まって知らせる（終わりの値 2）

すべて通れば「照合 OK」と出して 0 で終わる。食い違いがあれば、その場所を出して 1 で終わる。

読み取り（2026-12-19 から）：
- 大きい表は小分けにして読む（委員会の審査は1回に50行。review の列が大きいため。ほかは500行）。
  読んだものをつないでから、いままでと同じ確かめに渡す（確かめの中身は変えていない）
- 1回の読み取りが時間切れ（statement timeout・57014）や一時の誤り（5xx・つながらない）で返ったら、
  2・5・10秒あけて3回までやり直す。それでも読めなければ「照合できず（読めなかった）」と出して 3 で終わる
  （比べる前に止まったもので、「照合 NG」（1）とは違う。決まり：少しおいて1回だけ流し直す。それでも読めなければ戻す）
"""

from __future__ import annotations

import argparse
import json
import os
import time
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_seed as vs  # noqa: E402  下書きを数え直す道具（drafts_of・about_bills_of）だけを使う
GENERATED = REPO_ROOT / "packages" / "seed" / "main" / "takayama-data.generated.ts"
BEGIN_MARK = "/* BEGIN_JSON */"
END_MARK = "/* END_JSON */"

# 匿名で読めてはいけない表（決まりを作っていない表）
FORBIDDEN_TABLES = [
    "preview_tokens",
    "interview_configs",
    "interview_questions",
    "interview_sessions",
    "interview_messages",
    "interview_report",
    "interview_rating_feedbacks",
    "report_reactions",
    "expert_registrations",
    "chats",
    "chat_usage_events",
    "ai_settings",
    "topic_analysis_versions",
    "topic_analysis_topics",
    "topic_analysis_classifications",
    "press_conferences",
    "press_conference_items",
    "press_conference_turns",
    "committee_meetings",
    "committee_meeting_topics",
    "committees",
]

# 一般質問で匿名に読ませる列（原文の2つの列は読ませない）
QUESTION_COLUMNS = (
    "id,council_session_id,question_type,questioner_name,questioner_party,questioner_number,"
    "session_day,question_date,question_order,summary,topics,search_text,source_url,publish_status"
)
VISIBLE_BILL_STATUSES = ("published", "coming_soon")

errors: list[str] = []

# 1回に読む行の数（表ごと。委員会の審査は review の列が大きいので少なく）
PAGE_ROWS = {"bill_committee_reviews": 50}
DEFAULT_PAGE_ROWS = 500
# 読み取りのやり直しの間（秒）。テストで 0 にする
RETRY_WAITS = [2, 5, 10]
# 一時の誤りとみなす返事（時間切れ・混み合い・前の Cloudflare の時間切れ）
TRANSIENT_STATUS = {408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524}
EXIT_NG = 1
EXIT_UNREADABLE = 3


class ReadFailed(Exception):
    """比べる前に、DB を読めなかった（照合 NG とは別）"""


def is_transient(status: int, data) -> bool:
    if status in TRANSIENT_STATUS or status < 0:
        return True
    return isinstance(data, dict) and data.get("code") == "57014"  # statement timeout


def check(cond: bool, message: str) -> None:
    if not cond:
        errors.append(message)


def read_env_file() -> dict[str, str]:
    env: dict[str, str] = {}
    path = REPO_ROOT / ".env"
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*([A-Z0-9_]+)\s*=\s*(.*)", line)
        if m:
            env[m.group(1)] = m.group(2).strip().strip("\"'")
    return env


def target() -> tuple[str, str, str]:
    url = os.environ.get("VERIFY_SUPABASE_URL", "")
    key = os.environ.get("VERIFY_SUPABASE_ANON_KEY", "")
    where = "環境変数 VERIFY_SUPABASE_URL・VERIFY_SUPABASE_ANON_KEY"
    if not url or not key:
        env = read_env_file()
        url = url or env.get("NEXT_PUBLIC_SUPABASE_URL", "")
        key = key or env.get("NEXT_PUBLIC_SUPABASE_ANON_KEY", "")
        where = "手元の .env（NEXT_PUBLIC_SUPABASE_URL・NEXT_PUBLIC_SUPABASE_ANON_KEY）"
    if not url or not key:
        sys.exit("向き先がありません：VERIFY_SUPABASE_URL と VERIFY_SUPABASE_ANON_KEY を設定してください")
    if role_of(key) != "anon":
        sys.exit("渡された鍵が匿名の鍵（role=anon）ではありません。匿名の鍵だけを使います（鍵の値は出しません）")
    return url.rstrip("/"), key, where


def role_of(key: str) -> str | None:
    """鍵の role を見分ける。署名は確かめない（どの鍵かを見分けるだけ）。

    - 新しい形の鍵（JWT ではない短い文字列）：頭が sb_publishable_ なら anon、sb_secret_ なら service_role
    - 古い形の鍵（JWT）：中の role を読む
    """
    import base64

    if key.startswith("sb_publishable_"):
        return "anon"
    if key.startswith("sb_secret_"):
        return "service_role"
    parts = key.split(".")
    if len(parts) != 3:
        return None
    payload = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(payload)).get("role")
    except Exception:
        return None


class Api:
    def __init__(self, url: str, key: str) -> None:
        self.url = url
        # 新しい形の鍵（sb_ で始まる）は apikey のヘッダーだけに置く（Supabase の文書：Authorization には置かない）。
        # 古い形の鍵（JWT）は、これまでどおり両方に置く
        if key.startswith("sb_"):
            self.headers = {"apikey": key}
        else:
            self.headers = {"apikey": key, "Authorization": "Bearer " + key}

    def request(self, method: str, path: str, body=None, headers=None):
        h = dict(self.headers)
        if headers:
            h.update(headers)
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            h["Content-Type"] = "application/json"
        req = urllib.request.Request(self.url + "/rest/v1/" + path, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw)
            except Exception:
                return e.code, {"message": raw[:200].decode("utf-8", "replace")}
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            # つながらない・時間切れ。一時の誤りとして返す（status -1）
            return -1, {"message": str(e)[:200]}

    def read(self, path: str, label: str, headers=None):
        """読み取りを1回。一時の誤りなら、間をあけて3回までやり直す。読めなければ ReadFailed"""
        last = ""
        for attempt in range(len(RETRY_WAITS) + 1):
            if attempt:
                print(f"   ↻ {label}：{RETRY_WAITS[attempt - 1]}秒待って、読み直し {attempt} 回目（前の返事: {last}）")
                time.sleep(RETRY_WAITS[attempt - 1])
            status, data = self.request("GET", path, headers=headers)
            if status in (200, 206):
                return data
            last = f"{status} {short(data)}"
            if not is_transient(status, data):
                break
        raise ReadFailed(f"{label} を読めませんでした（{last}）")

    def select_all(self, table: str, columns: str, order: str = "id", flt: str = "") -> list[dict]:
        """表を、PAGE_ROWS 行ずつ小分けにして読む（flt は PostgREST の絞り込み。例 council_session_id=in.(…)）"""
        rows: list[dict] = []
        step = PAGE_ROWS.get(table, DEFAULT_PAGE_ROWS)
        while True:
            q = f"{table}?select={urllib.parse.quote(columns, safe=',()*:!')}&order={order}"
            if flt:
                q += "&" + flt
            data = self.read(
                q,
                f"{table}（{len(rows) + 1}行目から {step} 行）",
                headers={"Range-Unit": "items", "Range": f"{len(rows)}-{len(rows) + step - 1}"},
            )
            rows.extend(data)
            if len(data) < step:
                return rows

    def select_in(self, table: str, columns: str, column: str, values: list[str], order: str = "id") -> list[dict]:
        """column の値が values のどれかの行を、小分けにして読む（URL が長くなりすぎないように40ずつ）"""
        rows: list[dict] = []
        for i in range(0, len(values), 40):
            part = ",".join(values[i:i + 40])
            rows.extend(self.select_all(table, columns, order=order, flt=f"{column}=in.({part})"))
        return rows


def short(data) -> str:
    if isinstance(data, dict):
        return f"{data.get('code', '')} {str(data.get('message', ''))[:80]}".strip()
    return str(data)[:80]


def load_generated() -> dict:
    text = GENERATED.read_text(encoding="utf-8")
    start = text.index(BEGIN_MARK) + len(BEGIN_MARK)
    end = text.index(END_MARK)
    return json.loads(text[start:end])


def same_time(a: str | None, b: str | None) -> bool:
    if a is None or b is None:
        return a == b
    return datetime.fromisoformat(a) == datetime.fromisoformat(b)


def compare_fields(label: str, expected: dict, actual: dict, fields: list[str]) -> None:
    for f in fields:
        check(expected.get(f) == actual.get(f), f"{label}：{f} が生成物と違う")


def target_label(host: str) -> str:
    """出力の1行目の向き先。手元かクラウドか、一目で分かる字に"""
    if host in ("127.0.0.1", "localhost", "::1"):
        return f"【手元】{host}"
    return f"★★ クラウド ★★ {host}"


BILL_COLUMNS = "id,council_session_id,bill_number,name,status,status_note,publish_status,published_at,pdf_url"
CONTENT_COLUMNS = "id,bill_id,difficulty_level,title,summary,content"
REVIEW_COLUMNS = (
    "id,bill_id,committee_name,joint_key,ronten_date,shinsa_dates,review,search_text,exchange_count,"
    "point_count,no_question_point_count,untouched_count,discussion_statement_count,part_count,committee_order"
)


def read_db(api: Api, slugs: list[str] | None):
    """DB を読む。slugs を渡したときは、その会期の行だけを読む（会期とタグの表は全部）"""
    sessions = api.select_all("council_sessions", "id,name,slug,start_date,end_date,council_url,is_active")
    tags = api.select_all("tags", "id,label,description,featured_priority")
    if slugs is None:
        bills = api.select_all("bills", BILL_COLUMNS)
        contents = api.select_all("bill_contents", CONTENT_COLUMNS)
        bills_tags = api.select_all("bills_tags", "bill_id,tag_id", order="bill_id")
        questions = api.select_all("general_questions", QUESTION_COLUMNS)
        reviews = api.select_all("bill_committee_reviews", REVIEW_COLUMNS)
        return sessions, tags, bills, contents, bills_tags, questions, reviews
    sids = [s["id"] for s in sessions if s["slug"] in slugs]
    bills = api.select_in("bills", BILL_COLUMNS, "council_session_id", sids) if sids else []
    bill_ids = [b["id"] for b in bills]
    contents = api.select_in("bill_contents", CONTENT_COLUMNS, "bill_id", bill_ids)
    bills_tags = api.select_in("bills_tags", "bill_id,tag_id", "bill_id", bill_ids, order="bill_id")
    questions = api.select_in("general_questions", QUESTION_COLUMNS, "council_session_id", sids) if sids else []
    reviews = api.select_in("bill_committee_reviews", REVIEW_COLUMNS, "bill_id", bill_ids)
    return sessions, tags, bills, contents, bills_tags, questions, reviews


def only_sessions(gen: dict, slugs: list[str]) -> dict:
    """生成物から、指した会期の分だけを切り出す（タグは全部）"""
    k = set(slugs)
    return {
        **gen,
        "sessions": [s for s in gen["sessions"] if s["slug"] in k],
        "bills": [b for b in gen["bills"] if b["session_slug"] in k],
        "generalQuestions": [q for q in gen["generalQuestions"] if q["session_slug"] in k],
        "committeeReviews": [r for r in gen["committeeReviews"] if r["session_slug"] in k],
    }


def parse_args(argv: list[str] | None = None) -> list[str] | None:
    ap = argparse.ArgumentParser(description="DB の中身を、匿名の鍵で読んで、生成物と照らす")
    ap.add_argument("--sessions", help="指した会期（slug をコンマで）の分だけを比べる速い確かめ")
    a = ap.parse_args(argv)
    if not a.sessions:
        return None
    return [s.strip() for s in a.sessions.split(",") if s.strip()]


def main(argv: list[str] | None = None) -> None:
    slugs = parse_args(argv)
    url, key, where = target()
    host = urllib.parse.urlparse(url).hostname or "?"
    print(f"向き先：{target_label(host)}（{where}。匿名の鍵で読む）")
    api = Api(url, key)
    gen = load_generated()
    if slugs is not None:
        unknown = [s for s in slugs if s not in {x["slug"] for x in gen["sessions"]}]
        if unknown:
            sys.exit(f"生成物に無い会期です：{'、'.join(unknown)}")
        gen = only_sessions(gen, slugs)
        print(f"会期を指した確かめ：{','.join(slugs)}（ほかの会期の行は読まない。本番に入れたあとは、全体の確かめを流すこと）")

    # ---- 読む（小分けに。読めなければ ReadFailed で、照合 NG とは別の終わり方をする） ----
    try:
        sessions_all, tags, bills, contents, bills_tags, questions, reviews = read_db(api, slugs)
    except ReadFailed as e:
        print(f"照合できず（読めなかった。比べる前に止まった）：{e}")
        print("決まり：少しおいて1回だけ流し直す。それでも読めなければ戻す（README_TAKAYAMA.md）")
        sys.exit(EXIT_UNREADABLE)
    sessions = sessions_all if slugs is None else [s for s in sessions_all if s["slug"] in slugs]

    slug_by_session = {s["id"]: s["slug"] for s in sessions_all}
    bill_key_by_id = {b["id"]: (slug_by_session.get(b["council_session_id"]), b["bill_number"]) for b in bills}
    tag_label_by_id = {t["id"]: t["label"] for t in tags}

    # ---- 1. 件数 ----
    gen_bills = [b for b in gen["bills"] if b["publish_status"] in VISIBLE_BILL_STATUSES]
    gen_bill_keys = {(b["session_slug"], b["bill_number"]) for b in gen_bills}
    gen_published_keys = {(b["session_slug"], b["bill_number"]) for b in gen_bills if b["publish_status"] == "published"}
    gen_questions = [q for q in gen["generalQuestions"] if q["publish_status"] == "published"]
    gen_reviews = [r for r in gen["committeeReviews"] if (r["session_slug"], r["bill_number"]) in gen_published_keys]
    counts = [
        ("会期", len(sessions), len(gen["sessions"])),
        ("議案", len(bills), len(gen_bills)),
        ("議案の中身", len(contents), len(gen_bills) * 2),
        ("タグ", len(tags), len(gen["tags"])),
        ("議案とタグの組", len(bills_tags), len(gen_bills)),
        ("一般質問", len(questions), len(gen_questions)),
        ("委員会の審査", len(reviews), len(gen_reviews)),
    ]
    for name, actual, expected in counts:
        check(actual == expected, f"件数：{name} が DB {actual}・生成物 {expected}")

    # ---- 会期・タグ ----
    db_sessions = {s["slug"]: s for s in sessions}
    for s in gen["sessions"]:
        d = db_sessions.get(s["slug"])
        check(d is not None, f"会期 {s['slug']} が DB に無い")
        if d:
            compare_fields(f"会期 {s['slug']}", s, d, ["name", "start_date", "end_date", "council_url", "is_active"])
    db_tags = {t["label"]: t for t in tags}
    for t in gen["tags"]:
        d = db_tags.get(t["label"])
        check(d is not None, f"タグ {t['label']} が DB に無い")
        if d:
            compare_fields(f"タグ {t['label']}", t, d, ["description", "featured_priority"])

    # ---- 2. 議案ごと ----
    db_bills = {bill_key_by_id[b["id"]]: b for b in bills}
    check(len(db_bills) == len(bills), "議案：会期と番号の組が重なっている")
    contents_by_bill: dict[str, dict[str, dict]] = {}
    for c in contents:
        contents_by_bill.setdefault(c["bill_id"], {})[c["difficulty_level"]] = c
    tags_by_bill: dict[str, list[str]] = {}
    for bt in bills_tags:
        tags_by_bill.setdefault(bt["bill_id"], []).append(tag_label_by_id.get(bt["tag_id"], "?"))
    for b in gen_bills:
        k = (b["session_slug"], b["bill_number"])
        label = f"議案 {k[0]} {k[1]}"
        d = db_bills.get(k)
        check(d is not None, f"{label} が DB に無い（匿名で読めない）")
        if not d:
            continue
        # id は生成物の UUID v5（入れ直しても詳細ページの URL が変わらない）
        compare_fields(label, b, d, ["id", "name", "status", "status_note", "publish_status", "pdf_url"])
        check(same_time(b["published_at"], d["published_at"]), f"{label}：published_at が生成物と違う")
        check(tags_by_bill.get(d["id"]) == [b["category"]], f"{label}：区分（タグ）が生成物と違う")
        for level in ("normal", "hard"):
            c = contents_by_bill.get(d["id"], {}).get(level)
            check(c is not None, f"{label}：{level} の中身が DB に無い")
            if c:
                compare_fields(f"{label} {level}", b["contents"][level], c, ["title", "summary", "content"])
    for k in db_bills:
        check(k in gen_bill_keys, f"議案 {k[0]} {k[1]} が生成物に無い（DB にだけある）")

    # ---- 3. 一般質問ごと ----
    def qkey(slug, q):
        return (slug, q["question_type"], q["session_day"], q["question_order"], q["questioner_name"])

    db_questions = {qkey(slug_by_session.get(q["council_session_id"]), q): q for q in questions}
    check(len(db_questions) == len(questions), "一般質問：鍵（会期・種類・日・順番・議員名）が重なっている")
    q_fields = [
        "id", "questioner_party", "questioner_number", "question_date", "summary", "topics",
        "search_text", "source_url", "publish_status",
    ]
    gen_q_keys = set()
    for q in gen_questions:
        k = qkey(q["session_slug"], q)
        gen_q_keys.add(k)
        d = db_questions.get(k)
        label = f"一般質問 {k[0]} {k[2]}日目 {k[3]}番目"
        check(d is not None, f"{label} が DB に無い（匿名で読めない）")
        if d:
            compare_fields(label, q, d, q_fields)
    for k in db_questions:
        check(k in gen_q_keys, f"一般質問 {k[0]} {k[2]}日目 {k[3]}番目 が生成物に無い（DB にだけある）")

    # ---- 4. 委員会の審査ごと ----
    db_reviews = {(*bill_key_by_id.get(r["bill_id"], (None, None)), r["committee_name"]): r for r in reviews}
    n_rounds_reviews = 0
    n_rengou_reviews = 0
    n_after_vote_reviews = 0
    # 討議をするかを決めた所（令和5年9月の議第83号・認第1号・認第5号。2026-12-18 追加）
    n_proposal_reviews = 0
    n_proposal_held = 0
    # どの議案についての問いかの札（令和5年12月の指定管理者の一括審査2つ。2026-12-18 追加）
    n_about_reviews = 0
    # 請願の審査（令和5年6月の請願第1号）と委員長の問い（令和5年6月の議第55号。2026-12-18 追加）
    n_petition_reviews = 0
    n_petition_hearing = 0
    n_chair_questions = 0
    about_groups: dict[tuple, tuple[int, int]] = {}
    r_fields = [
        "joint_key", "ronten_date", "shinsa_dates", "review", "search_text", "exchange_count", "point_count",
        "no_question_point_count", "untouched_count", "discussion_statement_count", "part_count", "committee_order",
    ]
    for r in gen_reviews:
        k = (r["session_slug"], r["bill_number"], r["committee_name"])
        d = db_reviews.get(k)
        label = f"委員会の審査 {k[0]} {k[1]} {k[2]}"
        check(d is not None, f"{label} が DB に無い（匿名で読めない）")
        if d:
            compare_fields(label, r, d, r_fields)
            # 論点整理の回が2つある一括審査（令和7年6月の議第63・68・69号）：回ごとのまとめと、論点の回を、DB の review で確かめる
            # （review 全体は上で生成物と比べている。ここでは形が崩れていないかを、DB の値だけで見る）
            rounds = (d.get("review") or {}).get("ronten_rounds")
            if rounds is not None:
                n_rounds_reviews += 1
                rv = d["review"]
                check(len(rounds) >= 2 and rounds[0].get("date") == d["ronten_date"], f"{label}：論点整理の回の1つ目の日が ronten_date と違う")
                check([x for rd in rounds for x in rd.get("sources", [])] == rv.get("ronten_sources"), f"{label}：回ごとのまとめをつないだものが ronten_sources と違う")
                # 回の議案：一括審査のまとまりを回に分けたもの（令和7年6月）か、どの回もまとまりの議案と同じ（同じ議案の論点整理の回が
                # 2つ。令和6年12月の議第106号・議第100号）
                jb = rv.get("joint_bills", [])
                split_ok = sorted(n for rd in rounds for n in rd.get("bills", [])) == sorted(jb)
                same_ok = all(rd.get("bills") == jb for rd in rounds)
                check(split_ok or same_ok, f"{label}：回の議案が一括審査の議案と違う")
                check(all(1 <= p.get("round", 0) <= len(rounds) for p in rv.get("points", [])), f"{label}：論点の回の番号が回の数の外")
                check(len({(rd.get("date"), rd.get("committee"), tuple(rd.get("bills") or [])) for rd in rounds}) == len(rounds), f"{label}：論点整理の回の日・委員会・議案が重なっている")
                # 別の委員会の論点整理の回（議第100号）：回と論点の委員会がそろっている
                if any("committee" in rd for rd in rounds):
                    check(all(rd.get("committee") for rd in rounds) and rounds[0]["committee"] == k[2], f"{label}：論点整理の回の委員会が欠けているか、1つ目の回が審査の委員会でない")
                    check(all(p.get("committee") == rounds[p.get("round", 1) - 1].get("committee") for p in rv.get("points", [])), f"{label}：論点の委員会が、その論点の回の委員会と違う")
                else:
                    check(all("committee" not in p for p in rv.get("points", [])), f"{label}：別の委員会の回が無いのに、論点が委員会を持っている")
            rv = d.get("review") or {}
            # 連合審査会の議案（令和6年12月の議第100号）：名前と日、どのやり取りも問いをした委員の委員会を持つ（その委員会は論点整理の回の委員会）
            rg = rv.get("rengou")
            exs = rv.get("exchanges", [])
            if rg is not None:
                n_rengou_reviews += 1
                check(set(rg) == {"name", "date", "skipped_explanation", "no_question_words"} and rg.get("date") in d["shinsa_dates"], f"{label}：連合審査会の項目か日が違う")
                cs = {rd.get("committee") for rd in (rv.get("ronten_rounds") or [])}
                check(all(e.get("questioner_committee") in cs for e in exs), f"{label}：問いをした委員の委員会が、論点整理の回の委員会に無い")
            else:
                check(all("questioner_committee" not in e for e in exs), f"{label}：連合審査会でないのに、やり取りが委員会を持っている")
            # 採決のあとの協議（令和6年3月の議第39号。2026-12-17 追加）：review 全体は上で生成物と比べている。ここでは DB の値だけで形を見る。
            # 字のまま持つものは空でなく、発言は話し手と要約（委員でない話し手は役職）、委員長の言葉は番号を持たず、
            # 翌日の言葉の日は審査の日より後。行番号・ファイルの名前は持たない。
            # 2026-12-18（令和5年9月の議第103号）から：next_day は無くてよく、同じ日の理事者への言葉（conveyed）は日が審査の日のどれかで、
            # 委員の発言は副委員長の ○ だけ speaker_title「副委員長」を持つ（委員でない話し手は持たない）
            av = rv.get("after_vote")
            if av is not None:
                n_after_vote_reviews += 1
                sts = av.get("statements") or []
                mem = [x for x in sts if not x.get("chair")]
                nd = av.get("next_day")
                cv = av.get("conveyed")
                ok = (
                    {"announced", "opening", "statements", "decided"} <= set(av) <= {"announced", "opening", "statements", "decided", "next_day", "conveyed"}
                    and bool(av.get("opening")) and bool(av.get("decided")) and all(isinstance(x, str) and x for x in av.get("announced", []) + av.get("decided", []))
                    and all(set(x) == {"chair", "text"} and x["text"] for x in sts if x.get("chair"))
                    and all(set(x) - {"speaker_title"} == {"no", "speaker", "speaker_is_member", "summary"} and x["summary"] for x in mem)
                    and all(x.get("speaker_title", "副委員長") == "副委員長" and (x["speaker_is_member"] or "speaker_title" not in x) for x in mem)
                    and [x["no"] for x in mem] == list(range(1, len(mem) + 1))
                    and (nd is None or (set(nd) == {"date", "words"} and bool(nd["words"]) and nd["date"] > max(d["shinsa_dates"])
                                        and all(set(w) == {"role", "text"} and w["text"] for w in nd["words"])))
                    and (cv is None or (set(cv) == {"date", "words"} and cv["date"] in d["shinsa_dates"] and bool(cv["words"])
                                        and all(isinstance(w, str) and w for w in cv["words"])))
                )
                check(ok, f"{label}：採決のあとの協議の形が違う")
                check(not re.search(r'"(line|lines|file|range|_note)"', json.dumps(av, ensure_ascii=False)), f"{label}：採決のあとの協議に行番号かファイルの名前が残っている")
            # 討議をするかを決めた所（令和5年9月の議第83号・認第1号・認第5号。2026-12-18 追加）：review 全体は上で生成物と比べている。
            # ここでは DB の値だけで形を見る：発言は話し手と要約（副委員長だけ speaker_title）、委員長の言葉は番号を持たず、起立の行は空でなく、
            # result は held・not_held で討議の held と食い違わない。行番号は持たない
            dis = rv.get("discussion") or {}
            pr = dis.get("proposal")
            if pr is not None:
                n_proposal_reviews += 1
                n_proposal_held += pr.get("result") == "held"
                psts = pr.get("statements") or []
                pmem = [x for x in psts if not x.get("chair")]
                ok = (
                    set(pr) == {"statements", "standing", "result"}
                    and {"held": True, "not_held": False}.get(pr.get("result")) is dis.get("held")
                    and all(set(x) == {"chair", "text"} and x["text"] for x in psts if x.get("chair"))
                    and all(set(x) - {"speaker_title"} == {"no", "speaker", "summary"} and x["summary"] and x.get("speaker_title", "副委員長") == "副委員長" for x in pmem)
                    and [x["no"] for x in pmem] == list(range(1, len(pmem) + 1))
                    and bool(pr.get("standing")) and all(isinstance(x, str) and x for x in pr["standing"])
                )
                check(ok, f"{label}：討議をするかを決めた所の形が違うか、result と討議の held が食い違う")
                check(not re.search(r'"(line|lines|file|range|_note)"', json.dumps(pr, ensure_ascii=False)), f"{label}：討議をするかを決めた所に行番号かファイルの名前が残っている")
            # どの議案についての問いかの札（令和5年12月の指定管理者の一括審査2つ。2026-12-18 追加）：review 全体は上で生成物と比べている。
            # ここでは DB の値だけで、札の番号がまとまりの議案の中にあり、review の about_bills（labels・tagged）がやり取りの札とそろい、
            # 札のあるやり取りの数・名指しの問いが無い議案の数が、下書きから数えた数と同じことを見る
            ab = rv.get("about_bills")
            ex_tags = [e["about_bills"] for e in exs if "about_bills" in e]
            if ab is not None or ex_tags:
                n_about_reviews += 1
                jb = rv.get("joint_bills", [])
                ok = (
                    isinstance(ab, dict) and set(ab) == {"labels", "tagged"} and len(jb) > 1
                    and list((ab.get("labels") or {}).keys()) == jb and all(isinstance(v, str) and v for v in ab["labels"].values())
                    and ab.get("tagged") == ex_tags and bool(ex_tags)
                    and all(isinstance(x, list) and x and x == [n for n in jb if n in x] and len(set(x)) == len(x) for x in ex_tags)
                )
                check(ok, f"{label}：どの議案についての問いかの札の形が違うか、札の番号がまとまりの議案の外にある")
                drs = [x for x in vs.drafts_of(k[0]) if x.get("committee") == k[2] and list(x.get("bill_numbers") or []) == jb]
                d_about = [vs.about_bills_of(e) for e in drs[0]["shinsa"].get("exchanges") or []] if len(drs) == 1 else None
                check(d_about is not None and [x for x in d_about if x] == ex_tags, f"{label}：札のあるやり取りが、下書きから数えたものと違う")
                if d_about is not None:
                    unnamed = [n for n in jb if not any(n in x for x in ex_tags)]
                    check(unnamed == [n for n in jb if not any(n in x for x in d_about)], f"{label}：名指しの問いが無い議案が、下書きから数えたものと違う")
                    about_groups[(k[0], k[2], tuple(jb))] = (len(ex_tags), len(unnamed))
            # 請願の審査（令和5年6月の請願第1号。2026-12-18 追加）：review 全体は上で生成物と比べている。ここでは DB の値だけで形と数を見る。
            # 答えた人の種類は請願者（参考人）・紹介議員だけ（紹介議員は氏名を持ち、紹介議員の一覧にいる。請願者は名前を持たない）、
            # 質疑の数（exchange_count）は審査の日のやり取りと答えの無い問いの和（参考人招致のやり取りは入れない）、結果は採決の最後の行の字にある。
            # 請願の審査でない議案の答弁に、この2つの種類は出ない。行番号・ファイルの名前は持たない
            pt = rv.get("petition")
            pkinds = ("請願者（参考人）", "紹介議員")
            if pt is not None:
                n_petition_reviews += 1
                hr = pt.get("hearing") or {}
                n_petition_hearing += len(hr.get("exchanges") or [])
                intro = pt.get("introducers") or []

                def ans_ok(a: dict) -> bool:
                    if a.get("role") == "請願者（参考人）":
                        return set(a) == {"role", "summary"} and bool(a["summary"])
                    return a.get("role") == "紹介議員" and set(a) == {"role", "speaker", "summary"} and a["speaker"] in intro and bool(a["summary"])

                ok = (
                    set(pt) == {"result", "introducers", "hearing", "ronten_more_statements", "opening", "unanswered", "close"}
                    and pt.get("result") in ("採択", "不採択") and pt["result"] in (rv.get("results") or [""])[-1]
                    and set(hr) == {"date", "opening", "explanation", "exchanges", "unanswered", "closing"}
                    and hr.get("explanation", {}).get("role") == "請願者（参考人）"
                    and all(ans_ok(a) for e in hr.get("exchanges") or [] for a in e.get("answers") or [])
                    and all(ans_ok(a) and a["role"] == "紹介議員" for e in exs for a in e.get("answers") or [])
                    and d["exchange_count"] == len(exs) + len(pt.get("unanswered") or [])
                    and bool(pt.get("opening")) and bool(pt.get("close")) and bool(hr.get("opening")) and bool(hr.get("closing"))
                )
                check(ok, f"{label}：請願の審査の形か、答えた人の種類か、質疑の数が違う")
                check(not re.search(r'"(line|lines|file|range|_note|reason|greetings)"', json.dumps(pt, ensure_ascii=False)), f"{label}：請願の審査に行番号・ファイルの名前・注記・挨拶の欄が残っている")
            else:
                check(all(a.get("role") not in pkinds and "speaker" not in a for e in exs for a in e.get("answers") or []), f"{label}：請願の審査でないのに、答えた人が請願者・紹介議員になっている")
            # 委員長の問い（令和5年6月の議第55号の262行。2026-12-18 追加）：尋ねた人の肩書「委員長」は、表に chair_question_lines のある議案だけ
            cqs = [e for e in exs if e.get("questioner_title") == "委員長"]
            if cqs:
                n_chair_questions += len(cqs)
                tb = vs.table_bill(k[0], k[2], rv.get("joint_bills") or [])
                check(bool((tb or {}).get("chair_question_lines")), f"{label}：表に委員長の問い（chair_question_lines）が無い議案で、尋ねた人の肩書が委員長になっている")
            # 議案の結果でない採決の印（議第100号の継続審査の採決）：results と同じ数で、議案の結果（null）が1つ以上
            kinds = rv.get("result_kinds")
            if kinds is not None:
                check(len(kinds) == len(rv.get("results", [])) and any(x is None for x in kinds) and any(kinds), f"{label}：議案の結果でない採決の印の数か形が違う")

    # ---- 4b. 下書きに出さない氏名（委員会の表の hidden_names）----
    # 当たるのは hidden_names を持つ委員会の会期の分だけ（ほかの会期の、同じ氏の別の話で止まらないように）。知らせる文に氏名を出さない
    hidden_sessions = []
    hidden_rows = 0
    session_id_by_slug = {v: k for k, v in slug_by_session.items()}
    for slug, cs_ in vs.ct.SESSIONS.items():
        if slugs is not None and slug not in slugs:
            continue
        words: dict[str, set[str]] = {}
        for c in cs_.values():
            got, errs = vs.ct.hidden_names(c)
            for e in errs:
                check(False, f"出さない氏名 {slug}：{e}")
            for who, ws in got.items():
                words.setdefault(who, set()).update(ws)
        if not words:
            continue
        sid = session_id_by_slug.get(slug)
        s_bills = [b for b in bills if b["council_session_id"] == sid]
        s_bill_ids = {b["id"] for b in s_bills}
        rows = s_bills + [c for c in contents if c["bill_id"] in s_bill_ids] + [q for q in questions if q["council_session_id"] == sid]
        rows += [r for r in reviews if r["bill_id"] in s_bill_ids]
        check(bool(s_bills), f"出さない氏名 {slug}：その会期の議案が DB に無い")
        for row in rows:
            text = json.dumps(row, ensure_ascii=False)
            for who, ws in words.items():
                if any(w in text for w in ws):
                    check(False, f"出さない氏名 {slug}（{row.get('bill_number') or row.get('questioner_name') or row.get('id')}）：{who}の氏名（または氏）が入っている")
        hidden_sessions.append(slug)
        hidden_rows += len(rows)

    # ---- 5. 原文の列は断られる ----
    for column in ("raw_text", "answer_raw_text"):
        status, data = api.request("GET", f"general_questions?select={column}&limit=1")
        check(status in (401, 403) and isinstance(data, dict) and data.get("code") == "42501",
              f"一般質問の {column} を匿名で読めてしまう（{status}）")
    status, data = api.request("GET", "general_questions?select=*&limit=1")
    check(status in (401, 403), f"一般質問を select=* で匿名で読めてしまう（{status}）")

    # ---- 6. 読めてはいけない表 ----
    forbidden_ok = 0
    for table in FORBIDDEN_TABLES:
        status, data = api.request("GET", f"{table}?select=*&limit=1")
        ok = (status == 200 and data == []) or status in (401, 403, 404)
        check(ok, f"{table} が匿名で読める（{status}、{len(data) if isinstance(data, list) else '?'}行）")
        forbidden_ok += ok
    status, data = api.request("GET", "bills?select=id&publish_status=not.in.(published,coming_soon)")
    check(status == 200 and data == [], "下書きなどの議案が匿名で読める")

    # ---- 7. 書き込みは断られる ----
    probe = {"label": "verify_db の書き込みの試し（残っていたら消す）", "description": None}
    status, data = api.request("POST", "tags", body=probe, headers={"Prefer": "return=representation"})
    if status in (200, 201):
        ids = [row.get("id") for row in (data or []) if isinstance(row, dict)]
        removed = []
        for i in ids:
            s2, _ = api.request("DELETE", f"tags?id=eq.{i}", headers={"Prefer": "return=representation"})
            removed.append(f"{i}:{s2}")
        print("!! 匿名の鍵で tags に書き込めてしまった。足した行を消した（id:消したときの返事）：", ", ".join(removed))
        print("!! 消せていなければ、管理者の側で label が「verify_db の書き込みの試し…」の行を消すこと。ここで止まる。")
        sys.exit(2)
    write_refused = f"{status} {short(data)}"
    check(status in (401, 403), f"tags への書き込みの返事が想定外（{write_refused}）")

    # ---- 結果 ----
    if errors:
        print(f"照合 NG：{len(errors)}件")
        for e in errors[:50]:
            print("  -", e)
        if len(errors) > 50:
            print(f"  …ほか {len(errors) - 50}件")
        sys.exit(EXIT_NG)
    hidden_line = (f"{vs.ct.hidden_redacted_note()}。" if vs.ct.hidden_redacted_note()
                   else f"出さない氏名は{'・'.join(hidden_sessions) or '（当たる会期なし）'}の{hidden_rows}行に無い。")
    print(
        f"照合 OK{'（会期を指した確かめ：' + ','.join(slugs) + '）' if slugs else ''}："
        f"会期{len(sessions)}・議案{len(bills)}・中身{len(contents)}・タグ{len(tags)}・組{len(bills_tags)}、"
        f"一般質問{len(questions)}、委員会の審査{len(reviews)}（論点整理の回が2つある審査{n_rounds_reviews}・連合審査会の審査{n_rengou_reviews}・採決のあとの協議がある審査{n_after_vote_reviews}・"
        f"討議をするかを決めた所を持つ審査{n_proposal_reviews}（討議をした{n_proposal_held}・しなかった{n_proposal_reviews - n_proposal_held}）・"
        f"どの議案についての問いかの札を持つ審査{n_about_reviews}（{len(about_groups)}まとまり。札のあるやり取り{sum(x[0] for x in about_groups.values())}・"
        f"名指しの問いが無い議案{sum(x[1] for x in about_groups.values())}。下書きから数えた数と同じ）・"
        f"請願の審査{n_petition_reviews}（参考人招致のやり取り{n_petition_hearing}。質疑の数に入れない）・委員長の問い{n_chair_questions}）。"
        f"{hidden_line}"
        f"原文の列は断られる。読めてはいけない表{forbidden_ok}/{len(FORBIDDEN_TABLES)}は0行か断られる。"
        f"書き込みは断られる（{write_refused}）"
    )


if __name__ == "__main__":
    main()
