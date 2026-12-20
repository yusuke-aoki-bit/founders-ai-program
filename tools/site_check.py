# -*- coding: utf-8 -*-
"""リンク切れの点検。

使い方（リポジトリの一番上で）:
    python3 tools/site_check.py              # サイト内のリンクと配布物だけ（速い・毎回）
    python3 tools/site_check.py --external   # 外部サイトへのリンクも調べる（遅い・週1回）

見つかれば一覧を出して、終了コード 1 で終わる。
"""
import glob, os, re, sys, urllib.parse, urllib.request
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = ("mailto:", "tel:", "javascript:", "data:", "#")
# 自動の点検を断るサイトがあるので、これらは「要目視」として扱い、失敗にしない
SOFT = {401, 403, 405, 429, 999}

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.found = []
    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src") and v:
                self.found.append(v.strip())

def pages():
    # 読む資料（handouts/）や配布物（docs/ など）のWebページも点検する
    return sorted(glob.glob(os.path.join(ROOT, "*.html")) + [f for f in glob.glob(os.path.join(ROOT, "*", "*.html"))
                   if os.path.basename(os.path.dirname(f)) not in ("src", "shots", "tools")])

def check_local(page, href):
    path = urllib.parse.unquote(href.split("#")[0].split("?")[0])
    if not path:
        return True
    full = os.path.normpath(os.path.join(os.path.dirname(page), path))
    if os.path.isdir(full):
        full = os.path.join(full, "index.html")
    return os.path.exists(full)

def check_external(url):
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0 (site-check)"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return "接続できない: %s" % str(e)[:60]

def main():
    external = "--external" in sys.argv
    bad, soft, seen = [], [], set()
    for page in pages():
        p = Links(); p.feed(open(page, encoding="utf-8").read())
        name = os.path.basename(page)
        for href in p.found:
            if href.startswith(SKIP):
                continue
            if re.match(r"https?://", href):
                if not external or href in seen:
                    continue
                seen.add(href)
                st = check_external(href)
                if st in SOFT:
                    soft.append((name, href, st))
                elif not (isinstance(st, int) and st < 400):
                    bad.append((name, href, st))
            elif href.startswith("//"):
                continue
            elif not check_local(page, href):
                bad.append((name, href, "ファイルが無い"))
    for n, h, s in bad:
        print("切れている\t%s\t%s\t%s" % (s, h, n))
    for n, h, s in soft:
        print("要目視\t%s\t%s\t%s" % (s, h, n))
    print("ページ %d 枚／切れている %d 件／要目視 %d 件" % (len(pages()), len(bad), len(soft)))
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
