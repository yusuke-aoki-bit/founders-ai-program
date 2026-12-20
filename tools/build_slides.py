# -*- coding: utf-8 -*-
"""登壇スライド（Web）を作る。

使い方（リポジトリの一番上で）:
    python3 tools/build_slides.py      # slides/data/NN.json → slides/NN.html と slides/index.html

正本は slides/data/NN.json です（PowerPoint は2026年12月20日にやめました）。
1枚のスライド＝slides の1要素、図形1つ＝shapes の1行です。位置と大きさは EMU（幅 12192000 × 高さ 6858000）。
文言を直すときは "t" の中を書き換え、これと tools/build_handouts.py を流します。
notes は講師の台本です。スライドでは「N」キーで表示し、各回の資料（handouts/）には載せません。
"""
import glob, html, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_equiv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "slides", "data")
OUT = os.path.join(ROOT, "slides")
E = html.escape


def load(n):
    with open(os.path.join(DATA, "%02d.json" % n), encoding="utf-8") as fh:
        return json.load(fh)


def decks():
    return [load(int(os.path.basename(p)[:2])) for p in sorted(glob.glob(os.path.join(DATA, "*.json")))]


def title_of(d):
    return d["title"].split("_", 1)[1]


def pct(v, total):
    return "%.3f%%" % (v * 100.0 / total)


def shape_html(sh, W, H):
    st = ["left:" + pct(sh["x"], W), "top:" + pct(sh["y"], H), "width:" + pct(sh["w"], W), "height:" + pct(sh["h"], H)]
    cls = ["s"]
    if sh.get("fill"):
        st.append("background:#" + sh["fill"])
    if sh.get("line"):
        c, w = sh["line"]
        st.append("box-shadow:inset 0 0 0 %.3fcqw #%s" % (max(w, 9525) * 100.0 / W, c))
    g = sh.get("geom")
    if g == "oval":
        st.append("border-radius:50%")
    elif g == "rounded_rectangle":
        st.append("border-radius:%.3fcqw" % (min(sh["w"], sh["h"]) * sh.get("adj", 0.1667) * 100.0 / W))
    inner = ""
    if sh.get("paras"):
        pad = sh.get("pad") or [91440, 45720, 91440, 45720]
        pad = [91440 if p is None else p for p in (pad + [None] * 4)[:4]]
        st.append("padding:%s" % " ".join("%.3fcqw" % (p * 100.0 / W) for p in (pad[1], pad[2], pad[3], pad[0])))
        a = sh.get("anchor")
        if a:
            cls.append("a" + a)
        if sh.get("nowrap"):
            cls.append("nw")
        ps = []
        for p in sh["paras"]:
            pst = []
            if p.get("align"):
                pst.append("text-align:" + {"c": "center", "r": "right", "j": "justify"}[p["align"]])
            if isinstance(p.get("ls"), float):
                pst.append("line-height:%.2f" % (p["ls"] * 1.2))
            if p.get("sb"):
                pst.append("margin-top:%.3fcqw" % (p["sb"] * 100.0 / W))
            if p.get("sa"):
                pst.append("margin-bottom:%.3fcqw" % (p["sa"] * 100.0 / W))
            runs = []
            for r in p["runs"]:
                rst = []
                if r.get("sz"):
                    rst.append("font-size:%.3fcqw" % (r["sz"] / 100.0 * 12700 * 100.0 / W))
                if r.get("b"):
                    rst.append("font-weight:700")
                if r.get("i"):
                    rst.append("font-style:italic")
                if r.get("c"):
                    rst.append("color:#" + r["c"])
                t = E(r["t"]).replace("\x0b", "<br>").replace("\n", "<br>")
                rc = ' class="m"' if r.get("mono") else ""
                runs.append('<span%s style="%s">%s</span>' % (rc, ";".join(rst), t))
            ps.append('<p style="%s">%s</p>' % (";".join(pst), "".join(runs) or "&nbsp;"))
        inner = '<div class="tx">%s</div>' % "".join(ps)
    return '<div class="%s" style="%s">%s</div>' % (" ".join(cls), ";".join(st), inner)


def others_slide(n, d):
    """ChatGPT の画面手順のあとに足す「Claude・Geminiでは」の1枚（Web で作るスライド）。"""
    rows = "".join("<tr><th>%s</th><td>%s</td><td>%s</td></tr>" % (E(a), E(b), E(c)) for a, b, c in ai_equiv.ROWS[n])
    body = ('<div class="nat"><p class="k">画面手順　ほかのAI</p><h2>Claude・Gemini では、ここを押します</h2>'
            '<table><thead><tr><th>やること</th><th>Claude</th><th>Gemini</th></tr></thead><tbody>%s</tbody></table>'
            '<p class="ft">%s時点の公式ヘルプで確認。考え方と順番は ChatGPT と同じです。</p>'
            '<p class="foot"><span>第%d回　%s</span><span>ほかのAI</span></p></div>') % (rows, ai_equiv.CHECKED, n, E(title_of(d)))
    notes = ("受講者が Claude か Gemini を使っている場合は、前のスライドの ChatGPT の手順を、この表の場所に読み替えて見せる。"
             "受講者の画面で実際に押してもらい、名前が違ったら『名前は数か月で変わる。やることは同じ』と伝える。")
    return body, notes


def is_step(slide):
    for sh in slide["shapes"]:
        for p in sh.get("paras", []):
            t = "".join(r["t"] for r in p["runs"]).strip()
            if t:
                return t.startswith("画面手順")
    return False


CSS = r"""
:root{color-scheme:dark}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:#000;color:#f5f5f7;
 font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP","Yu Gothic UI","Meiryo",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.bar{position:fixed;left:0;right:0;top:0;height:2.6rem;display:flex;align-items:center;gap:1rem;padding:0 1rem;font-size:.8rem;color:#a1a1a6;z-index:5;background:linear-gradient(#000c,#0000);transition:opacity .3s}
.bar a{color:#a1a1a6;text-decoration:none}.bar a:hover{color:#fff}
.bar .sp{flex:1}.bar>*{white-space:nowrap}.bar .tt{overflow:hidden;text-overflow:ellipsis;min-width:0}
@media(max-width:640px){.bar .tt{display:none}.bar{gap:.5rem}}.bar button{background:#2c2c2e;color:#f5f5f7;border:0;border-radius:99px;padding:.3rem .8rem;font:inherit;cursor:pointer}
.bar button:hover{background:#48484a}
body.idle .bar{opacity:0}
.deck{position:fixed;inset:0;display:grid;place-items:center;padding:2.8rem 1rem 1rem}
.sl{display:none;position:relative;width:min(100%,calc((100vh - 3.8rem) * 16 / 9));aspect-ratio:16/9;background:#F5F5F7;color:#1d1d1f;container-type:inline-size;overflow:hidden;border-radius:.6cqw;box-shadow:0 20px 60px rgba(0,0,0,.6)}
.sl.on{display:block}
.s{position:absolute;display:flex;flex-direction:column}
.s.am{justify-content:center}.s.ab{justify-content:flex-end}
.tx{width:100%;line-height:1.35}
.tx p{margin:0}
.nw .tx{white-space:nowrap}
.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.nat{position:absolute;inset:0;padding:4.6cqw 6.4cqw;display:flex;flex-direction:column}
.nat .k{margin:0;font-size:1.2cqw;font-weight:700;color:#b64400;letter-spacing:.1em}
.nat h2{margin:.6cqw 0 2cqw;font-size:3cqw;line-height:1.3}
.nat table{border-collapse:separate;border-spacing:0;width:100%;font-size:1.25cqw;background:#fff;border-radius:1.2cqw;overflow:hidden;box-shadow:0 .2cqw .8cqw rgba(0,0,0,.06)}
.nat th,.nat td{text-align:left;vertical-align:top;padding:.9cqw 1.2cqw;border-bottom:1px solid #e8e8ed;line-height:1.5}
.nat thead th{background:#0071e3;color:#fff;font-size:1.1cqw}
.nat tbody th{width:22%;white-space:normal}
.nat tr:last-child th,.nat tr:last-child td{border-bottom:0}
.nat .ft{margin:1.4cqw 0 0;font-size:1.05cqw;color:#86868b}
.nat .foot{position:absolute;left:6.4cqw;right:6.4cqw;bottom:1.6cqw;margin:0;display:flex;justify-content:space-between;font-size:1cqw;color:#86868b}
.notes{position:fixed;left:0;right:0;bottom:0;max-height:38vh;overflow:auto;background:#1c1c1ef2;border-top:1px solid #424245;padding:1rem 1.4rem 1.4rem;font-size:1rem;line-height:1.85;display:none;z-index:6;white-space:pre-wrap}
body.shownotes .notes{display:block}
body.shownotes .deck{padding-bottom:calc(38vh + 1rem)}
body.shownotes .sl{width:min(100%,calc((62vh - 4.8rem) * 16 / 9))}
.notes b{display:block;font-size:.75rem;color:#ff9f5a;letter-spacing:.08em;margin-bottom:.3rem;white-space:normal}
.nav{position:fixed;top:2.6rem;bottom:0;width:30%;z-index:3;cursor:pointer}
.nav.l{left:0}.nav.r{right:0}
body.shownotes .nav{bottom:38vh}
.help{position:fixed;inset:0;background:#000d;display:none;place-items:center;z-index:9}
.help.on{display:grid}
.help div{background:#1c1c1e;border-radius:18px;padding:1.6rem 2rem;line-height:2;font-size:.95rem}
.help kbd{display:inline-block;min-width:1.8rem;text-align:center;background:#2c2c2e;border-radius:6px;padding:0 .4rem;margin-right:.6rem;font-family:inherit}
body.grid .deck{position:static;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,22rem),1fr));gap:1rem;padding:3.4rem 1rem 2rem}
body.grid .sl{display:block;width:100%;cursor:pointer;box-shadow:none}
body.grid .sl.on{outline:3px solid #2997ff;outline-offset:3px}
body.grid .nav,body.grid .notes{display:none}
@media print{
 @page{size:landscape;margin:0}
 html,body{background:#fff;height:auto}
 .bar,.nav,.notes,.help{display:none!important}
 .deck{position:static;display:block;padding:0}
 .sl{display:block;width:100%;break-after:page;border-radius:0;box-shadow:none}
}
"""

JS = r"""
(function(){
  var S=[].slice.call(document.querySelectorAll('.sl')), N=document.getElementById('notes'),
      C=document.getElementById('cnt'), i=0, ch=('BroadcastChannel' in window)?new BroadcastChannel('deck-'+document.body.dataset.deck):null;
  function show(k,quiet){
    i=Math.max(0,Math.min(S.length-1,k));
    S.forEach(function(s,j){s.classList.toggle('on',j===i);});
    C.textContent=(i+1)+' / '+S.length;
    N.innerHTML='<b>講師メモ（'+(i+1)+'枚目）</b>'+(S[i].dataset.n?S[i].querySelector('template').innerHTML:'（なし）');
    if(location.hash!=='#'+(i+1)) history.replaceState(null,'','#'+(i+1));
    if(ch&&!quiet) ch.postMessage(i);
    if(document.body.classList.contains('grid')) S[i].scrollIntoView({block:'nearest'});
  }
  if(ch) ch.onmessage=function(e){show(e.data,true);};
  function go(d){show(i+d);}
  document.addEventListener('keydown',function(e){
    if(e.metaKey||e.ctrlKey||e.altKey) return;
    var k=e.key;
    if(k==='ArrowRight'||k==='PageDown'||k===' '||k==='Enter'){e.preventDefault();go(1);}
    else if(k==='ArrowLeft'||k==='PageUp'||k==='Backspace'){e.preventDefault();go(-1);}
    else if(k==='Home'){show(0);} else if(k==='End'){show(S.length-1);}
    else if(k==='n'||k==='N'){document.body.classList.toggle('shownotes');}
    else if(k==='g'||k==='G'){document.body.classList.toggle('grid');show(i);}
    else if(k==='f'||k==='F'){if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen&&document.documentElement.requestFullscreen();}
    else if(k==='p'||k==='P'){window.open(location.pathname+'?presenter#'+(i+1),'presenter','width=1100,height=760');}
    else if(k==='?'){document.getElementById('help').classList.toggle('on');}
    else if(k==='Escape'){document.getElementById('help').classList.remove('on');document.body.classList.remove('grid');}
  });
  document.getElementById('pl').addEventListener('click',function(){go(-1);});
  document.getElementById('pr').addEventListener('click',function(){go(1);});
  S.forEach(function(s,j){s.addEventListener('click',function(){if(document.body.classList.contains('grid')){document.body.classList.remove('grid');show(j);}});});
  document.getElementById('bn').addEventListener('click',function(){document.body.classList.toggle('shownotes');});
  document.getElementById('bg').addEventListener('click',function(){document.body.classList.toggle('grid');show(i);});
  document.getElementById('bh').addEventListener('click',function(){document.getElementById('help').classList.toggle('on');});
  document.getElementById('help').addEventListener('click',function(){this.classList.remove('on');});
  var x0=null;
  document.addEventListener('touchstart',function(e){x0=e.touches[0].clientX;},{passive:true});
  document.addEventListener('touchend',function(e){if(x0===null)return;var dx=e.changedTouches[0].clientX-x0;if(Math.abs(dx)>50)go(dx<0?1:-1);x0=null;},{passive:true});
  var t; function wake(){document.body.classList.remove('idle');clearTimeout(t);t=setTimeout(function(){document.body.classList.add('idle');},2500);}
  document.addEventListener('mousemove',wake); wake();
  if(location.search.indexOf('presenter')>=0) document.body.classList.add('shownotes');
  show((parseInt(location.hash.slice(1),10)||1)-1,true);
  window.addEventListener('hashchange',function(){var k=(parseInt(location.hash.slice(1),10)||1)-1;if(k!==i)show(k);});
})();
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
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22><text y=%2214%22 font-size=%2214%22>🖥️</text></svg>">
<style>{css}</style>
</head>
"""


def deck_html(d):
    n, W, H = d["n"], d["w"], d["h"]
    out = [HEAD.format(desc=E("第%d回 %s の登壇スライド" % (n, title_of(d))),
                       title=E("第%d回 %s｜登壇スライド" % (n, title_of(d))), css=CSS)]
    out.append('<body data-deck="%02d">' % n)
    out.append('<div class="bar"><a href="index.html">← スライド一覧</a><span class="tt">第%d回　%s</span><span class="sp"></span>'
               '<span id="cnt"></span><button id="bn" type="button">講師メモ</button><button id="bg" type="button">一覧</button>'
               '<button id="bh" type="button">?</button></div>' % (n, E(title_of(d))))
    out.append('<main class="deck">')
    slides = list(d["slides"])
    last_step = max([k for k, s in enumerate(slides) if is_step(s)], default=None)
    k = 0
    for j, s in enumerate(slides):
        k += 1
        bg = s.get("bg") or "F5F5F7"
        notes = s.get("notes", "")
        body = "".join(shape_html(sh, W, H) for sh in s["shapes"])
        out.append('<section class="sl" style="background:#%s" aria-label="%d枚目"%s>%s%s</section>' % (
            bg, k, ' data-n="1"' if notes else "", body,
            '<template>%s</template>' % E(notes) if notes else ""))
        if j == last_step and n in ai_equiv.ROWS:
            k += 1
            b, nt = others_slide(n, d)
            out.append('<section class="sl" aria-label="%d枚目" data-n="1">%s<template>%s</template></section>' % (k, b, E(nt)))
    out.append('</main><div class="nav l" id="pl" aria-hidden="true"></div><div class="nav r" id="pr" aria-hidden="true"></div>')
    out.append('<aside class="notes" id="notes" aria-live="polite"></aside>')
    out.append('<div class="help" id="help"><div><kbd>→</kbd>次へ（スペース・クリックでも）<br><kbd>←</kbd>前へ<br>'
               '<kbd>N</kbd>講師メモを出す／消す<br><kbd>P</kbd>発表者用の窓を開く（同じ枚数で動きます）<br>'
               '<kbd>G</kbd>全スライドの一覧<br><kbd>F</kbd>全画面<br>印刷（PDF保存）はブラウザの印刷から。1枚1ページで出ます</div></div>')
    out.append("<script>%s</script></body></html>\n" % JS)
    return "".join(out)


INDEX_CSS = r"""
:root{color-scheme:light dark;--bg:#fff;--alt:#f5f5f7;--ink:#1d1d1f;--sub:#6e6e73;--blue:#0071e3}
@media (prefers-color-scheme:dark){:root{--bg:#000;--alt:#1c1c1e;--ink:#f5f5f7;--sub:#a1a1a6;--blue:#2997ff}}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP","Yu Gothic UI","Meiryo",system-ui,sans-serif;line-height:1.8}
.wrap{max-width:980px;margin:0 auto;padding:1.2rem clamp(1rem,4vw,2rem) 4rem}
.top{display:flex;justify-content:space-between;gap:.6rem;flex-wrap:wrap;font-size:.82rem;color:var(--sub)}
.top a{color:inherit}
h1{font-size:clamp(1.8rem,5vw,2.6rem);margin:2.4rem 0 .4rem;line-height:1.3}
.lead{color:var(--sub);margin:0 0 2rem;max-width:42rem}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,17rem),1fr));gap:1rem}
.c{display:block;background:var(--alt);border-radius:18px;padding:1.1rem 1.2rem;color:var(--ink);text-decoration:none}
.c:hover{outline:2px solid var(--blue)}
.c b{display:block;font-size:.76rem;color:var(--blue);letter-spacing:.06em}
.c span{display:block;font-weight:700;margin-top:.1rem;line-height:1.5}
.c i{display:block;font-style:normal;font-size:.8rem;color:var(--sub);margin-top:.3rem}
.keys{margin-top:2.4rem;background:var(--alt);border-radius:18px;padding:1.2rem 1.4rem;font-size:.9rem}
.keys h2{font-size:1rem;margin:0 0 .4rem}
kbd{display:inline-block;min-width:1.6rem;text-align:center;border:1px solid var(--sub);border-radius:6px;padding:0 .35rem;margin-right:.4rem;font-family:inherit;font-size:.85em}
"""


def index_html(ds):
    out = [HEAD.format(desc="全12回の登壇スライド（Web）。ブラウザでそのまま画面共有できます。", title="登壇スライド　全12回｜AI実装講座", css=INDEX_CSS)]
    out.append('<body><div class="wrap"><div class="top"><span>経営者のためのAI実装講座　登壇スライド</span><a href="../teacher.html">講師用トップへ</a></div>')
    out.append('<h1>登壇スライド　全12回</h1><p class="lead">ブラウザで開いて、そのまま画面共有します。PowerPoint は使いません。'
               'ChatGPT の画面手順のあとに、Claude・Gemini での押す場所を1枚ずつ足しています。受講者に渡すのは<a href="../handouts/index.html">各回の資料</a>のほうです。</p><div class="g">')
    for d in ds:
        n = d["n"]
        extra = 1 if n in ai_equiv.ROWS and any(is_step(s) for s in d["slides"]) else 0
        out.append('<a class="c" href="%02d.html"><b>第%d回</b><span>%s</span><i>%d枚</i></a>' % (n, n, E(title_of(d)), len(d["slides"]) + extra))
    out.append('</div><div class="keys"><h2>操作</h2><kbd>→</kbd>次へ　<kbd>←</kbd>前へ　<kbd>N</kbd>講師メモ　<kbd>P</kbd>発表者用の窓　'
               '<kbd>G</kbd>一覧　<kbd>F</kbd>全画面　<kbd>?</kbd>操作の一覧<br>発表者用の窓（P）は、画面共有していない側の画面に置きます。2つの窓は同じ枚数で動きます。'
               '<br>文言を直すときは <code>slides/data/NN.json</code> を書き換えて、<code>python3 tools/build_slides.py</code> と <code>python3 tools/build_handouts.py</code> を流します。</div>')
    out.append("</div></body></html>\n")
    return "".join(out)


def main():
    ds = decks()
    for d in ds:
        p = os.path.join(OUT, "%02d.html" % d["n"])
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(deck_html(d))
        print(os.path.relpath(p, ROOT), len(d["slides"]))
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(index_html(ds))
    print("slides/index.html")


if __name__ == "__main__":
    main()
