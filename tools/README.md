# 講座サイトの自動点検と改修まとめ（講師用の設置手順）

`automation.html` は受講者向けの解説（版の管理・言語の特徴・自動点検）に書き直しました。このサイト自体に仕組みを置くための講師用の手順は、ここにまとめています。

## 全体の流れ

1. **改修**：`src/` を直し、`python3 build.py` で全ページを作り直してから push する。
2. **自動点検**：GitHub Actions が push・プルリクエストごとに確認する。週1回は外部リンクも見る。
3. **まとめ**：毎週月曜に Claude の予定タスクが変更を読み、「改修の記録」を書いて下書きのプルリクエストを作る。
4. **確認**：点検が緑で、文面に個人の情報が無ければ人がマージする。GitHub Pages に反映される。

## 何を、何で、いつ確かめるか

| 確かめること | 道具 | いつ |
|---|---|---|
| 原稿とHTMLのずれ（HTMLの直接編集、`build.py` のかけ忘れ） | `build.py` を実行して `git diff` が空か | 毎回 |
| 個人や会社を特定できる情報 | `privacy_check.py`（受講者名はシークレットから渡す） | 毎回 |
| サイト内リンクと配布物のリンク切れ | `tools/site_check.py` | 毎回 |
| 外部サイトのリンク切れ | `tools/site_check.py --external` | 毎週 |
| 表示（スクリプトエラー、読み込めない画像やCSS、スマホ幅の横はみ出し、画面写真） | `tools/view_check.py` | 毎回 |
| 改修の下書き（変更の一覧を場所別に） | `tools/change_summary.py` | 毎回（実行画面に表示） |
| 改修の記録（読める文章のまとめ） | Claude の予定タスク | 毎週 |

## 手順

### 1. 手元で一度、全部通す

```
python3 build.py
git diff --stat            # 何も出なければ、原稿とHTMLは揃っている
python3 privacy_check.py
python3 tools/site_check.py
pip install playwright && python3 -m playwright install chromium
python3 tools/view_check.py   # 画面写真は shots/ に出る（Git には入れない）
python3 tools/change_summary.py --since "30 days ago"
```

表示の点検は全ページをパソコン幅（1150px）とスマホ幅（390px）で開く。手元に Chrome があれば `CHROME_PATH` にその場所を入れると、Chromium をダウンロードせずに動く。

### 2. 個人情報の点検が「緑」になることを確かめる

- 見つかったものが**載せてよいもの**なら、`privacy_check.py` の `ALLOW` に足す。
- **載せたくないもの**なら、原稿（`src/`）から外して `build.py` をかけ直す。

どちらにするかは人が決める。点検を通すためだけに許可リストへ足さない。ページから外しても Git の過去の記録には残る。

### 3. 点検の設定ファイルを置く

2026年12月19日に `.github/workflows/site-check.yml` へ置いた（この時点から動いている）。`tools/workflows/site-check.yml` はサイトから見せる写しで、直すときは2つとも同じ中身にする（違うと点検の手順1で失敗する）。止めるときは Actions タブでこのワークフローを開き「Disable workflow」。

- `push`（main）と `pull_request`：改修のたびに点検
- `schedule`：毎週月曜 9:17（日本時間）。cron は UTC で `17 0 * * 1`
- `workflow_dispatch`：Actions タブから手で動かすボタン

### 4. （任意）受講者名の一覧をシークレットに入れる

Settings → Secrets and variables → Actions → New repository secret で、名前 `PRIVACY_WORDS`、値は1行に1語。ワークフローが実行のたびに `.privacy_words.txt` に書き出して使う。名前を書くのはここだけ（リポジトリのファイル、プルリクエスト、Claude へのプロンプトには書かない）。

### 5. 結果を見る

Actions タブで実行を開くと、失敗した項目とその一覧が出る。Summary に改修の下書き、Artifacts に画面写真（shots、14日保存）が付く。赤のままマージしない。

### 6. Claude の予定タスクで「改修の記録」を作る

https://claude.ai/code/routines の New から作る（Claude Code で `/schedule` でも可）。

1. 名前：改修の記録（毎週）
2. プロンプト：`tools/workflows/claude-weekly-prompt.md` をそのまま貼る
3. トリガー：Schedule で毎週月曜 9:37（Actions の点検の後。正時は外す）
4. リポジトリ：`founders-ai-program`
5. 環境：Default のまま
6. コネクタ：全部外す

作ったら Run now で一度動かし、下書きのプルリクエストができることを確かめる。マージのたびに動かしたいときは、GitHub トリガーでプルリクエストの `closed`（マージ済み＝true）を足す。

### 7. マージの前に見る3点

1. 点検が緑か
2. 「改修の記録」に名前・社名・その人だけの事情が無いか
3. 「講師が次にやること」が本当にやることになっているか（料金や制度の数字が変わったなら出典を確かめ直す）

## 知っておくこと

| こと | 中身 |
|---|---|
| 費用（GitHub Actions） | 公開リポジトリで標準の実行環境を使う限り無料 |
| 費用（Claude 予定タスク） | 契約プランの使用量を消費する。リサーチプレビューで、動きや制限が変わることがある |
| 毎週の点検が止まる | 公開リポジトリで60日間活動が無いと `schedule` は自動で無効になる。Actions タブで有効に戻す |
| 時刻がずれる | `schedule` は混雑時に遅れる。最短5分、動くのは既定のブランチだけ。Claude の予定タスクは最短1時間ごと |
| GitHub の接続が切れたら | Claude の予定タスクは実行を飛ばし、72時間でオフになる。再接続後に自分でオンに戻す |
| Claude が勝手に公開しない理由 | `claude/` で始まるブランチに push し、下書きのプルリクエストで止めるよう指示している。必要ならブランチ保護で main への直接 push を禁止する |
| 外部リンクの「要目視」 | 401・403・429 などは失敗にせず「要目視」と出す。週1回、手で開く |

出典（2026年12月17日に確認）：
- GitHub Docs「Events that trigger workflows」 https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- GitHub Docs「Billing and usage」 https://docs.github.com/en/actions/concepts/billing-and-usage
- Claude Code Docs「スケジュールタスクで作業を自動化する」 https://code.claude.com/docs/ja/routines
