"""
サイトのページを取って、フォルダに置く・2つのフォルダを比べる（高山市版、2026-12-19。運用 第2段階・第3段階）。

  python takayama/scripts/capture_site.py capture <出力フォルダ> [--sessions <slug>,…]          # 本番：抜き取り（40〜60ページ）
  python takayama/scripts/capture_site.py capture <出力フォルダ> --base http://localhost:3002   # 手元：全ページ
  python takayama/scripts/capture_site.py compare <前のフォルダ> <後のフォルダ>

- **本番（localhost でない向き先）は、ふだんは抜き取り**（運用 第3段階）。決まったページ（SAMPLE_FIXED・BIG_BILLS・
  でたらめな id の議案）と、サイトマップの並びから決まった間隔で選ぶ会期の一覧・議案・一般質問。`--sessions` を書くと、
  その会期の一覧と、議案（SESSION_BILLS まで）・一般質問（SESSION_QUESTIONS まで）を足す。打つたびに同じページを取る
- **本番の全ページは `--all` を書いたときだけ。** それでも `--use-cache-quota` を付けないと取らない（ページの数と、
  覚える仕組みへの書き込みの枠を使うことを出して、終了コード2）。全ページの取得は Vercel の Runtime Cache の書き込み
  （30日で20万単位）を使うので、とまとさんの了承があるときだけ
- 手元（localhost・127.0.0.1・[::1]）に向けたときは、いままでどおり全ページ（`--sample` で抜き取り）
- 全ページで取るもの：サイトマップ（/sitemap.xml）の URL の全部と、/llms.txt・/sitemap.xml そのもの。
  サイトマップの URL のホストは --base に置きかえる
- **同時に取るのは2つまで**（MAX_WORKERS。引数では上げられない。2026-12-19 に同時に6つで取ったあと、本番が遅くなったため）
- 1ページごとに時間切れ（60秒）を持ち、時間切れ・つながらない・5xx は、5・15・30秒あけて3回まで取り直す
- **5xx（または時間切れ）が、取り直したあとも続けて3ページで出たら、取るのをやめて「本番の調子がおかしい」と出し、終了コード3**
  （重ねて取りにいかない）
- 置くもの：ページごとに、HTML から script・style・タグを外した見えている字（1行目は URL）。`_index.json` に、URL ごとの
  状態の番号・秒数・ファイル名。/llms.txt と /sitemap.xml は、返ったままの字
- 取ったものはリポジトリに入れない（スクラッチなど、リポジトリの外のフォルダへ）。この道具には、鍵も氏名も書かない

比べる（compare）：
- サイトマップの URL の増減、状態の番号の違い、字の違うページ
- 字の違いを、次のどれかに分けて数える：
  title の場所だけ（Next.js は <title> を head にも body にも出すことがある）／ホームのランダムなカード（ホーム `/` だけの違い）／会期の並び（違う行が、会期の名前・「ほか」・数・見出しだけ）／
  数字の幅（全角と半角の違いだけ）／そのほか（違う行を、はじめのいくつか出す）
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import html
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, urlparse

DEFAULT_BASE = "https://mirai-gikai-takayama.vercel.app"
MAX_WORKERS = 2  # 上げない
TIMEOUT_SEC = 60
RETRY_WAITS = [5, 15, 30]
STOP_AFTER_BAD_IN_A_ROW = 3
USER_AGENT = "Mozilla/5.0 (mirai-gikai-takayama capture_site)"
EXTRA_PATHS = ["/llms.txt", "/sitemap.xml"]
EXIT_UNHEALTHY = 3
EXIT_NEEDS_APPROVAL = 2

# 抜き取り（運用 第3段階）。決まったページ
SAMPLE_FIXED = [
    "/", "/sessions", "/for-ai-readers", "/llms.txt", "/sitemap.xml",
    "/bills", "/questions", "/committee-reviews", "/faq", "/search?q=" + quote("道路"),
]
# いちばん大きい議案のページ（令和6年3月 議第39号、令和5年9月 認第1号）
BIG_BILLS = ["/bills/6d867f82-6bd4-58e1-93ff-66fd27680e35", "/bills/228f92e9-8770-5e2e-8585-ec630589330b"]
NOT_FOUND_BILL = "/bills/00000000-0000-4000-8000-000000000000"
# 議員の一覧と、議員のページを決まった3人（議員 第2段階。議長をした人・問いが0で委員間討議で発言した行がある人・会派が変わった人）。
# 氏名の URL はサイトマップと同じ符号化した形。サイトマップに無くても取る（議員のページを出す前は 404 になる）
SAMPLE_MEMBERS = ["/members"] + ["/members/" + quote(n) for n in ("榎隆司", "倉田博之", "西本泰輝")]
SAMPLE_SESSIONS = 3  # 会期の一覧を取る会期の数（サイトマップの並びの、はじめ・まんなか・おわり）
SAMPLE_BILLS = 8
SAMPLE_QUESTIONS = 4
SESSION_BILLS = 10  # --sessions の会期ごと
SESSION_QUESTIONS = 5
QUOTA_NOTE = "覚える仕組みへの書き込みの枠（Vercel の Runtime Cache Writes。30日で20万）を使う。とまとさんの了承が要る"


class Unhealthy(Exception):
    """5xx・時間切れが続いた（本番の調子がおかしい）"""


def fetch(url: str, timeout: float = TIMEOUT_SEC) -> tuple[int, str]:
    """1回取る。状態の番号と本文。つながらない・時間切れは 0"""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # 時間切れ・接続の誤り
        return 0, f"{type(e).__name__}: {e}"


def is_bad(status: int) -> bool:
    return status == 0 or status >= 500


def visible_text(body: str) -> str:
    """見えている字。ページの <title> は、head にも body にも出ることがある（Next.js が後から流す）ので、
    取り出して1行目（[title] …）に置く。図（svg）の中の <title> は、ほかの字と同じに扱う"""
    no_svg = re.sub(r"<svg\b.*?</svg>", "", body, flags=re.S)
    m = re.search(r"<title[^>]*>(.*?)</title>", no_svg, flags=re.S)
    title = html.unescape(m.group(1)).strip() if m else ""
    if m:
        body = body.replace(m.group(0), "", 1)
    t = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", "", body, flags=re.S)
    t = re.sub(r"<[^>]+>", "\n", t)
    t = html.unescape(t)
    return "\n".join([TITLE_PREFIX + title] + [x.strip() for x in t.split("\n") if x.strip()])


def is_local(base: str) -> bool:
    return (urlparse(base).hostname or "") in ("localhost", "127.0.0.1", "::1")


def sitemap_paths(body: str) -> list[str]:
    return [re.sub(r"^https?://[^/]+", "", u) or "/" for u in re.findall(r"<loc>(.*?)</loc>", body)]


def spread(items: list[str], n: int) -> list[str]:
    """並びから、決まった間隔で n 個（はじめ・おわりを含む）。打つたびに同じ"""
    if len(items) <= n:
        return list(items)
    if n == 1:
        return [items[0]]
    return [items[round(i * (len(items) - 1) / (n - 1))] for i in range(n)]


def sample_paths(sitemap: list[str]) -> list[str]:
    """抜き取りのページ（--sessions の分は別）"""
    in_map = set(sitemap)
    slugs = list(dict.fromkeys(p.split("/")[2] for p in sitemap if re.match(r"^/sessions/[^/]+/", p)))
    lists = [p for slug in spread(slugs, SAMPLE_SESSIONS)
             for p in (f"/sessions/{slug}/bills", f"/sessions/{slug}/questions", f"/sessions/{slug}/committee-reviews")
             if p in in_map]
    bills = sorted(p for p in sitemap if p.startswith("/bills/") and p not in BIG_BILLS)
    questions = sorted(p for p in sitemap if p.startswith("/questions/"))
    out = SAMPLE_FIXED + SAMPLE_MEMBERS + BIG_BILLS + [NOT_FOUND_BILL] + lists + spread(bills, SAMPLE_BILLS) + spread(questions, SAMPLE_QUESTIONS)
    return list(dict.fromkeys(out))


def links(body: str, prefix: str) -> list[str]:
    return list(dict.fromkeys(re.findall(r'href="(' + re.escape(prefix) + r'[0-9a-zA-Z-]+)"', body)))


def file_name(url_path: str) -> str:
    return hashlib.md5(url_path.encode("utf-8")).hexdigest() + ".txt"


class Capturer:
    def __init__(self, base: str, out: Path, fetcher=fetch, sleep=time.sleep, waits=None) -> None:
        self.base = base.rstrip("/")
        self.out = out
        self.fetch = fetcher
        self.sleep = sleep
        self.waits = RETRY_WAITS if waits is None else waits
        self.lock = threading.Lock()
        self.bad_in_a_row = 0
        self.stopped = False
        self.index: dict[str, dict] = {}
        self.bodies: dict[str, str] = {}
        self.fetched = 0

    def get_with_retry(self, url: str) -> tuple[int, str, float, int]:
        t0 = time.time()
        status, body = self.fetch(url)
        tries = 0
        while is_bad(status) and tries < len(self.waits) and not self.stopped:
            self.sleep(self.waits[tries])
            tries += 1
            status, body = self.fetch(url)
        with self.lock:
            self.fetched += 1 + tries
        return status, body, time.time() - t0, tries

    def one(self, path: str, got: tuple[int, str, float, int] | None = None) -> None:
        if self.stopped or path in self.index:
            return
        status, body, sec, tries = got or self.get_with_retry(self.base + path)
        self.bodies[path] = body
        raw = path in EXTRA_PATHS
        text = body if raw else visible_text(body)
        name = file_name(path)
        (self.out / name).write_text(path + "\n" + text, encoding="utf-8")
        with self.lock:
            self.index[path] = {"status": status, "sec": round(sec, 2), "retries": tries, "file": name}
            if is_bad(status):
                self.bad_in_a_row += 1
                if self.bad_in_a_row >= STOP_AFTER_BAD_IN_A_ROW:
                    self.stopped = True
            else:
                self.bad_in_a_row = 0

    def run(self, mode: str = "all", sessions: list[str] | None = None) -> dict:
        """mode: all（全ページ）／sample（抜き取り）。sessions は抜き取りに足す会期の slug"""
        self.out.mkdir(parents=True, exist_ok=True)
        got = self.get_with_retry(self.base + "/sitemap.xml")
        if got[0] != 200:
            raise Unhealthy(f"サイトマップを取れません（{got[0]}）")
        sitemap = sitemap_paths(got[1])
        self.one("/sitemap.xml", got)
        t0 = time.time()
        if mode == "all":
            paths = list(dict.fromkeys(sitemap + EXTRA_PATHS))
        else:
            paths = sample_paths(sitemap)
            for slug in sessions or []:
                lists = [f"/sessions/{slug}/{k}" for k in ("bills", "questions", "committee-reviews")]
                lists = [p for p in lists if p in sitemap]
                if not lists:
                    raise ValueError(f"サイトマップに無い会期です：{slug}")
                for p in lists:
                    self.one(p)
                paths += lists
                paths += links(self.bodies.get(f"/sessions/{slug}/bills", ""), "/bills/")[:SESSION_BILLS]
                paths += links(self.bodies.get(f"/sessions/{slug}/questions", ""), "/questions/")[:SESSION_QUESTIONS]
            paths = list(dict.fromkeys(paths))
        with ThreadPoolExecutor(MAX_WORKERS) as ex:
            list(ex.map(self.one, paths))
        meta = {"base": self.base, "mode": mode, "sessions": sessions or [], "pages": len(self.index),
                "sitemap_urls": len(sitemap), "fetched": self.fetched,
                "sec": round(time.time() - t0, 1), "workers": MAX_WORKERS, "stopped": self.stopped}
        (self.out / "_index.json").write_text(
            json.dumps({"meta": meta, "pages": self.index}, ensure_ascii=False, indent=1), encoding="utf-8")
        if self.stopped:
            raise Unhealthy("5xx か時間切れが、取り直したあとも続けて出ました。本番の調子がおかしいので、取るのをやめました")
        return meta


# ---------------- 比べる ----------------

Z = str.maketrans("０１２３４５６７８９", "0123456789")
SESSION_LINE = re.compile(r"^(令和\d+年第\d+回(定例会|臨時会)(（.*）)?|ほか|\d+|件( ▾)?|委員会|一般質問|議案|会期)$")
TITLE_PREFIX = "[title] "


def without_title(lines: list[str], title: str) -> list[str]:
    """ページの title を外す（[title] の行。ない形（前の版で取ったもの）では、title と同じ字の最初の行）"""
    if lines and lines[0].startswith(TITLE_PREFIX):
        return lines[1:]
    out = list(lines)
    if title in out:
        out.remove(title)
    return out


def page_title(*sides: list[str]) -> str:
    for lines in sides:
        if lines and lines[0].startswith(TITLE_PREFIX):
            return lines[0][len(TITLE_PREFIX):]
    return ""


def classify(path: str, before: list[str], after: list[str]) -> tuple[str, list[str]]:
    if before == after:
        return "同じ", []
    title = page_title(before, after)
    if title:
        before, after = without_title(before, title), without_title(after, title)
        if before == after:
            return "同じ", []
    if sorted(before) == sorted(after):
        # 字は同じで、title の出る場所（行の順）だけが違う（前の版で取ったものどうし）
        return "title の場所だけ", []
    d = [x for x in difflib.unified_diff(before, after, lineterm="", n=0) if x[:1] in "+-" and not x.startswith(("+++", "---"))]
    if path == "/":
        return "ホームのランダムなカード", d
    bn = [x.translate(Z) for x in before]
    an = [x.translate(Z) for x in after]
    if bn == an:
        return "数字の幅", d
    if d and all(SESSION_LINE.match(x[1:].strip()) for x in d):
        return "会期の並び", d
    return "そのほか", d


def load(folder: Path) -> dict:
    return json.loads((folder / "_index.json").read_text(encoding="utf-8"))


def read_lines(folder: Path, name: str) -> list[str]:
    return (folder / name).read_text(encoding="utf-8").split("\n")[1:]


def compare(a: Path, b: Path) -> int:
    A, B = load(a), load(b)
    pa, pb = A["pages"], B["pages"]
    print(f"前 {len(pa)} ページ（{A['meta']['sec']}秒）・後 {len(pb)} ページ（{B['meta']['sec']}秒）")
    print(f"前は {A['meta'].get('mode', 'all')}・後は {B['meta'].get('mode', 'all')}")
    removed = sorted(set(pa) - set(pb))
    added = sorted(set(pb) - set(pa))
    print(f"取ったページ：前だけ {len(removed)}・後だけ {len(added)}")
    for p in (removed + added)[:20]:
        print("   ", "前だけ" if p in removed else "後だけ", p)
    if "/sitemap.xml" in pa and "/sitemap.xml" in pb:
        sa = set(sitemap_paths((a / pa["/sitemap.xml"]["file"]).read_text(encoding="utf-8")))
        sb = set(sitemap_paths((b / pb["/sitemap.xml"]["file"]).read_text(encoding="utf-8")))
        print(f"サイトマップの URL：{len(sa)} → {len(sb)}（消えた {len(sa - sb)}・足した {len(sb - sa)}）")
        for p in sorted(sa - sb)[:10] + sorted(sb - sa)[:10]:
            print("   ", "消えた" if p in sa else "足した", p)
    kinds: dict[str, list[str]] = {}
    status_changed = []
    samples: dict[str, list[str]] = {}
    for p in sorted(set(pa) & set(pb)):
        if pa[p]["status"] != pb[p]["status"]:
            status_changed.append(f"{p} {pa[p]['status']} → {pb[p]['status']}")
        k, d = classify(p, read_lines(a, pa[p]["file"]), read_lines(b, pb[p]["file"]))
        kinds.setdefault(k, []).append(p)
        if k == "そのほか" and len(samples) < 5:
            samples[p] = d[:6]
    print(f"状態の番号が違うページ：{len(status_changed)}")
    for s in status_changed[:20]:
        print("   ", s)
    bad = [p for p in pb if pb[p]["status"] != 200]
    print(f"後で 200 でないページ：{len(bad)}")
    for k in ("同じ", "title の場所だけ", "ホームのランダムなカード", "数字の幅", "会期の並び", "そのほか"):
        print(f"  {k}：{len(kinds.get(k, []))}")
    for p, d in samples.items():
        print(f"   そのほか {p}")
        for x in d:
            print("      ", x[:150])
    return 1 if (removed or added or status_changed or kinds.get("そのほか") or kinds.get("会期の並び")) else 0


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="サイトのページを取る・比べる（同時に2つまで。本番はふだん抜き取り）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture")
    c.add_argument("out")
    c.add_argument("--base", default=DEFAULT_BASE)
    c.add_argument("--sessions", default="", help="抜き取りに足す会期の slug（コンマで区切る）")
    c.add_argument("--all", action="store_true", help="全ページ（本番では --use-cache-quota も要る）")
    c.add_argument("--sample", action="store_true", help="手元でも抜き取りにする")
    c.add_argument("--use-cache-quota", action="store_true", help="本番の全ページを取ってよい（とまとさんの了承があるときだけ）")
    m = sub.add_parser("compare")
    m.add_argument("before")
    m.add_argument("after")
    a = ap.parse_args(argv)
    if a.cmd == "capture":
        local = is_local(a.base)
        sessions = [x for x in a.sessions.split(",") if x]
        mode = "all" if (a.all or (local and not a.sample and not sessions)) else "sample"
        if mode == "all" and not local and not a.use_cache_quota:
            # ここでは何も取らない（数えるためにサイトマップを取ることもしない）
            print(f"本番の全ページ（サイトマップの URL の全部と /llms.txt・/sitemap.xml。2026-12-19 で906ページ）を取ろうとしています。{QUOTA_NOTE}。")
            print("取っていません。了承があるなら、--use-cache-quota を付けて、もう一度打ってください。")
            sys.exit(EXIT_NEEDS_APPROVAL)
        cap = Capturer(a.base, Path(a.out))
        try:
            meta = cap.run(mode, sessions)
        except Unhealthy as e:
            print(f"取るのをやめました：{e}（取った回数 {cap.fetched}）")
            sys.exit(EXIT_UNHEALTHY)
        except ValueError as e:
            print(f"取っていません：{e}")
            sys.exit(EXIT_NEEDS_APPROVAL)
        n_bad = sum(1 for v in cap.index.values() if v["status"] != 200)
        kind = "全ページ" if mode == "all" else "抜き取り"
        print(f"{kind} {meta['pages']} ページ（サイトマップの URL {meta['sitemap_urls']}）を同時に {meta['workers']} つで {meta['sec']}秒・"
              f"200 でないもの {n_bad}・取り直し {sum(v['retries'] for v in cap.index.values())}・取った回数 {meta['fetched']}")
    else:
        sys.exit(compare(Path(a.before), Path(a.after)))


if __name__ == "__main__":
    main()
