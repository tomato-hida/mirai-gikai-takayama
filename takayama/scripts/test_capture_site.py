"""capture_site.py の試し（標準ライブラリだけ。python takayama/scripts/test_capture_site.py）"""

import sys
import tempfile
import threading
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capture_site as cs  # noqa: E402

SITEMAP = "<urlset><url><loc>https://example.invalid/</loc></url>" + "".join(
    f"<url><loc>https://example.invalid/bills/{i}</loc></url>" for i in range(8)
) + "</urlset>"


class FakeSite:
    def __init__(self, status_of=lambda path, n: 200, delay=0.0):
        self.status_of = status_of
        self.calls: dict[str, int] = {}
        self.lock = threading.Lock()
        self.now = 0
        self.max_now = 0
        self.delay = delay

    def __call__(self, url: str, timeout: float = 0):
        path = url.replace("http://x", "") or "/"
        with self.lock:
            self.calls[path] = self.calls.get(path, 0) + 1
            n = self.calls[path]
            self.now += 1
            self.max_now = max(self.max_now, self.now)
        try:
            import time
            time.sleep(self.delay)
            if path == "/sitemap.xml":
                return 200, SITEMAP
            st = self.status_of(path, n)
            return st, f"<html><head><title>{path} | site</title></head><body><p>{path}</p></body></html>"
        finally:
            with self.lock:
                self.now -= 1


class TestCapture(unittest.TestCase):
    def run_site(self, site):
        out = Path(tempfile.mkdtemp())
        cap = cs.Capturer("http://x", out, fetcher=site, sleep=lambda s: None)
        return cap, out

    def test_同時に2つまで(self):
        self.assertEqual(cs.MAX_WORKERS, 2)
        site = FakeSite(delay=0.02)
        cap, out = self.run_site(site)
        meta = cap.run()
        self.assertLessEqual(site.max_now, 2)
        self.assertEqual(meta["sitemap_urls"], 9)
        self.assertTrue((out / "_index.json").exists())

    def test_5xx_は3回まで取り直す(self):
        site = FakeSite(lambda p, n: 503 if p == "/bills/3" and n <= 2 else 200)
        cap, _ = self.run_site(site)
        cap.run()
        self.assertEqual(cap.index["/bills/3"]["status"], 200)
        self.assertEqual(cap.index["/bills/3"]["retries"], 2)

    def test_5xx_が続いたらやめる(self):
        site = FakeSite(lambda p, n: 500 if p.startswith("/bills") else 200)
        cap, _ = self.run_site(site)
        with self.assertRaises(cs.Unhealthy):
            cap.run()
        self.assertTrue(cap.stopped)
        self.assertLess(sum(1 for p in site.calls if p.startswith("/bills")), 8)

    def test_title_は1行目_svg_の_title_は外さない(self):
        t = cs.visible_text("<svg><title>図</title></svg><p>本文</p><title>ページ | site</title>")
        self.assertEqual(t.split("\n"), ["[title] ページ | site", "図", "本文"])


SITEMAP2 = "<urlset>" + "".join(
    f"<url><loc>https://example.invalid{p}</loc></url>"
    for p in ["/", "/sessions", "/faq"]
    + [f"/sessions/s{i}/{k}" for i in range(6) for k in ("bills", "questions")]
    + [f"/bills/b{i:02d}" for i in range(30)]
    + [f"/questions/q{i:02d}" for i in range(20)]
) + "</urlset>"


class TestSample(unittest.TestCase):
    def test_抜き取りは毎回同じで_数が収まる(self):
        sm = cs.sitemap_paths(SITEMAP2)
        a, b = cs.sample_paths(sm), cs.sample_paths(sm)
        self.assertEqual(a, b)
        self.assertLessEqual(len(a), 60)
        for p in cs.SAMPLE_FIXED + cs.SAMPLE_MEMBERS + cs.BIG_BILLS + [cs.NOT_FOUND_BILL]:
            self.assertIn(p, a)
        # 議員の一覧と決まった3人（議員 第2段階）。ふだんの抜き取りは40ページまで
        self.assertEqual(len(cs.SAMPLE_MEMBERS), 4)
        self.assertLessEqual(len(a), 40)
        self.assertEqual(sum(1 for p in a if p.startswith("/bills/b")), cs.SAMPLE_BILLS)
        self.assertEqual(sum(1 for p in a if p.startswith("/questions/q")), cs.SAMPLE_QUESTIONS)
        self.assertIn("/sessions/s0/bills", a)
        self.assertIn("/sessions/s5/bills", a)

    def test_会期を指すと_その会期の議案と一般質問を足す(self):
        body_of = {
            "/sitemap.xml": SITEMAP2,
            "/sessions/s2/bills": "".join(f'<a href="/bills/b{i:02d}">' for i in range(15)),
            "/sessions/s2/questions": "".join(f'<a href="/questions/q{i:02d}">' for i in range(9)),
        }
        got = []

        def fetcher(url, timeout=0):
            path = url.replace("http://x", "")
            got.append(path)
            return 200, body_of.get(path, "<html><title>t</title></html>")

        cap = cs.Capturer("http://x", Path(tempfile.mkdtemp()), fetcher=fetcher, sleep=lambda s: None)
        meta = cap.run("sample", ["s2"])
        for i in range(cs.SESSION_BILLS):
            self.assertIn(f"/bills/b{i:02d}", cap.index)
        for i in range(cs.SESSION_QUESTIONS):
            self.assertIn(f"/questions/q{i:02d}", cap.index)
        self.assertEqual(len(got), len(set(got)))  # 同じページを2回取らない
        self.assertEqual(meta["fetched"], len(got))
        self.assertLessEqual(meta["pages"], 60)

    def test_本番の全ページは合図なしでは取らない_何も取りにいかない(self):
        with mock.patch.object(cs, "fetch") as f, mock.patch.object(cs.Capturer, "run") as run:
            with self.assertRaises(SystemExit) as e:
                cs.main(["capture", tempfile.mkdtemp(), "--all"])
            self.assertEqual(e.exception.code, cs.EXIT_NEEDS_APPROVAL)
            f.assert_not_called()
            run.assert_not_called()

    def test_本番のふだんは抜き取り_手元は全ページ(self):
        modes = []
        with mock.patch.object(cs.Capturer, "run", lambda self, mode="all", sessions=None: modes.append(mode) or {
            "pages": 0, "sitemap_urls": 0, "workers": 2, "sec": 0, "fetched": 0}):
            cs.main(["capture", tempfile.mkdtemp()])
            cs.main(["capture", tempfile.mkdtemp(), "--base", "http://localhost:3002"])
            cs.main(["capture", tempfile.mkdtemp(), "--all", "--use-cache-quota"])
        self.assertEqual(modes, ["sample", "all", "all"])


class TestClassify(unittest.TestCase):
    def test_分け方(self):
        self.assertEqual(cs.classify("/a", ["x"], ["x"])[0], "同じ")
        self.assertEqual(cs.classify("/", ["x"], ["y"])[0], "ホームのランダムなカード")
        self.assertEqual(cs.classify("/a", ["１２"], ["12"])[0], "数字の幅")
        self.assertEqual(
            cs.classify("/a", ["本文", "令和8年第6回定例会（12月定例会）", "ほか", "19"], ["本文"])[0], "会期の並び"
        )
        self.assertEqual(cs.classify("/a", ["本文"], ["ちがう"])[0], "そのほか")

    def test_title_の場所だけ(self):
        old = ["T | s", "本文"]
        new = ["[title] T | s", "本文"]
        self.assertEqual(cs.classify("/a", old, new)[0], "同じ")
        self.assertEqual(cs.classify("/a", ["本文", "T | s"], ["T | s", "本文"])[0], "title の場所だけ")


if __name__ == "__main__":
    unittest.main()
