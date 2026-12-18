"""
サイトの全ページを取って、フォルダに置く・2つのフォルダを比べる（高山市版、2026-12-19。運用 第2段階）。

  python takayama/scripts/capture_site.py capture <出力フォルダ> [--base https://mirai-gikai-takayama.vercel.app]
  python takayama/scripts/capture_site.py compare <前のフォルダ> <後のフォルダ>

- 取るもの：サイトマップ（/sitemap.xml）の URL の全部と、/llms.txt・/sitemap.xml そのもの。
  サイトマップの URL のホストは --base に置きかえる（手元の next start を取るときは --base http://localhost:3002）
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

DEFAULT_BASE = "https://mirai-gikai-takayama.vercel.app"
MAX_WORKERS = 2  # 上げない
TIMEOUT_SEC = 60
RETRY_WAITS = [5, 15, 30]
STOP_AFTER_BAD_IN_A_ROW = 3
USER_AGENT = "Mozilla/5.0 (mirai-gikai-takayama capture_site)"
EXTRA_PATHS = ["/llms.txt", "/sitemap.xml"]
EXIT_UNHEALTHY = 3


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

    def get_with_retry(self, url: str) -> tuple[int, str, float, int]:
        t0 = time.time()
        status, body = self.fetch(url)
        tries = 0
        while is_bad(status) and tries < len(self.waits) and not self.stopped:
            self.sleep(self.waits[tries])
            tries += 1
            status, body = self.fetch(url)
        return status, body, time.time() - t0, tries

    def one(self, path: str) -> None:
        if self.stopped:
            return
        status, body, sec, tries = self.get_with_retry(self.base + path)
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

    def run(self) -> dict:
        self.out.mkdir(parents=True, exist_ok=True)
        status, body = self.fetch(self.base + "/sitemap.xml")
        if status != 200:
            raise Unhealthy(f"サイトマップを取れません（{status}）")
        paths = [re.sub(r"^https?://[^/]+", "", u) or "/" for u in re.findall(r"<loc>(.*?)</loc>", body)]
        paths = list(dict.fromkeys(paths + EXTRA_PATHS))
        t0 = time.time()
        with ThreadPoolExecutor(MAX_WORKERS) as ex:
            list(ex.map(self.one, paths))
        meta = {"base": self.base, "pages": len(paths), "sitemap_urls": len(paths) - len(EXTRA_PATHS),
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
    removed = sorted(set(pa) - set(pb))
    added = sorted(set(pb) - set(pa))
    print(f"サイトマップの URL：消えた {len(removed)}・足した {len(added)}")
    for p in (removed + added)[:20]:
        print("   ", "消えた" if p in removed else "足した", p)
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
    ap = argparse.ArgumentParser(description="サイトの全ページを取る・比べる（同時に2つまで）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture")
    c.add_argument("out")
    c.add_argument("--base", default=DEFAULT_BASE)
    m = sub.add_parser("compare")
    m.add_argument("before")
    m.add_argument("after")
    a = ap.parse_args(argv)
    if a.cmd == "capture":
        cap = Capturer(a.base, Path(a.out))
        try:
            meta = cap.run()
        except Unhealthy as e:
            print(f"取るのをやめました：{e}")
            sys.exit(EXIT_UNHEALTHY)
        n_bad = sum(1 for v in cap.index.values() if v["status"] != 200)
        print(f"{meta['pages']} ページ（サイトマップの URL {meta['sitemap_urls']}）を同時に {meta['workers']} つで {meta['sec']}秒・"
              f"200 でないもの {n_bad}・取り直し {sum(v['retries'] for v in cap.index.values())}")
    else:
        sys.exit(compare(Path(a.before), Path(a.after)))


if __name__ == "__main__":
    main()
