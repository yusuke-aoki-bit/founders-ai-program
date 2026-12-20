# -*- coding: utf-8 -*-
"""各回の画面手順（ChatGPTの例）を、Claude・Gemini ではどこでやるか。

tools/build_handouts.py が読み、各回の資料に「Claude・Geminiでは」の節を足す。
画面の名前は数か月で変わります。CHECKED の日付から3か月たったら、SOURCES の公式ページで見直してください。
"""

CHECKED = "2026年12月20日"

# 回の題に ChatGPT が入っているものは、ここで言い換える（PowerPoint のファイル名・題は講師用に残す）
TITLE_FIX = {2: "今のAIの使い方を作り直す"}

# (やること, Claude, Gemini)
ROWS = {
    1: [
        ("プランを確かめる", "左下の名前 →「設定」→ プラン名を見る", "右上のアカウント画像 → 契約中の Google AI のプランを見る"),
        ("入力内容を学習に使わせない", "「設定」→「プライバシー」→ モデル改善への協力（英語表示：Help improve our AI models）をオフ（Free・Pro・Max）", "「Gemini のアクティビティ（履歴）」を開き、学習への利用（チャットの内容）をオフ。オフでも約2か月は保存され、人の確認が入ることがあります"),
    ],
    2: [
        ("全部の会話に効く前提（カスタム指示）", "左下の名前 →「設定」→「Your Claude」の「指示」欄に書く", "「設定」→「Personal Intelligence」→「Instructions for Gemini」→「追加」"),
        ("業務ごとの箱（プロジェクト）", "サイドバーの「プロジェクト」→ 新規作成。無料でも5つまで", "スキル（2026年10月から。旧 Gem）を作る。チャットで「@」か「/」で呼ぶ"),
        ("業務だけの前提と資料", "プロジェクトの「指示」と「ファイル」に入れる", "スキルの指示と、知識ファイルに入れる"),
        ("Gmail・カレンダーをつなぐ", "入力欄の「＋」→「コネクタ」で Gmail・Google カレンダーをオン", "Google Workspace（Gmail・カレンダー・ドライブ）をアプリとして接続"),
        ("毎朝のまとめを予約する", "「定期タスク」（有料プラン）。チャットで内容と時刻を伝えて「スケジュール」を押す", "「スケジュール」。時刻と頻度を書いて送る（同時に10件まで）"),
    ],
    3: [
        ("過去の文書を渡して文体を合わせる", "入力欄の「＋」から3本添付して、同じ文面で頼む", "入力欄の「ファイルを追加」から3本添付して、同じ文面で頼む"),
        ("テンプレートとして残す", "プロジェクトのファイルに「頼み方集」を置く", "スキルの指示か知識ファイルに入れる"),
        ("社員の方に渡す", "プロジェクトの「共有」（Team・Enterprise。閲覧のみ／編集可）", "スキルの共有（順次。Workspace Studio では11月から写しを共有できる）"),
    ],
    4: [
        ("表を添付して分析する", "「＋」から .xlsx・CSV を添付。「ファイルの作成と編集」（設定 → 機能）がオンなら、計算・グラフ・Excel の作成まで", "「ファイルを追加」から添付（1回10件・1件100MBまで）。グラフは「編集」で種類やラベルを直せる"),
        ("考える力を上げる", "入力欄のモデル選びで、考える時間を長くする設定を選ぶ", "入力欄のモデル選びで、深く考えるモデルを選ぶ"),
        ("検算する", "同じ。出た合計を Excel の SUM と突き合わせる", "同じ。出た合計を Excel の SUM と突き合わせる"),
    ],
    5: [
        ("専用AIを作る", "プロジェクトを作り、名前を「役割」にする", "スキルを作り、名前を「役割」にする"),
        ("核心の3行を書く", "プロジェクトの「指示」に入れる", "スキルの指示に入れる"),
        ("資料を3本だけ載せる", "プロジェクトの「ファイル」に入れる（Google ドライブからも追加可）", "スキルの知識ファイルに入れる"),
        ("ほかの会話の記憶を混ぜない", "プロジェクトの中のチャットだけを使う", "スキルを呼んだ新しいチャットで試す"),
    ],
    6: [
        ("その場でお一人に使っていただく", "プロジェクト名の右「共有」→ メールアドレス →「閲覧のみ」（Team・Enterprise）", "スキルを共有する。共有がまだ使えないときは、講師の画面で一緒に操作します"),
    ],
    7: [
        ("時刻で動くタスク", "「定期タスク」：毎時・毎日・平日・毎週から選ぶ。パソコンを閉じていても動く", "「スケジュール」：同時に10件まで。急に変わる数字（株価など）には向かない"),
        ("メールなどをきっかけに動かす", "Cowork（有料プラン）でコネクタを使うタスクとして頼む", "「Task」（個人アカウントのみ・18歳以上）で、時刻や出来事をきっかけにする"),
        ("送信などの前に確認を入れる", "コネクタの道具ごとに「常に確認（Always ask）」を選ぶ。送信・共有・移動・削除の前は確認が出る", "送信・削除・購入・フォーム送信の前は、Gemini が確認を求める"),
        ("止め方・直し方", "サイドバーの「定期タスク」から編集・一時停止・削除", "サイドバーの「スケジュール」から編集・一時停止・削除"),
    ],
    8: [
        ("資料束を入れる", "プロジェクトの「ファイル」に最新版だけを入れる。量が多いと自動で検索方式に切り替わる", "スキルの知識ファイルか、NotebookLM のノートブックを使う"),
        ("Google ドライブの資料を使う", "「＋」→「Google ドライブから追加」", "「ファイルを追加」→「ドライブから追加」。常に最新版を読む"),
        ("10問テスト", "同じ。○・△・× を表に付ける", "同じ。○・△・× を表に付ける"),
    ],
    9: [
        ("多工程を任せる", "入力欄で「Cowork」を選び、設計書の工程1〜3を貼る（有料プラン）", "入力欄の下の「Task」を押し、工程1〜3を貼る（個人アカウントのみ）"),
        ("途中の承認で止める", "承認のモードを「手動」にすると、操作ごとに許可を求める", "送信・削除・購入などの前に、必ず確認で止まる"),
        ("調べものを任せる", "「リサーチ」を使い、何を・誰向けに・どんな形でを書く", "「Deep Research」を使い、出てきた調査計画を直してから進める"),
    ],
    10: [
        ("条件をそろえて流す", "同じプロジェクト・同じモデルで、正解セット10件を流す", "同じスキル・同じモデルで、正解セット10件を流す"),
    ],
    11: [
        ("法人プランで管理する", "Team・Enterprise：組織の設定で、コネクタや機能をオン・オフする。法人向けの規約が別にある", "Google Workspace のプラン：管理コンソールで Gemini を管理する"),
        ("Google Workspace 側で許可する", "管理コンソール → セキュリティ → アクセスとデータ管理 → APIの制御 →「Claude」を信頼済みにする（反映まで約15分）", "管理コンソール → AI とエージェント → 設定 → Gemini アプリ →「Workspace アプリ」をオン（反映まで最大24時間）"),
    ],
}

SOURCES = [
    ("Claude ヘルプ：パーソナライズ（指示・プロジェクト）", "https://support.claude.com/en/articles/10185728-understanding-claude-s-personalization-features"),
    ("Claude ヘルプ：プロジェクトの共有", "https://support.claude.com/en/articles/9519177-how-can-i-share-a-project"),
    ("Claude ヘルプ：Google Workspace コネクタ", "https://support.claude.com/en/articles/10166901-use-google-workspace-connectors"),
    ("Claude ヘルプ：ファイルの作成と編集", "https://support.claude.com/en/articles/12111783-create-and-edit-files-with-claude"),
    ("Claude ヘルプ：Cowork を始める", "https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork"),
    ("Claude ヘルプ：定期タスク", "https://support.claude.com/en/articles/13854387-schedule-recurring-tasks-in-claude-cowork"),
    ("Claude プライバシー：モデル改善の設定", "https://privacy.claude.com/en/articles/12109829-how-do-i-change-my-model-improvement-privacy-settings"),
    ("Gemini ヘルプ：Instructions for Gemini", "https://support.google.com/gemini?p=pn_saved_info"),
    ("Gemini ヘルプ：スケジュール", "https://support.google.com/gemini/answer/16316416"),
    ("Gemini ヘルプ：Task（多工程）", "https://support.google.com/gemini/answer/16596215"),
    ("Gemini ヘルプ：ファイルのアップロードと分析", "https://support.google.com/gemini/answer/14903178"),
    ("Gemini ヘルプ：Gem（スキルへ移行中）", "https://support.google.com/gemini/answer/15146780"),
    ("Google Workspace：Gem からスキルへの移行", "https://knowledge.workspace.google.com/p/gems-migration"),
    ("Gemini ヘルプ：プライバシー（履歴と学習）", "https://support.google.com/gemini/answer/13594961"),
    ("Google Workspace 管理者ヘルプ：Gemini アプリの Workspace アプリ", "https://knowledge.workspace.google.com/admin/gemini/turn-google-apps-in-gemini-on-or-off"),
]

# 受講者向けトップに載せる対応表（やること, ChatGPT, Claude, Gemini）
OVERVIEW = [
    ("全部の会話に効く前提", "カスタム指示", "設定の「指示」", "Instructions for Gemini"),
    ("業務ごとの箱・専用AI", "プロジェクト", "プロジェクト", "スキル（旧 Gem）"),
    ("表の分析・グラフ", "ファイル添付", "ファイル添付（ファイルの作成と編集）", "ファイル添付"),
    ("Gmail・カレンダー・ドライブ", "プラグイン", "コネクタ", "Workspace アプリの接続"),
    ("決まった時刻に動かす", "スケジュール済みタスク", "定期タスク（有料）", "スケジュール"),
    ("多工程をまとめて任せる", "ChatGPT Work", "Cowork（有料）", "Task（個人アカウント）"),
    ("社員と共有する", "プロジェクトの共有", "プロジェクトの共有（Team・Enterprise）", "スキルの共有（順次）"),
]
