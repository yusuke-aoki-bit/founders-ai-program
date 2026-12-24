# -*- coding: utf-8 -*-
import re, os, io

PAGES = [
    ("index.html",        "受講者向けトップ",  "src/home_body.html",
     "経営者のためのAI実装講座（1対1・全12回）。受講のご案内、12回の内容と各回の資料、AIの仕組みを図で掴むガイド、用語、よくあるご質問を1ページに。"),
    ("teacher.html",      "講師用トップ", "src/teacher_body.html",
     "講師用。制作物インデックス、どの資料をいつ使うか、設計判断の理由、次にやること。"),
    ("deliverables.html", "成果物イメージ", "src/deliverables_body.html",
     "1対1版（全12回・24時間）で受講者が持ち帰る成果物7点の完成イメージ。"),
    ("roadmap.html",      "学習ロードマップ", "src/roadmap_body.html",
     "AI講師が受講者の一歩先を歩き続けるための学習計画。進捗はブラウザに保存されます。"),
    ("forms.html",        "フォーム設置手順", "src/forms_body.html",
     "Apps Scriptで診断フォーム3つと自動採点シートを10分で立ち上げる手順。"),
    ("slides.html",       "登壇資料", "src/slides_body.html",
     "全12回の画面共有用スライド（各回12〜20枚・PPTX）と、読むだけで分かる各回の資料（Webページ）。"),
    ("models.html",       "モデルと用語", "src/models_body.html",
     "主要生成AIモデルの知能スコア・API単価・月額プラン・コスト試算と、用途別の使い分け、用語集。2026年9月版。"),
    ("plan.html",         "受講者資料の見本", "src/plan_body.html",
     "受講者向け資料の汎用見本。振り返りの観点、実習の進め方、12回の標準計画、現在地のものさし、よくある質問。"),
    ("agent.html",        "エージェント設計", "src/agent_body.html",
     "オーケストレーション・ガードレール・エージェント設計を、図の上で動かして決める設計ボードと120分の実習例。"),
    ("automation.html",   "バージョン・課題管理と言語", "src/automation_body.html",
     "AIに作らせたものを壊さずに育てるために。バージョン管理の基本、課題管理とのつなぎ方（SVNとRedmine）、言語ごとの特徴と動く場所、自動点検、AIへの頼み方。"),
]

# 新しいデザイン（assets/site.css）で書いたページ。ほかは assets/theme.css で色と文字を揃える
NEW_DESIGN = {"index.html", "teacher.html"}

# 受講者向けの1ページ（index.html）には講師用ナビを出さない。メニューはページ内移動だけ
NO_NAV = {"index.html"}
# 講師用ナビには載せるが、ページ自体にはナビを出さない受講者向けページ
LEARNER_LISTED = {"index.html"}

NAV_ITEMS = [(f, label) for f, label, _, _ in PAGES if f not in NO_NAV or f in LEARNER_LISTED]
# 講師用ナビは「講師用トップ」を先頭に
NAV_ITEMS.sort(key=lambda x: x[0] != "teacher.html")

# 1ページにまとめた旧ページ。古いリンクが切れないよう、移動先へ転送するだけのページを置く
MOVED = {"student.html": ("受講のご案内", "#guide"), "ai-map.html": ("図解 AIの全体像", "#ai")}

def nav(current):
    if current in NO_NAV:
        return ""
    links = []
    for f, label in NAV_ITEMS:
        cur = ' aria-current="page"' if f == current else ''
        links.append('<a href="%s"%s>%s</a>' % (f, cur, label))
    return ('<nav class="sitenav"><div class="sitenav-in">'
            '<a class="brand" href="teacher.html">AI実装講座 講師用</a>'
            '<span class="links">%s</span></div></nav>' % "".join(links))

TPL = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="googlebot" content="noindex,nofollow">
<meta name="description" content="{desc}">
<title>{title}</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22><text y=%2214%22 font-size=%2214%22>{emoji}</text></svg>">
<link rel="stylesheet" href="assets/site.css">
<link rel="stylesheet" href="assets/nav.css">
{theme}
<style>:root{{color-scheme:light dark}}body{{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#faf9f5;color:#141413}}img{{max-width:100%}}[hidden]{{display:none!important}}</style>
</head>
<body class="{bodycls}">
{nav}
{body}
</body>
</html>
"""

EMOJI = {"index.html":"📘","teacher.html":"🗂️","deliverables.html":"📐","roadmap.html":"🧭","forms.html":"📋","slides.html":"🖥️","models.html":"🧮","plan.html":"💬","agent.html":"🧩","automation.html":"🔁"}

for out, label, src, desc in PAGES:
    raw = io.open(src, encoding="utf-8").read()
    m = re.search(r"<title>(.*?)</title>\s*", raw, re.S)
    title = m.group(1).strip() if m else label
    body = raw[:m.start()] + raw[m.end():] if m else raw
    html = TPL.format(title=title + "｜AI実装講座", desc=desc, nav=nav(out),
                      body=body.strip(), emoji=EMOJI[out],
                      bodycls=("x" if out in NEW_DESIGN else "lg"),
                      theme=("" if out in NEW_DESIGN else '<link rel="stylesheet" href="assets/theme.css">\n<script src="assets/theme.js" defer></script>'))
    io.open(out, "w", encoding="utf-8").write(html)
    print(out, len(html))

REDIRECT = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta http-equiv="refresh" content="0; url=index.html{anchor}">
<title>{label}｜AI実装講座</title>
<script>location.replace("index.html"+(location.hash||"{anchor}"));</script>
</head>
<body>
<p>「{label}」は1ページにまとめました。<a href="index.html{anchor}">こちら</a>へ移動します。</p>
</body>
</html>
"""
for out, (label, anchor) in MOVED.items():
    io.open(out, "w", encoding="utf-8").write(REDIRECT.format(label=label, anchor=anchor))
    print(out, "→ index.html" + anchor)

io.open("robots.txt","w",encoding="utf-8").write("User-agent: *\nDisallow: /\n")
io.open(".nojekyll","w",encoding="utf-8").write("")
print("robots.txt / .nojekyll")
