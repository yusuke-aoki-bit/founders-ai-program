# -*- coding: utf-8 -*-
"""読む資料（各回のWebページ）を、登壇スライドの原稿から作る。

使い方（リポジトリの一番上で）:
    python3 tools/build_handouts.py        # slides/data/NN.json → handouts/01.html〜12.html と handouts/index.html

正本は slides/data/NN.json（登壇スライドの原稿）です。PowerPoint は2026年12月20日にやめました。
文言を直すときは JSON の "t" を書き換え、tools/build_slides.py とこれを流します。
notes（講師の台本）は読みません。受講者が読む資料なので、台本は載せません。
"""
import glob, html, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_equiv  # Claude・Gemini での手順（ChatGPT以外のAI）

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "slides", "data")
OUT = os.path.join(ROOT, "handouts")
FOOT_TOP = 6300000          # これより下はスライドのフッター
RIGHT_COL = 6000000         # これより右は右の列
E = html.escape


def boxes(slide):
    """本文のテキストボックスを (top, left, text) で上から順に返す。フッターと矢印は除く。"""
    out = []
    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        t = sh.text_frame.text.strip()
        if not t or t == "▶" or sh.top >= FOOT_TOP:
            continue
        out.append((sh.top, sh.left, t))
    return sorted(out)


def rows(bx, tol=120000):
    """top が近いものを1行にまとめる（左から順）。"""
    res = []
    for top, left, t in bx:
        if res and abs(res[-1][0] - top) <= tol:
            res[-1][1].append((left, t))
        else:
            res.append([top, [(left, t)]])
    return [[t for _, t in sorted(r)] for _, r in res]


def lines(t):
    return [x.strip() for x in t.split("\n") if x.strip()]


def bullets(t):
    return [re.sub(r"^[・\-–―]\s*", "", x) for x in lines(t)]


def ul(items):
    return "<ul>" + "".join("<li>%s</li>" % E(x) for x in items) + "</ul>"


def kv_table(pairs, head=None):
    h = ""
    if head:
        h = "<thead><tr>%s</tr></thead>" % "".join("<th>%s</th>" % E(x) for x in head)
    body = "".join("<tr><th scope=\"row\">%s</th><td>%s</td></tr>" % (E(k), E(v)) for k, v in pairs)
    return "<table class=\"kv\">%s<tbody>%s</tbody></table>" % (h, body)


def sec(n, kicker, title, inner, sid):
    return ('<section id="%s"><h2><span class="no">%02d</span><span class="kk">%s</span>%s</h2>%s</section>'
            % (sid, n, E(kicker), E(title), inner))


class _TF:
    def __init__(self, sh):
        self.text = "\n".join("".join(r["t"] for r in p["runs"]) for p in sh.get("paras", [])).replace("\x0b", "\n")


class _Shape:
    """JSON の図形を、python-pptx の図形と同じ読み方で扱うための小さな入れ物。"""
    def __init__(self, sh):
        self.left, self.top, self.width, self.height = sh["x"], sh["y"], sh["w"], sh["h"]
        self.has_text_frame = bool(sh.get("paras"))
        self.text_frame = _TF(sh) if self.has_text_frame else None


class _Slide:
    def __init__(self, sl):
        self.shapes = [_Shape(x) for x in sl["shapes"]]


def parse(path):
    with open(path, encoding="utf-8") as fh:
        deck = json.load(fh)
    S = {"steps": []}
    for slide in [_Slide(x) for x in deck["slides"]]:
        bx = boxes(slide)
        kind = bx[0][2]
        rest = bx[1:]
        if kind.startswith("経営者のための"):
            t = [x[2] for x in bx]
            S["n"] = int(re.sub(r"\D", "", t[1]))
            S["title"], S["sub"] = t[2], t[3]
            S["take"] = t[5] if len(t) > 5 else ""
        elif kind == "今日の出発点":
            S["why_head"] = rest[0][2]
            items = [r for r in rows(rest[1:])]
            S["why_lines"] = [r[-1] for r in items if r[0] == "―"]
            S["why_punch"] = [r[0] for r in items if r[0] != "―"][-1]
        elif kind == "今日のゴール":
            S["goal"], S["flow"] = rest[0][2], rest[1][2]
            tl = rows(rest[2:], tol=10000)
            S["bar"] = list(zip(tl[0], tl[1])) if len(tl) >= 2 else []
        elif kind == "考え方":
            S["concept_head"] = rest[0][2]
            items, note = [], ""
            for r in rows(rest[1:]):
                if len(r) == 1:
                    note = r[0]
                else:
                    r = [x for x in r if not x.isdigit()] if len(r) > 2 else r
                    items.append((r[0], r[1]))
            S["concept"], S["concept_note"] = items, note
        elif kind == "比べて見る":
            S["cmp_head"] = rest[0][2]
            cols = {"L": [], "R": []}
            for top, left, t in rest[1:]:
                cols["R" if left >= RIGHT_COL else "L"].append(t)
            def side(c):
                return {"label": c[0], "input": c[1],
                        "out": [re.sub(r"^・", "", x) for x in c[2:-1]], "lesson": c[-1]}
            S["bad"], S["good"] = side(cols["L"]), side(cols["R"])
        elif kind in ("今日触る画面の地図", "今日の流れ"):
            S["map_title"], S["map_head"] = kind, rest[0][2]
            body = [b for b in rest[1:]]
            note = [b for b in body if b[1] < 900000]
            cells = [b for b in body if b[1] >= 900000]
            # 番号ごとに、同じ left で下に続く2つ（名前・説明）を拾う
            nums = [b for b in cells if b[2].isdigit()]
            items = []
            for top, left, num in sorted(nums, key=lambda b: int(b[2])):
                below = sorted([b for b in cells if b[1] == left and b[0] > top and not b[2].isdigit()])
                below = [b for b in below if b[0] - top < 1400000][:2]
                items.append((below[0][2], below[1][2] if len(below) > 1 else ""))
            S["map"], S["map_note"] = items, (note[-1][2] if note else "")
        elif kind.startswith("画面手順"):
            st = {"head": rest[0][2], "do": [], "input_label": "", "input": "", "ok": "", "stuck": []}
            L = [b for b in rest[1:] if b[1] < RIGHT_COL]
            R = [b for b in rest[1:] if b[1] >= RIGHT_COL]
            ltxt = [b for b in sorted(L) if not b[2].isdigit() and b[2] != "どこを開く・どこを押す"]
            mode = "do"
            for top, left, t in ltxt:
                if left <= 1100000 and mode == "do" and st["do"]:
                    st["input_label"] = t; mode = "label"; continue
                if mode == "do":
                    st["do"].append(t)
                else:
                    st["input"] += t
            rt = [b[2] for b in sorted(R)]
            for i, t in enumerate(rt):
                if t == "こう出たらOK" and i + 1 < len(rt):
                    st["ok"] = rt[i + 1]
                if t.startswith("止まったら") and i + 1 < len(rt):
                    st["stuck"] = bullets(rt[i + 1])
            S["steps"].append(st)
        elif kind == "記入例":
            S["ex_head"], S["ex_label"] = rest[0][2], rest[1][2]
            r = rows(rest[2:])
            S["ex_rows"] = [tuple(x) for x in r if len(x) == 2]
            S["ex_caption"] = [x[0] for x in r if len(x) == 1][-1]
        elif kind == "止まりやすい所":
            S["stuck_head"] = rest[0][2]
            r = rows(rest[1:])
            pairs = []
            for i in range(0, len(r) - 1, 2):
                if r[i][0] == "こうなったら":
                    pairs.append((r[i + 1][0], r[i + 1][1]))
            S["stuck"] = pairs
        elif kind == "想定問答":
            S["qa_head"] = rest[0][2]
            t = [b[2] for b in rest[1:]]
            S["qa"] = list(zip(t[0::2], t[1::2]))
        elif kind == "用語":
            S["terms_head"] = rest[0][2]
            r = rows(rest[1:])
            S["terms"] = [tuple(x) for x in r if len(x) == 2]
            S["terms_note"] = " ".join(x[0] for x in r if len(x) == 1)
        elif kind == "業務への組み込み":
            S["embed_head"], S["embed_sub"] = rest[0][2], rest[1][2]
            S["embed"] = [tuple(x) for x in rows(rest[2:]) if len(x) == 2]
        elif "ひとつだけ" in kind:
            S["hw_title"] = kind.replace("　ひとつだけ", "")
            L = [b[2] for b in sorted(rest) if b[1] < 7000000]
            R = [b[2] for b in sorted(rest) if b[1] >= 7000000]
            S["hw"] = L[0]
            S["hw_why_label"] = L[1] if len(L) > 2 else "なぜこの宿題か"
            S["hw_why"] = L[-1]
            # 右の列: 次回 / 見出し / 説明 / 持ち物の見出し / 持ち物 / 添え書き
            S["next_head"], S["next_line"] = R[1], R[2]
            S["bring_label"], S["bring"], S["next_foot"] = R[3], bullets(R[4]), (R[5] if len(R) > 5 else "")
    return S


CSS = """
:root{color-scheme:light dark;--ink:#1d1d1f;--sub:#6e6e73;--line:#e8e8ed;--bg:#ffffff;--card:#f5f5f7;--acc:#0071e3;--seal:#b64400;--navy:#0058b0;--ok:#e6f4ec}
@media (prefers-color-scheme:dark){:root{--ink:#f5f5f7;--sub:#a1a1a6;--line:#2c2c2e;--bg:#000000;--card:#1c1c1e;--acc:#2997ff;--seal:#ff9f5a;--navy:#6cb6ff;--ok:#12291d}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.85 -apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP","Yu Gothic UI",system-ui,sans-serif;-webkit-text-size-adjust:100%}
.wrap{max-width:46rem;margin:0 auto;padding:1.2rem clamp(1rem,4vw,2rem) 4rem}
.top{display:flex;justify-content:space-between;gap:.6rem;flex-wrap:wrap;font-size:.82rem;color:var(--sub);border-bottom:1px solid var(--line);padding-bottom:.6rem}
.top a{color:inherit}
header.hd{margin:1.6rem 0 1.2rem}
.hd .n{color:var(--seal);font-weight:700;letter-spacing:.08em}
.hd h1{font-size:clamp(1.45rem,5vw,1.9rem);line-height:1.4;margin:.2rem 0 .3rem}
.hd .sub{color:var(--sub);margin:0}
table{border-collapse:collapse;width:100%;margin:.6rem 0 1rem;font-size:.95rem}
th,td{border:1px solid var(--line);padding:.55rem .7rem;vertical-align:top;text-align:left}
th{background:rgba(0,113,227,.06);font-weight:700}
table.kv th[scope=row]{width:32%}
.tw{overflow-x:auto}
table.eq{min-width:34rem;font-size:.9rem}
table.eq th[scope=row]{width:22%}
.summary th{width:8.5rem}
section{margin-top:2.2rem}
h2{font-size:1.2rem;line-height:1.5;border-bottom:2px solid var(--navy);padding-bottom:.3rem;margin:0 0 .8rem}
h2 .no{color:var(--seal);margin-right:.6rem;font-variant-numeric:tabular-nums}
h2 .kk{font-size:.8rem;color:var(--sub);margin-right:.5rem;font-weight:500}
h3{font-size:1.05rem;margin:1.4rem 0 .4rem}
.lead{font-weight:700;color:var(--navy);font-size:1.05rem}
.punch{font-weight:700;color:var(--seal);border-left:4px solid var(--seal);padding:.2rem 0 .2rem .8rem}
.lesson{background:var(--ok);padding:.5rem .8rem;font-weight:700;border-radius:10px}
.lesson:before{content:"→ ";color:var(--seal)}
.quote{background:var(--card);border:1px solid var(--line);border-left:5px solid #d2d2d7;padding:.5rem .8rem;margin:.4rem 0}
.cmp{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
.cmp>div{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:.6rem .9rem}
.cmp .lb{font-size:.82rem;color:var(--sub);font-weight:700}
@media(max-width:640px){.cmp{grid-template-columns:1fr}}
ol.flow{padding-left:1.4rem}
ol.flow li{margin:.3rem 0}
.step{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:.4rem 1rem .8rem;margin:1rem 0}
.step h3{margin-top:.6rem}
.step h3 .sn{color:var(--seal);font-size:.85rem;margin-right:.5rem}
.step .lb{font-size:.82rem;color:var(--sub);font-weight:700;margin:.6rem 0 .1rem}
pre{white-space:pre-wrap;word-break:break-word;background:rgba(0,113,227,.05);border:1px solid var(--line);padding:.6rem .8rem;border-radius:10px;font:inherit;font-size:.93rem;margin:.2rem 0}
.ok{background:var(--ok);padding:.4rem .7rem;border-radius:10px;margin:.2rem 0}
.qa dt{font-weight:700;color:var(--navy);margin-top:.9rem}
.qa dt:before{content:"Q　";color:var(--seal)}
.qa dd{margin:.2rem 0 0}
.qa dd:before{content:"A　";color:var(--navy);font-weight:700}
.hw{background:var(--ok);font-weight:700;font-size:1.05rem;padding:.7rem 1rem;border-radius:16px}
.note{color:var(--sub);font-size:.9rem}
nav.pn{display:flex;justify-content:space-between;gap:1rem;margin-top:3rem;border-top:1px solid var(--line);padding-top:1rem;font-size:.92rem}
nav.pn a{color:var(--acc)}
.toc{columns:2;font-size:.9rem;padding-left:1.4rem}
.toc a{color:var(--acc)}
@media(max-width:640px){.toc{columns:1}}
ol.list{padding:0;list-style:none}
ol.list li{background:var(--card);border:1px solid var(--line);border-radius:16px;margin:.6rem 0;padding:.7rem 1rem}
ol.list a{font-weight:700;color:var(--ink);text-decoration:none;font-size:1.05rem}
ol.list a:hover{text-decoration:underline}
ol.list .n{color:var(--seal);font-weight:700;margin-right:.5rem}
ol.list p{margin:.2rem 0 0;color:var(--sub);font-size:.9rem}
@media print{.top,nav.pn{display:none}body{background:#fff;color:#000}.step,.cmp>div{break-inside:avoid}}
"""

HEAD = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="googlebot" content="noindex,nofollow">
<meta name="description" content="{desc}">
<title>{title}</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22><text y=%2214%22 font-size=%2214%22>📖</text></svg>">
<style>{css}</style>
</head>
<body>
<div class="wrap">
"""
TAIL = "</div>\n</body>\n</html>\n"
BRAND = "経営者のためのAI実装講座　各回の資料"


def fname(n):
    return "%02d.html" % n


def page(S, allS):
    n = S["n"]
    out = [HEAD.format(desc=E("第%d回 %s。%s" % (n, S["title"], S["sub"])),
                       title=E("第%d回 %s｜各回の資料" % (n, S["title"])), css=CSS)]
    out.append('<div class="top"><span>%s</span><a href="index.html">全12回の一覧</a></div>' % BRAND)
    out.append('<header class="hd"><div class="n">第%d回</div><h1>%s</h1><p class="sub">%s</p></header>'
               % (n, E(S["title"]), E(S["sub"])))
    out.append('<table class="summary"><tbody>'
               '<tr><th scope="row">この回のゴール</th><td>%s</td></tr>'
               '<tr><th scope="row">手元に残るもの</th><td>%s</td></tr></tbody></table>'
               % (E(S["goal"]), E(S["take"])))

    secs, k = [], 0
    def add(kicker, title, inner, sid):
        nonlocal k
        k += 1
        secs.append((sid, title))
        out.append(sec(k, kicker, title, inner, sid))

    add("出発点", S["why_head"], ul(S["why_lines"]) + '<p class="punch">%s</p>' % E(S["why_punch"]), "why")
    bar = kv_table(S["bar"], head=("時間", "すること")) if S.get("bar") else ""
    add("ゴール", "この回のゴールと、120分の使い方",
        '<p class="lead">%s</p><p>%s</p>%s' % (E(S["goal"]), E(S["flow"]), bar), "goal")
    add("考え方", S["concept_head"], kv_table(S["concept"]) + "<p>%s</p>" % E(S["concept_note"]), "concept")

    def side(d):
        return ('<div><p class="lb">%s</p><div class="quote">%s</div>%s<p class="lesson">%s</p></div>'
                % (E(d["label"]), E(d["input"]), ul(d["out"]), E(d["lesson"])))
    add("比べて見る", S["cmp_head"], '<div class="cmp">%s%s</div>' % (side(S["bad"]), side(S["good"])), "compare")

    items = "".join("<li><b>%s</b><br>%s</li>" % (E(a), E(b)) for a, b in S["map"])
    inner = '<p>%s</p><ol class="flow">%s</ol>' % (E(S["map_head"]), items)
    if S["map_note"]:
        inner += '<p class="note">%s</p>' % E(S["map_note"])
    add("流れ", S["map_title"], inner, "map")

    if S["steps"]:
        total = len(S["steps"])
        h = ['<p>ご自身の画面で、上から順に進めます。1つ終えるごとに「こう出たらOK」を確かめてから次へ進みます。</p>']
        if n in ai_equiv.ROWS:
            h.append('<p class="note">画面の名前は ChatGPT の例です。Claude・Gemini をお使いの方は、<a href="#others">Claude・Geminiでは</a>の表を見ながら進めてください。</p>')
        for i, st in enumerate(S["steps"], 1):
            h.append('<div class="step" id="step%d"><h3><span class="sn">STEP %d / %d</span>%s</h3>' % (i, i, total, E(st["head"])))
            h.append('<p class="lb">どこを開く・どこを押す</p><ol>%s</ol>' % "".join("<li>%s</li>" % E(x) for x in st["do"]))
            if st["input"]:
                h.append('<p class="lb">%s</p><pre>%s</pre>' % (E(st["input_label"]), E(st["input"])))
            if st["ok"]:
                h.append('<p class="lb">こう出たらOK</p><p class="ok">%s</p>' % E(st["ok"]))
            if st["stuck"]:
                h.append('<p class="lb">止まったら・気をつける所</p>%s' % ul(st["stuck"]))
            h.append("</div>")
        add("画面手順", "画面の手順", "".join(h), "steps")

    if n in ai_equiv.ROWS:
        rows = "".join("<tr><th scope=\"row\">%s</th><td>%s</td><td>%s</td></tr>" % (E(a), E(b), E(c))
                       for a, b, c in ai_equiv.ROWS[n])
        inner = ('<p>この講座は ChatGPT・Claude・Gemini のどれでも進められます。考え方と手順の順番は同じで、ボタンの名前と置き場所だけが違います。</p>'
                 '<div class="tw"><table class="kv eq"><thead><tr><th>やること</th><th>Claude</th><th>Gemini</th></tr></thead>'
                 '<tbody>%s</tbody></table></div>'
                 '<p class="note">%s時点の公式ヘルプで確認。画面の名前は数か月で変わります。見つからないときは、各社のヘルプで機能名を検索してください。'
                 '出典：%s</p>') % (rows, ai_equiv.CHECKED, "、".join(
                     '<a href="%s" target="_blank" rel="noopener">%s</a>' % (u, E(t)) for t, u in ai_equiv.SOURCES))
        add("ほかのAI", "Claude・Geminiでは", inner, "others")

    add("記入例", S["ex_head"], '<p class="lb"><b>%s</b></p>%s<p>%s</p>'
        % (E(S["ex_label"]), kv_table(S["ex_rows"]), E(S["ex_caption"])), "example")
    add("止まりやすい所", S["stuck_head"], kv_table(S["stuck"], head=("こうなったら", "こうします")), "stuck")
    add("よく聞かれること", S["qa_head"],
        '<dl class="qa">%s</dl>' % "".join("<dt>%s</dt><dd>%s</dd>" % (E(q), E(a)) for q, a in S["qa"]), "qa")
    inner = kv_table(S["terms"])
    if S.get("terms_note"):
        inner += '<p class="note">%s</p>' % E(S["terms_note"])
    add("用語", S["terms_head"], inner, "terms")
    add("業務への組み込み", S["embed_head"], "<p>%s</p>%s" % (E(S["embed_sub"]), kv_table(S["embed"])), "embed")
    add(S["hw_title"], S["hw_title"] + "（ひとつだけ）",
        '<p class="hw">%s</p><h3>%s</h3><p>%s</p>' % (E(S["hw"]), E(S["hw_why_label"]), E(S["hw_why"])), "hw")
    inner = '<p class="lead">%s</p><p>%s</p><h3>%s</h3>%s' % (
        E(S["next_head"]), E(S["next_line"]), E(S["bring_label"]), ul(S["bring"]))
    if S["next_foot"]:
        inner += '<p class="note">%s</p>' % E(S["next_foot"])
    add("次回", "次回まで" if n < 12 else "修了後", inner, "next")

    # 目次は見出しの直後に差し込む
    toc = '<nav aria-label="この回の目次"><ol class="toc">%s</ol></nav>' % "".join(
        '<li><a href="#%s">%s</a></li>' % (sid, E(t)) for sid, t in secs)
    out.insert(4, toc)

    prev = allS.get(n - 1); nxt = allS.get(n + 1)
    out.append('<nav class="pn"><span>%s</span><span>%s</span></nav>' % (
        '<a href="%s">← 第%d回 %s</a>' % (fname(n - 1), n - 1, E(prev["title"])) if prev else '<a href="index.html">← 一覧</a>',
        '<a href="%s">第%d回 %s →</a>' % (fname(n + 1), n + 1, E(nxt["title"])) if nxt else '<a href="index.html">一覧 →</a>'))
    out.append(TAIL)
    return "".join(out)


def index(allS):
    out = [HEAD.format(desc="全12回の各回の資料。前日に読んで中身を入れ、終わったあとの復習にも使います。",
                       title="各回の資料｜経営者のためのAI実装講座", css=CSS)]
    out.append('<div class="top"><span>%s</span><a href="../index.html#course">講座のページへ</a></div>' % BRAND)
    out.append('<header class="hd"><h1>各回の資料　全12回</h1><p class="sub">'
               '各回の前日に読んでおくと、当日の120分を手を動かす時間に使えます。終わったあとの復習にも使えます。'
               'スマホでもパソコンでも読めます。印刷するときは、ブラウザの印刷から。</p></header>')
    out.append('<ol class="list">')
    for n in sorted(allS):
        S = allS[n]
        out.append('<li><a href="%s"><span class="n">第%d回</span>%s</a><p>%s</p><p>手元に残るもの：%s</p></li>'
                   % (fname(n), n, E(S["title"]), E(S["sub"]), E(S["take"])))
    out.append("</ol>")
    out.append(TAIL)
    return "".join(out)


def main():
    files = sorted(glob.glob(os.path.join(SRC, "*.json")))
    if not files:
        sys.exit("slides/data/*.json が見つかりません")
    allS = {}
    for f in files:
        S = parse(f)
        allS[S["n"]] = S
    os.makedirs(OUT, exist_ok=True)
    for n, S in sorted(allS.items()):
        p = os.path.join(OUT, fname(n))
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(page(S, allS))
        print(os.path.relpath(p, ROOT), "STEP", len(S["steps"]))
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(index(allS))
    print("handouts/index.html")


if __name__ == "__main__":
    main()
