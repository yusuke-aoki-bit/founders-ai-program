# -*- coding: utf-8 -*-
"""Word の配布物（docx）から、ブラウザで読むWebページを作る。PDFの代わり。

使い方（リポジトリの一番上で）:
    python3 tools/build_docs.py        # DOCS に並べた docx → 同じフォルダの *.html

正本は Word（docx）です。中身を直すときは Word を直して、これを流します。
見出しは Word の見出しスタイル（Heading1〜3）から、強調は太字から取ります。
要 python-docx（pip install python-docx）。
"""
import collections, html, os, re
import docx
from docx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = html.escape

# (docx, 出力するhtml, ページの題, 誰向けか)
DOCS = [
    ("docs/AI実装講座_1対1版_講師用ハンドブック.docx", "docs/handbook.html", "講師用ハンドブック", "講師用"),
    ("docs/AI実装講座_1対1版_カリキュラム設計書.docx", "docs/curriculum.html", "カリキュラム設計書", "提案・契約前にお渡しする資料"),
    ("demo/AI実装講座_ChatGPT操作手順書.docx", "demo/chatgpt-guide.html", "ChatGPT操作手順書", "講師用"),
    ("demo/AI実装講座_デモ素材集_第1-4回.docx", "demo/demo-1-4.html", "デモ素材集 第1〜4回", "講師用"),
    ("demo/AI実装講座_デモ素材集_第7-9回.docx", "demo/demo-7-9.html", "デモ素材集 第7〜9回", "講師用"),
    ("samples/AI実装講座_成果物サンプル.docx", "samples/sample.html", "成果物サンプル（記入済み）", "提案でお見せする見本"),
    ("templates/AI実装講座_成果物テンプレート集_文書編.docx", "templates/templates.html", "成果物テンプレート集 文書編", "受講者と一緒に埋める雛形"),
    ("legal/AI実装講座_覚書ひな形.docx", "legal/memorandum.html", "覚書ひな形", "講師用（弁護士の確認前の雛形）"),
]

HEAD = {"Heading1": "h2", "Heading2": "h3", "Heading3": "h4", "Title": "h1"}


def pstyle(p):
    pPr = p.find(qn("w:pPr"))
    if pPr is None:
        return ""
    s = pPr.find(qn("w:pStyle"))
    return s.get(qn("w:val")) if s is not None else ""


def shaded(p):
    pPr = p.find(qn("w:pPr"))
    if pPr is None:
        return False
    sh = pPr.find(qn("w:shd"))
    fill = sh.get(qn("w:fill")) if sh is not None else None
    return bool(fill and fill.upper() not in ("AUTO", "FFFFFF"))


def runs(p):
    """段落の中身を (text, bold, size) の並びで返す。"""
    out = []
    for r in p.iter(qn("w:r")):
        t = "".join((x.text or "") if x.tag == qn("w:t") else ("\n" if x.tag in (qn("w:br"), qn("w:cr")) else ("\t" if x.tag == qn("w:tab") else ""))
                    for x in r)
        if not t:
            continue
        rPr = r.find(qn("w:rPr"))
        b = False; sz = 0
        if rPr is not None:
            bb = rPr.find(qn("w:b"))
            b = bb is not None and bb.get(qn("w:val")) not in ("0", "false")
            s = rPr.find(qn("w:sz"))
            if s is not None:
                sz = int(s.get(qn("w:val"))) / 2
        out.append((t, b, sz))
    return out


def inline(rs):
    h = []
    for t, b, _ in rs:
        t = E(t).replace("\n", "<br>").replace("\t", "　")
        h.append("<strong>%s</strong>" % t if b else t)
    s = "".join(h).replace("</strong><strong>", "")
    # 原稿に残ったマークダウンの太字（**…**）も太字にする
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)


def text(rs):
    return "".join(t for t, _, _ in rs).strip()


def is_list(p):
    pPr = p.find(qn("w:pPr"))
    return pstyle(p) == "ListParagraph" or (pPr is not None and pPr.find(qn("w:numPr")) is not None)


def cell_html(tc):
    parts = []
    for p in tc.iter(qn("w:p")):
        rs = runs(p)
        if text(rs):
            parts.append(inline(rs))
    return "<br>".join(parts)


def table_html(tbl):
    rows = []
    for tr in tbl.findall(qn("w:tr")):
        cells = []
        for tc in tr.findall(qn("w:tc")):
            tcPr = tc.find(qn("w:tcPr"))
            span = 1; vmerge = None
            if tcPr is not None:
                g = tcPr.find(qn("w:gridSpan"))
                if g is not None:
                    span = int(g.get(qn("w:val")))
                v = tcPr.find(qn("w:vMerge"))
                if v is not None:
                    vmerge = v.get(qn("w:val")) or "continue"
            if vmerge == "continue":
                continue
            a = ' colspan="%d"' % span if span > 1 else ""
            cells.append("<td%s>%s</td>" % (a, cell_html(tc)))
        if cells:
            rows.append("<tr>%s</tr>" % "".join(cells))
    ncols = max((len(re.findall(r"<td", r)) for r in rows), default=0)
    cls = "one" if ncols <= 1 else ""
    return '<div class="tw"><table class="%s">%s</table></div>' % (cls, "".join(rows))


def convert(path):
    d = docx.Document(path)
    body = d.element.body
    # 本文中に何度も出る短い行（各章の柱）は外す
    cnt = collections.Counter()
    for p in body.findall(qn("w:p")):
        t = text(runs(p))
        if t and len(t) < 50:
            cnt[t] += 1
    running = {t for t, c in cnt.items() if c >= 4 and ("／" in t or "　" in t) and not t.startswith(("■", "□", "▶", "・"))}

    out, toc, lst = [], [], []
    hid = 0

    def flush():
        if lst:
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % x for x in lst))
            lst.clear()

    for el in body:
        if el.tag == qn("w:tbl"):
            flush(); out.append(table_html(el)); continue
        if el.tag != qn("w:p"):
            continue
        rs = runs(el)
        t = text(rs)
        if not t or t in running or re.fullmatch(r"[─━—\-=]{5,}", t):
            continue
        st = pstyle(el)
        tag = HEAD.get(st)
        size = max((s for _, _, s in rs), default=0)
        allbold = all(b for x, b, _ in rs if x.strip())
        if not tag and allbold and size >= 17:
            tag = "p class=\"kick\""   # 表紙の大きな文字。ページの題は DOCS の題を使う
        elif not tag and allbold and size >= 13 and len(t) < 60:
            tag = "p class=\"sub\""
        elif not tag and allbold and size >= 11 and len(t) < 60 and not is_list(el) and not t.startswith(("▶", "→", "・")):
            tag = "h4"
        if tag in ("h2", "h3", "h4", "h1"):
            flush()
            if tag == "h1":
                tag = "h2"
            if t.replace("　", "").replace(" ", "") == "目次":
                continue  # Word の目次は使わず、ページの目次を出す
            hid += 1
            out.append('<%s id="s%d">%s</%s>' % (tag, hid, E(t), tag))
            if tag in ("h2", "h3"):
                toc.append((tag, "s%d" % hid, t))
            continue
        if tag:
            flush(); out.append("<%s>%s</%s>" % (tag, inline(rs), tag.split()[0])); continue
        if is_list(el):
            lst.append(inline(rs)); continue
        flush()
        cls = ' class="box"' if shaded(el) else ""
        if size and size <= 9 and not cls:
            cls = ' class="small"'
        out.append("<p%s>%s</p>" % (cls, inline(rs)))
    flush()
    return "\n".join(out), toc


CSS = """
:root{color-scheme:light dark;--ink:#1d1d1f;--sub:#6e6e73;--line:#e8e8ed;--bg:#ffffff;--card:#f5f5f7;--acc:#0071e3;--seal:#b64400;--navy:#0058b0;--box:#f5f5f7}
@media (prefers-color-scheme:dark){:root{--ink:#f5f5f7;--sub:#a1a1a6;--line:#2c2c2e;--bg:#000000;--card:#1c1c1e;--acc:#2997ff;--seal:#ff9f5a;--navy:#6cb6ff;--box:#1c1c1e}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15.5px/1.85 -apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP","Yu Gothic UI",system-ui,sans-serif;-webkit-text-size-adjust:100%}
.wrap{max-width:50rem;margin:0 auto;padding:1.2rem clamp(1rem,4vw,2rem) 4rem}
.top{display:flex;justify-content:space-between;gap:.6rem;flex-wrap:wrap;font-size:.82rem;color:var(--sub);border-bottom:1px solid var(--line);padding-bottom:.6rem}
.top a{color:inherit}
.who{display:inline-block;font-size:.78rem;font-weight:700;color:var(--seal);border:1px solid var(--seal);border-radius:10px;padding:0 .45rem;margin-top:1.2rem}
h1{font-size:clamp(1.4rem,5vw,1.9rem);line-height:1.4;margin:.6rem 0 .3rem}
.kick{font-weight:700;color:var(--sub);margin:.2rem 0}
.sub{font-weight:700;color:var(--navy);font-size:1.05rem;margin:1.2rem 0 .4rem}
h2{font-size:1.25rem;line-height:1.5;border-bottom:2px solid var(--navy);padding-bottom:.3rem;margin:2.4rem 0 .8rem}
h3{font-size:1.08rem;margin:1.8rem 0 .5rem;color:var(--navy)}
h4{font-size:1rem;margin:1.2rem 0 .3rem}
.dl{font-size:.88rem;color:var(--sub)}
.dl a{color:var(--acc)}
nav.toc{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:.6rem 1rem;margin:1.2rem 0;font-size:.9rem}
nav.toc summary{cursor:pointer;font-weight:700}
nav.toc ol{margin:.4rem 0 0;padding-left:1.2rem}
nav.toc li.h3{list-style:none;margin-left:.8rem;font-size:.86rem}
nav.toc a{color:var(--acc)}
.tw{overflow-x:auto;margin:.6rem 0 1rem}
table{border-collapse:collapse;width:100%;font-size:.92rem}
td{border:1px solid var(--line);padding:.5rem .65rem;vertical-align:top;min-width:5em}
tr:first-child td{background:rgba(0,113,227,.06)}
table.one td{background:var(--box)!important}
.box{background:var(--box);border-left:4px solid var(--acc);padding:.5rem .8rem;border-radius:10px}
.small{font-size:.82rem;color:var(--sub)}
ul{padding-left:1.3rem}
p,li,td,h2,h3,h4{overflow-wrap:anywhere}
@media print{.top,nav.toc,.dl{display:none}body{background:#fff;color:#000}}
"""

TPL = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="googlebot" content="noindex,nofollow">
<title>{title}｜AI実装講座</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22><text y=%2214%22 font-size=%2214%22>📄</text></svg>">
<style>{css}</style>
</head>
<body>
<div class="wrap">
<div class="top"><span>経営者のためのAI実装講座</span><a href="{home}">講師用トップに戻る</a></div>
<span class="who">{who}</span>
{body}
</div>
</body>
</html>
"""


def main():
    for src, dst, title, who in DOCS:
        body, toc = convert(os.path.join(ROOT, src))
        name = os.path.basename(src)
        dl = '<p class="dl">Word で編集するとき：<a href="%s">%s</a></p>' % (E(name), E(name))
        tochtml = ""
        if len(toc) >= 3:
            tochtml = ('<nav class="toc"><details%s><summary>目次</summary><ol>%s</ol></details></nav>'
                       % (" open" if len(toc) <= 30 else "",
                          "".join('<li class="%s"><a href="#%s">%s</a></li>' % (lv, i, E(t)) for lv, i, t in toc)))
        # 題（h1）のあとに目次とWordのリンクを置く
        body = "<h1>%s</h1>\n%s%s\n%s" % (E(title), dl, tochtml, body)
        home = os.path.relpath(os.path.join(ROOT, "teacher.html"), os.path.dirname(os.path.join(ROOT, dst)))
        with open(os.path.join(ROOT, dst), "w", encoding="utf-8") as fh:
            fh.write(TPL.format(title=E(title), css=CSS, who=E(who), body=body, home=home))
        print(dst, len(body), "見出し", len(toc))


if __name__ == "__main__":
    main()
