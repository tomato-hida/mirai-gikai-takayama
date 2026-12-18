"""capture_site.py の試し（標準ライブラリだけ。python takayama/scripts/test_capture_site.py）"""

import sys
import tempfile
import threading
import unittest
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
