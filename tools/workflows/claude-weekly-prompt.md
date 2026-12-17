founders-ai-program の「改修の記録」ページを、前回の記録以降の変更で更新してください。

1. src/changes_body.html にある一番新しい記録の日付を調べる。ファイルが無ければ「30 days ago」を起点にする。
2. python3 tools/change_summary.py --since "<起点の日付>" を実行し、出てきた下書きと git log・差分を読む。
3. 変更ごとに次の3点を、合わせて3行以内の日本語で書く。
   ・何が変わったか（ページ名や資料名で書く。ファイル名だけにしない）
   ・誰に関係するか（講師／受講者／提案先）
   ・講師が次にやること（無ければ「なし」）
   受講者や会社の名前、その人だけの事情、日付つきの個人の予定は書かない。
4. src/changes_body.html の一番上に今回分を足す。ファイルが無ければ、src/forms_body.html と同じ見た目で作り、build.py の PAGES と EMOJI に「改修の記録」（changes.html）として足す。
5. python3 build.py → python3 tools/site_check.py → python3 privacy_check.py の順に実行する。privacy_check.py が前回までに無かった検出を出したら、記録には書かずに作業を止め、検出の内容を報告する。
6. GitHub Actions の「サイトの自動点検」の直近の結果を確かめ、失敗があれば今回分の冒頭に「点検で失敗あり：〇〇」と書く。確かめられなければ「点検結果：未確認」と書く。
7. claude/ で始まるブランチにコミットし、下書きのプルリクエストを作る。main へ直接 push しない。マージしない。
8. 期間内に変更が無ければ、ファイルを変えずに「変更なし」とだけ報告して終える。
