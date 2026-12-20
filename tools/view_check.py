# -*- coding: utf-8 -*-
"""表示の点検。全ページをパソコン幅とスマホ幅で開き、画面写真を撮る。

使い方（リポジトリの一番上で）:
    pip install playwright && python3 -m playwright install --with-deps chromium
    python3 tools/view_check.py        # 写真は shots/ に出る

調べるもの: ページのスクリプトエラー／読み込めない画像やCSS（404）／スマホ幅での横はみ出し。
見つかれば一覧を出して、終了コード 1 で終わる。
"""
import functools, glob, http.server, os, sys, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "shots")
SIZES = {"pc": (1150, 950), "sp": (390, 800)}
CHROME = os.environ.get("CHROME_PATH")  # 手元の Chrome を使うときだけ指定

def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    h = functools.partial(Quiet, directory=ROOT)
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s

def main():
    os.makedirs(OUT, exist_ok=True)
    srv = serve(); base = "http://127.0.0.1:%d/" % srv.server_address[1]
    names = sorted(os.path.relpath(p, ROOT).replace(os.sep, "/") for p in
                   glob.glob(os.path.join(ROOT, "*.html")) + [f for f in glob.glob(os.path.join(ROOT, "*", "*.html"))
                   if os.path.basename(os.path.dirname(f)) not in ("src", "shots", "tools")])
    problems = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
        for name in names:
            for tag, (w, h) in SIZES.items():
                pg = b.new_page(viewport={"width": w, "height": h})
                errs = []
                pg.on("pageerror", lambda e: errs.append("スクリプトエラー: %s" % str(e)[:80]))
                pg.on("response", lambda r: errs.append("読み込めない(%d): %s" % (r.status, r.url.replace(base, ""))) if r.url.startswith(base) and r.status >= 400 else None)
                pg.goto(base + name, wait_until="load")
                pg.wait_for_timeout(500)
                if tag == "sp":
                    sw = pg.evaluate("document.documentElement.scrollWidth")
                    cw = pg.evaluate("document.documentElement.clientWidth")
                    if sw > cw + 1:
                        errs.append("スマホ幅で横にはみ出し: %dpx > %dpx" % (sw, cw))
                pg.screenshot(path=os.path.join(OUT, "%s_%s.png" % (name[:-5].replace("/", "_"), tag)), full_page=False)
                problems += ["%s\t%s\t%s" % (name, tag, e) for e in errs]
                pg.close()
        b.close()
    srv.shutdown()
    for line in problems:
        print(line)
    print("ページ %d 枚 × 2 幅／問題 %d 件／写真は shots/" % (len(names), len(problems)))
    sys.exit(1 if problems else 0)

if __name__ == "__main__":
    main()
