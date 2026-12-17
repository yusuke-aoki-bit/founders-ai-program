# -*- coding: utf-8 -*-
"""改修内容の下書きを Markdown で出す（git の記録から機械的に作る）。

使い方（リポジトリの一番上で）:
    python3 tools/change_summary.py                     # 直近7日
    python3 tools/change_summary.py --since "30 days ago"
    python3 tools/change_summary.py --range abc123..def456

出力は標準出力。GitHub Actions では $GITHUB_STEP_SUMMARY に足すと、実行結果の画面に表で出る。
"""
import subprocess, sys
from collections import OrderedDict

# どの場所の変更か（上から順に当てはめる）
AREAS = OrderedDict([
    ("ページの原稿", ("src/",)),
    ("配布物", ("docs/", "slides/", "handouts/", "templates/", "samples/", "demo/", "legal/")),
    ("フォーム・見た目", ("assets/",)),
    ("仕組み（ビルド・点検）", ("build.py", "privacy_check.py", "check.py", "tools/", ".github/")),
    ("生成されたページ", (".html",)),
])

def git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=false"] + list(args),
                          capture_output=True, text=True, check=True).stdout

def area(path):
    for name, keys in AREAS.items():
        for k in keys:
            if path.startswith(k) or (k.startswith(".") and path.endswith(k) and "/" not in path):
                return name
    return "その他"

def main():
    a = sys.argv[1:]
    if "--range" in a:
        rng = [a[a.index("--range") + 1]]
        label = rng[0]
    else:
        since = a[a.index("--since") + 1] if "--since" in a else "7 days ago"
        rng = ["--since", since]
        label = since
    log = git("log", "--no-merges", "--date=short", "--pretty=format:%x1e%h\t%ad\t%s", "--name-status", *rng)
    commits = [c for c in log.split("\x1e") if c.strip()]
    print("## 改修の下書き（%s）\n" % label)
    if not commits:
        print("この期間の変更はありません。")
        return
    files = OrderedDict()
    print("| 日付 | 内容 | コミット |\n|---|---|---|")
    for c in commits:
        lines = c.strip().splitlines()
        h, d, s = lines[0].split("\t", 2)
        print("| %s | %s | `%s` |" % (d, s.replace("|", "／"), h))
        for ln in lines[1:]:
            parts = ln.split("\t")
            if len(parts) >= 2:
                files[parts[-1]] = parts[0][0]
    mark = {"A": "追加", "M": "変更", "D": "削除", "R": "名前変更"}
    groups = OrderedDict()
    for f, st in files.items():
        groups.setdefault(area(f), []).append("%s（%s）" % (f, mark.get(st, st)))
    print("\n### 変わった場所\n")
    for name, fs in groups.items():
        print("- **%s** %d件：%s" % (name, len(fs), "、".join(fs[:12]) + (" ほか" if len(fs) > 12 else "")))

if __name__ == "__main__":
    main()
