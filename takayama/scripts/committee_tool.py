#!/usr/bin/env python3
"""
委員会の質疑（論点と、質疑・答弁）の下書きを作るための道具（標準ライブラリだけ）。

使い方（リポジトリ直下で）:
    python takayama/scripts/committee_tool.py show 議第19号 [--session reiwa8-03-teireikai]
        → 論点整理の日の委員長の言葉と、審査の日のその議案（一括審査ならそのまとまり）の範囲の発言
          （行番号・記号・見出し・全文）を出す。会期を指さなければ全部の会期の表から探す
          （同じ番号が2つ以上の会期にあれば --session が要る）
    python takayama/scripts/committee_tool.py check takayama/committee/drafts/reiwa8-03-teireikai/soumu-kankyou/議第19号.json
        → 下書きを決まりに照らして確かめる（違反があれば終了コード 1）。論点ごとの質疑の数と尋ねた委員も出す
    python takayama/scripts/committee_tool.py check-bill 議第28号 [--session reiwa8-03-teireikai]
        → 区切りを持つ議案（3月の議第28号）のフォルダ全体を確かめる（下の「議案全体の確かめ」）。区切りごとの数の一覧も出す
    python takayama/scripts/committee_tool.py merge --session reiwa8-03-teireikai [--out <ファイル>]
        → takayama/committee/drafts/<会期>/ の下の下書きをすべて check し、1つでも通らなければ止まる。
          通れば takayama/committee/<会期>.committee.json（--out があればそのファイル）にまとめる
          （下書きの中身はそのまま。やり取りの about_bills は、札のあるものだけ {bills, clue} の形で運び、札の無いものは項目を落とす。
          並びは委員会の表の順・最初の議案番号の順）

委員会の記録は takayama/sources/iinkai/、切り分けた結果は takayama/sources/iinkai/split/（split_iinkai.py）。
委員会ごとのファイルと、議案（一括審査はまとまり）ごとの範囲・論点・委員長の言葉の行は、下の会期ごとの表（SESSIONS）に持つ。
いまは令和8年第2回定例会（3月、reiwa8-03-teireikai）、第4回定例会（6月、reiwa8-06-teireikai）、
第5回定例会（9月、reiwa8-09-teireikai。産業建設委員会だけ）、
令和7年第1回定例会（3月、reiwa7-03-teireikai。総務環境・福祉文教・産業建設委員会と、特別委員会2つ（駅西 ekinishi・自総 jichi-sougou））、
令和7年第4回定例会（6月、reiwa7-06-teireikai。総務環境・産業建設・予算決算特別委員会。表と論点は Claude Code が記録から作った）。
令和7年第5回定例会（9月、reiwa7-09-teireikai。総務環境・福祉文教・産業建設・予算決算特別委員会の9月22日。表と論点は Claude Code が記録から作った）。
令和7年第6回定例会（12月、reiwa7-12-teireikai。総務環境・福祉文教・産業建設・予算決算特別委員会。表と論点は Claude Code が記録から作った）。
令和6年第5回定例会（12月、reiwa6-12-teireikai。2026-12-16。いまは産業建設委員会の議第100号（連合審査会の形）だけ。ほかはあとで足す）。
令和6年第3回定例会（6月、reiwa6-06-teireikai。2026-12-17。総務環境・福祉文教・予算決算特別委員会の12件。表と論点は Claude Code が記録から作った）。
令和6年第1回定例会（3月、reiwa6-03-teireikai。2026-12-17。総務環境・福祉文教・産業建設・予算決算特別委員会の46件。表と論点は Claude Code が記録から作った）。
令和5年第5回定例会（12月、reiwa5-12-teireikai。2026-12-18。総務環境・福祉文教・産業建設・予算決算特別委員会の21のまとまり・69件。表と論点は Claude Code が記録から作った）。
令和5年第4回定例会（9月、reiwa5-09-teireikai。2026-12-18。総務環境・福祉文教・産業建設・予算決算特別委員会の21のまとまり・25件。認第1号は区切り12。表と論点は Claude Code が記録から作った）。
令和5年第3回定例会（6月、reiwa5-06-teireikai。2026-12-18。総務環境・福祉文教・産業建設・予算決算特別委員会の8件（議第54〜60・80号）。福祉文教の請願第1号は、下の「請願の審査の形」で足した。表と論点は Claude Code が記録から作った）。
check は、下書きの置き場所 takayama/committee/drafts/<会期>/<委員会>/ から会期と委員会を決める。
下書きは、まとまりごとに1つ。ファイル名は議案番号を「・」でつないだもの（「議第17号・議第18号.json」）。
令和5年12月（reiwa5-12-teireikai）からの会期は、番号が続いていて3件以上のまとまりだけ、始めと終わりを「〜」でつなぐ（「議第136号〜議第162号.json」。
2026-12-18 追加。パスの長さのため）。続いていないまとまり・2件のまとまりは「・」のまま。前からの会期（JOINED_NAME_SESSIONS）の名前は変えない。
まとまりの番号は下書きの bill_numbers が正で、show・check-bill の議案の指し方は「・」の形・「〜」の形・まとまりの1つの番号のどれでもよい（file_key）。
論点は、論点整理の日の委員長のまとめを「、」の切れ目で分けたもの（チャットの側で決めた分け方。文字は変えない）。
論点が出なかった議案は、論点の表が空（下書きの points も空、やり取りの points もすべて空）。

check が確かめること:
- bill_numbers が表と同じ（空は誤り）。ファイル名が file_key（上の決まり。前からの会期は bill_numbers を「・」でつないだもの）。置き場所が委員会のフォルダ
- question_lines は ◆ の開始行（副委員長の ○ も可。数の照合は ◆ だけ）、answers の lines は ◎ の開始行で、議案の範囲の中にある。questioner・role が見出しと一致する
  （表の議案の chair_question_lines にある行だけは、委員長の ○ の問いとして question_lines に置ける。2026-12-18、令和5年6月の議第55号 262行。
  その行はやり取りの問いか unmatched にちょうど1回入り、chair には入れない。表に無い委員長の ○ は前のとおり問いにできない）
  merge は、その行を問いに持つやり取りに chair_question: true の印を付けて運ぶ（令和5年 第11段階 F。変換はこの印のあるやり取りだけ
  尋ねた人の肩書「委員長」を通す。印は review に入れない）
- 範囲の ◆ がすべて exchanges・unmatched・委員間討議の statements のどれかにちょうど1回、
  ◎ がすべて explanation か answers にちょうど1回。委員間討議の所の ◆ は statements だけに入る
- 要約（問い・答弁・委員間討議の発言）の「数字とその直後の2文字」が、もとの発言の原文にある。要約の中の「」の中も原文にある
- 要約に氏名が無い（出席者の一覧の氏名、「氏＋役職」「氏＋委員」の形）
- 文の数（問いは1〜2文、答弁は1〜4文、委員間討議の発言は1〜3文）。「」の中の「。」は数えない。全体が「…。」のときは1文
- 委員長の言葉（ronten.honkaigi_shitsugi・ronten.sources・shinsa.discussion の quotes と closing・shinsa.results）の
  行が表と同じで、text がその行と一字も同じ（行の頭の「記号＋見出し＋全角の空白」と、行の頭と終わりの全角の空白を
  除いた部分と比べる）。ただし honkaigi_shitsugi は、行の中の1文でもよい（文がその行にそのままあり、行の頭か「。」の
  すぐあとから「。」まで。2026-12-11 追加。令和7年3月の福祉文教は「本案は、…ものであります。本会議における質疑は
  ありませんでした。」の2つ目の文）。表の honkaigi_line が None の議案（本会議の質疑の言葉が記録に無い。令和7年3月の
  福祉文教 議第12号）は honkaigi_shitsugi が null
- 論点の text が表の文字と同じで、sources のどれかの text にそのまま入っている
- 採決のあとの理事者の発言（shinsa.after、[{lines, role, summary}]。2026-12-11 追加。令和7年3月の産業建設 議第32〜34号の
  376行）：lines が、議案の範囲の終わりより後で、同じ委員会の次の議案の範囲の始まりより前の ◎ の開始行で、表の after_lines と
  同じ。role が見出しと同じ。要約は答弁と同じ確かめ（1〜4文、数字、氏名）。exchanges・unmatched に同じ行を入れない。
  項目が無ければ空と読む
- points の番号がその議案の論点にある。point_clue・untouched・question_quote の「」の中が、指した行にそのままある
- 論点の related（論点に関わる発言。質疑が0の論点だけ）：quote が line の行にそのままある、speaker がその行を含む発言の
  見出しと一致する（委員は氏名、理事者は役職）、line が議案の範囲の中にある。質疑がある論点の related は空。
  委員の問いそのものは入れない（同じ発言の中の、委員が述べた見方は入れてよい。check では見分けない）
- untouched の kind は「はい・いいえ」だけ（数字・時期・理由を尋ねた問いは入れない）。answered は必ず入れる（null・空は不可）
- 質疑が0問の議案（委員の ◆ が範囲に1つも無い。6月の産業建設 議第45号）：exchanges は空の配列、shinsa.no_question に
  「質疑はないようですので…質疑を終わります」の委員長の言葉（{line, text}）。line が表の no_question_line で、text が
  その行と一字も同じ。範囲に ◆（と副委員長の ○ の質疑）が無いこと。exchanges があるのに no_question が入っていれば誤り
  （質疑がある議案は null。3月の下書きには項目が無く、無いときは null と同じ）
- 議案の論点整理の日が委員会のものと違うとき（表の議案の ronten。令和7年6月の議第70号）は、その日の記録で ronten を確かめる。
  一括審査で論点整理の回が2つあるとき（表の議案の ronten_more。令和7年6月の議第63・68・69号）は、ronten.more に、もう1つの回の
  date・file・bill_numbers・point_nos（表と同じ）・honkaigi_shitsugi・sources（その回の記録の行と一字も同じ）を持ち、
  point_nos の論点の text は、その回の sources にあること。表に ronten_more が無い議案は ronten.more を持たない
- 論点整理の回が無い委員会（表で "ronten": None。予算決算特別委員会と、論点整理の回の記録が手元に無い委員会（令和7年3月の
  自治基本条例等及び総合計画に関する特別委員会 jichi-sougou。回が無かったとは確かめていない））：下書きの ronten は null で、論点・委員長の
  まとめ・本会議の質疑の言葉を持たない。やり取りの points はすべて空、point_clue は null。points に番号があれば誤り。
  常任委員会など、表に論点整理の回がある委員会で ronten が null なら誤り
- 質疑の途中の委員長の言葉（やり取りの chair、[{line, text}]。9月の産業建設 議第73号から）：line が範囲の中の
  委員長の ○ の開始行で、text がその発言の本文と一字も同じ。前のやり取りの最後の行より後、このやり取りの最後の問いより前
  （その言葉のすぐあとに続く問いのやり取りに付ける）。同じ行を2回使わない。項目が無ければ空と読む（3月・6月の下書き）。
  進行の言葉（「よろしいですか。」など）を入れないことは、check では見分けない。
  答弁のあとの言葉（2026-12-06 追加。3月の予算決算 議第28号の812行「款が違いますので。」）は {line, text, position: "after"} で、
  関わる問いのやり取りに付ける。line はこのやり取りの最後の答弁の行より後、次のやり取りの最初の問いの行（区切りの最後の
  やり取りなら質疑を終える行、区切りでなければ範囲の終わり）より前。position が無いものは、これまでどおり。position は "after" か "between" か "before_answer"
  2つの答弁のあいだの言葉（2026-12-13 追加。令和7年9月の認第1号 9月18日の826・849・1307行。答弁が問いに答えていない所を
  委員長が指した言葉）は {line, text, position: "between"} で、line はこのやり取りの最初の答弁の行より後、最後の答弁の行より前
  （late の答弁は数えない）
  問いのあと・答弁の前の言葉（2026-12-13 追加。令和7年9月の認第1号 9月19日の1109行。委員長が問いの中身を確かめた言葉）は
  {line, text, position: "before_answer"} で、line はこのやり取りの最後の問いの行より後、最初の答弁の行より前（late の答弁は数えない）
- 委員間討議：held が表と同じ。held なら statements の委員の発言の no は 1 から順、lines は討議の所の ◆（または副委員長の ○。
  2026-12-11 追加。令和7年3月の福祉文教 議第14号の409行）の開始行、speaker は
  見出しの氏名、closing は表の行。held でなければ statements は空、closing は null。表の line が None の議案（委員間討議に
  ついて委員長の言葉が無い。3月の議第30号）は quotes が空
- 委員間討議の中の委員長の言葉（statements の {"chair": true, "line", "text"}。2026-12-06 追加。3月の予算決算 議第29・33号）：
  no を持たない（委員の発言の数に入れない）。line が討議の範囲の中で、委員長の発言の中の行。text がその行にそのままある
  （1つの発言の中の、当たる文だけでよい）。委員の発言と合わせて記録の順。討議の ◆ がちょうど1回ずつかは委員の発言だけで数える。
  進行の言葉（「よろしいですか。」など）を入れないことは、check では見分けない
- もとのやり取りから離れた所で出た、前の答弁の訂正や補足（answers の1つに "late": true。2026-12-11 追加。令和7年3月の予算決算
  議第41号の235行（質疑を終えたあと）。同日に、質疑の途中にも広げた：議第40号の区切り2の574行）：
  訂正・補足したもとのやり取りの answers に、別の答弁として足す。lines は、議案（区切り）の範囲の中の ◎ の開始行で、もとのやり取りの
  次のやり取りの最初の行より後（もとのやり取りが最後なら、その最後の行より後）、区切りなら質疑を終える行（close_line）、
  区切りでなければ委員間討議と採決の行より前。同じ行をほかのやり取り・unmatched に使わない（◎ がちょうど1回の確かめ）。
  late は true だけ（項目が無ければ false）。late の答弁は、
  答弁のあとの委員長の言葉（chair の after）や次のやり取りとの前後の確かめでは数えない
- 別の日の記録の答弁（answers の1つに source_date・source_file。2026-12-13 追加。令和7年12月の総務環境 議第111号：審査（12月12日）の
  あと、12月17日の委員会で答弁が訂正された）：late であること。source_date・source_file が表の議案の late_sources
  （[{shinsa: {date, file}, lines, uses}]）の1つと同じで、lines がその行、その行がその日の記録の ◎ の開始行、role が見出しの役職、
  要約は「１２月１７日の委員会で、」のようにその日で始め（この日の数字だけは原文に無くてよい）、要約の数字がその発言の原文にある。行の位置（次のやり取りより後など）は、別の日なので見ない。表の行は、uses（無ければ1）の数の
  答弁にちょうど入る（1つの発言で2つのやり取りの答弁を訂正したときは uses 2）。審査の日の ◎ の数え（ちょうど1回）には入らない
- late でない答弁の行は、次のやり取りの最初の行（問いと、late でない答弁）より前（2026-12-11 追加。足す前に、
  これまでの下書きに当たる所が無いことを見た）。後ろにある答弁は late にする
- 区切りでない下書きの explanation（2026-12-16 追加。令和6年12月の一括審査 議第107〜113号・議第114〜120号は説明した人が3人）：
  dict（{lines, role}。範囲の最初の ◎ から、役職1つ）はこれまでどおり。区切りの下書きと同じ {lines, role} の配列（説明した人ごと、
  記録の順）も受ける：lines は範囲の中の ◎ の開始行で、範囲の最初の質疑（◆・副委員長の ○。委員間討議の所は除く。質疑が無ければ
  no_question_line、それも無ければ範囲の終わり）の行より前、role が見出しの役職、記録の順、最初の説明は範囲の最初の ◎
- 連合審査会の議案（2026-12-16 追加。令和6年12月の議第100号。表の議案に rengou がある。付託された委員会の下書き1つ）：
  shinsa.rengou（name・date・file・range・opening・closing・explanation）が表と同じで、opening・closing の text が連合審査会の
  記録のその行と一字も同じ。explanation は {lines, role} の配列（上と同じ確かめを連合審査会の記録で）。shinsa.explanation は null。
  やり取り・unmatched・説明の行は、連合審査会の記録の、連合審査会の範囲の中の ◆・副委員長の ○・◎ の開始行（questioner・role は
  見出しと一致。数字・氏名・文の数・「」の確かめも連合審査会の記録の原文で）。連合審査会の範囲の ◆ はやり取りか unmatched に、
  ◎ は説明か答弁に、ちょうど1回ずつ。やり取りはどれも questioner_committee を持ち、表の member_committees（委員の委員会の分け）と合う。
  委員間討議・採決の結果は委員会の審査の日の記録で、これまでと同じ確かめ（委員会の審査の日の範囲の ◆ は委員間討議の所だけ）。
  no_question は null（委員会の審査の日に質疑が無かった言葉は shinsa.no_question_words。説明を省いた言葉は shinsa.skipped_explanation。
  どちらも表の skipped_explanation_line・no_question_words_line の行と一字も同じ。表に無い議案は持たない）。late の答弁の上の端は
  連合審査会の closing の行
- 別の委員会の論点整理の回（2026-12-16 追加。表の ronten_more に committee がある。令和6年12月の議第100号の総務環境委員会の回）：
  ronten.more の committee が表と同じ。論点はどれも committee を持ち、ronten_more の point_nos の論点はその委員会、ほかは委員会の名前。
  ronten_more に committee が無い議案（令和7年6月の議第63・68・69号）は、ronten.more も論点も committee を持たない
- 議案の結果でない採決（2026-12-16 追加。表の result_not_bill {行: kind}。令和6年12月の議第100号の継続審査の採決 172・174行。起立を求めた行と結果の行）：
  その行の results は bill_result: false と kind（表と同じ）を持つ。ほかの results は bill_result・kind を持たない
- 閉会中の継続審査（2026-12-16 追加。令和6年9月の議第97・98号。表の議案に keizoku がある）：shinsa.keizoku（decision・chair_words・vote）を持ち、
  日・ファイル・行（vote は session も）が表と同じで、text が記録（本会議は sources/kaigiroku/、委員会は sources/iinkai/）のその行と一字も同じ。
  日の並びは 決した日＜論点整理の日≦審査の日＜採決の日、chair_words の日は論点整理と審査の日。表に keizoku が無い議案は shinsa.keizoku を持たない
- 採決のあとの委員長の言葉（2026-12-16 追加。令和6年9月の議第97・98号・議第91号・認第1号の全体のファイル。表の議案の chair_after_lines）：
  shinsa.chair_after（[{line, text}]）の行が表と同じで、text がその行と一字も同じ。行は採決の結果の行より後の、委員長の発言の中。
  表に chair_after_lines が無い議案・区切りの下書きは持たない
- あとの区切りの質疑の中で答えた答弁（2026-12-16 追加。令和6年9月の認第1号の区切り12の、1107行）：区切りの下書きの答弁の from_part。
  late であること、同じ議案のこの区切りより後の区切りで同じ日の記録であること、行がその区切りの質疑を始める行より後・質疑を終える行より前の ◎。
  答えた区切りの下書きでは、その行を前の区切りが使ったものと数える
- late の答弁のすぐ前の委員長の言葉（2026-12-16 追加。令和6年9月の議第81号の121〜122行）：chair の position "before_late"。
  次の発言が、このやり取りの late の答弁（同じ日の記録の）の最初の行で、late でない答弁より後
- 表に連合審査会（rengou）が無い議案の下書きは、shinsa.rengou・やり取りの questioner_committee を持たない
- 議案ごとの shinsa（表の議案に shinsa があれば、委員会の shinsa より先に使う。3月の予算決算の18日の7件）
- 区切りごとの下書き（2026-12-06 追加。3月の予算決算 議第28号。表の議案に parts がある）：置き場所は
  drafts/<会期>/<委員会>/<議案番号>/partNN.json（置き場所の深さで見分ける）。part（{no, label}）が表と同じ、label が
  shinsa.open.text にそのままある、shinsa.open・shinsa.close の行が表の open_line・close_line で、text がその行と一字も同じ。
  range・date・file は表の区切りのもの。explanation は {lines, role} の配列（説明した人ごと、記録の順）で、質疑を始める行より
  前の ◎ だけ。answers は後の ◎ だけ。discussion・results は持たない。no_question は、表で質疑が無い区切り（no_question_line。
  2026-12-11 追加。令和7年3月の議第40号の区切り7）だけが持つ：exchanges・unmatched は空の配列、shinsa.no_question は
  質疑を終える委員長の言葉（{line, text}。line が表の no_question_line で、text がその行と一字も同じ）、範囲に ◆ が無いこと
- 全体のファイル（2026-12-06 追加。議第28号/part00.json）：区切りに入らない、議案全体のこと。part を持たず、overall に
  method（審査の方法の委員長の言葉 {date, file, line, text}。line が表の method_line で、text がその行と一字も同じ）、
  overview_explanation（予算全体の説明 {date, file, lines, role}。lines が表の overview_explanation の行で、その行が ◎ の
  開始行、role が見出しの役職。要約しない。表が None の議案は null（2026-12-13 追加。令和7年9月の認第1号））、parts（区切りの一覧 [{no, label}]。表と同じ）を持つ。shinsa は date・file
  （委員間討議と採決の日の記録）と discussion・results だけ（range・explanation・exchanges・unmatched・no_question は
  持たない）。discussion と results は常任委員会の下書きと同じ決まり（討議の所の ◆ が statements にちょうど1回ずつ記録の順、
  委員長の言葉がその行にある、結果の行が表と同じ）
- 議案全体の確かめ（check-bill。2026-12-06 追加）：議案のフォルダに part00.json と表の区切りの数だけの partNN.json が
  そろっていて（ほかのファイルが無い）、どれも check が通る。区切りの no と label が表と同じで、抜けも重なりも無い。
  表の ranges（2日分）の ◆ と ◎ が、part00〜partNN のどれか（区切りの exchanges・unmatched・explanation・answers、
  全体のファイルの overview_explanation・委員間討議の statements）に、ちょうど1回ずつ入っている。範囲の外の行を指していない
- merge と区切り（2026-12-06 追加）：議案のフォルダ（part00.json があるもの）を見つけたら、check-bill を通してから
  1つの議案に組み立てて入れる（通らなければ止まる）。組み立て：overall（method・overview_explanation）、
  shinsa.dates（区切りの日）・date・file（part00 のまま）・parts（区切りごとに no・label・date・file・range・open・close・
  explanation・seq_range・unmatched・doubts・irregular）・exchanges（区切りの下書きのやり取りを一字も変えず、頭に part と
  seq（議案を通した番号）を足して記録の順に）・discussion・results（part00 のまま）、doubts・irregular（part00 のまま）。
  shinsa.after_vote（下）は、全体のファイルにあればそのまま運ぶ（2026-12-17 追加）
- 採決のあとの協議（shinsa.after_vote。2026-12-17 追加。令和6年3月の予算決算 議第39号の全体のファイル。表の議案の after_vote）：
  起立採決のあと、委員だけで「決議について」協議した所（3月21日 1571〜1645行）と、翌日の委員長の意見と市長の言葉（3月22日 89〜92行）。
  形は {date, file, range, opening: {line, text}, statements, decided: [{line, text}], next_day: {date, file, words: [{line, role, text}]}}。
  date・file・range が表と同じ。表の range は採決の結果の行より後の同じ日の記録で、表の next_day の行はその日の最初の議案の範囲より前。
  opening（表の opening_line）と decided（表の decided_lines。〔「異議なし」と呼ぶ者あり〕の行も含む）は記録の行と一字も同じ。
  statements は委員間討議と同じ形：委員・議会事務局長の発言は {no, lines, speaker, summary}（no は 1 から順。speaker は委員は見出しの
  氏名、◎ は役職だけ。要約は委員 1〜3文・◎ 1〜4文、数字と「」は原文に、氏名なし。◎ の見出しの氏も入れない）。委員長の言葉は
  {chair: true, line, text}（委員長の発言の中の行で、text はその行にそのまま。opening・decided の行と二重にしない）。委員長の言葉も含めて
  記録の順。range の ◆・◎ がちょうど1回ずつ statements に入る（この範囲は委員間討議・区切りの範囲と重ならないので、ほかの欄と二重に
  数えない）。表の irregular_lines（〔発言する者あり〕など）は irregular のどれかの lines にあること（statements には入らない）。
  next_day の date・file が表と同じ、words の行が表の lines と同じ、role がその行を含む発言の見出しの役職、text がその行と一字も同じ
  （表の cut_ok_lines の行（市長の言葉）は、行の頭から「。」までで止めてよい）。表に after_vote が無い議案の下書きは持たない。
  22日 90行（委員長の言葉）は、頭の市長への呼びかけも含めて行の頭から終わりまで記録の字のまま（記録をそのまま写す所は、市長・副市長・
  教育長の氏が入っていても記録の字のまま。チャットの側の決定、2026-12-17）。記録の字のままの欄（announced・opening・委員長の言葉・decided・
  next_day の text）には氏名の確かめをかけない。要約など、こちらが書く文にはこれまでどおりかける。next_day は _note を持たない。
  採決の前の委員長の言葉（表の announced_lines。2026-12-17 追加。21日 1552〜1553行「決議を行うべきとの意見がありました」「議案の採決の
  後、改めて協議を行います」）：下書きは announced（[{line, text}]）を持ち、行が表と同じ、text がその行と一字も同じ。表の行は、委員間討議の
  終わり（closing_line）より後、採決の結果の行（result_lines）より前の、同じ日の委員長の発言の中。委員間討議（quotes・closing・委員長の
  言葉）・results・chair_after・協議の opening・decided・委員長の言葉と同じ行にしない。表に announced_lines が無ければ announced を持たない
- どの議案のことか（やり取りの about_bills。2026-12-18 追加。令和5年12月の指定管理者の一括審査 福祉文教 議第116〜135号・産業建設 議第136〜162号。
  表のまとまりに about_bills_allowed: True があるものだけ）：{bills, clue}。bills はまとまりの bill_numbers の中の番号の配列（重なりなし、まとまりの順）。
  付けるのは、問いか答弁の中に議案番号かその議案の施設の名前が出ているものだけ。clue はそのよりどころ「…」（○行）で、「」の中がその行にそのままあり、
  行はこのやり取りの問いか答弁の発言の中（開始行でなくてよい）。どの議案とも決めない問い（全体の問い・議案の外の問い・推測でしか決まらない問い）は
  項目なし・null・{bills: [], clue: null} のどれでもよい（推測は doubts に）。表に about_bills_allowed の無いまとまりのやり取りが持てば誤り。
  clue は注記の欄（氏名の確かめをかける）。merge は、札のある about_bills（bills が1つ以上）を {bills, clue} のまま運び（2026-12-18、令和5年 第3段階）、
  札の無いもの（項目なし・null・bills が空）は項目を落とす（まとめたファイルのやり取りは項目を持たない）。変換は bills だけを画面に運び、clue は落とす。
  check の数の一覧に、付けた・付けないやり取りの数、議案ごとの数、名指しの問いが無い議案を出す
- 同じ日の記録の、議案の範囲の外の答弁の訂正（2026-12-17 追加。令和6年3月の産業建設 議第6号の421行）：表の late_sources に審査の日と
  同じ日・ファイルで持つ。要約の頭の日付（「１２月１７日の委員会で、」）は要らない。ほかは別の日の記録の答弁と同じ
- 採決を諮ったあとに質疑に戻った所（表の reopen_range。2026-12-17 追加。令和6年3月の予算決算 議第47号の925〜935行）：その範囲の
  late の答弁は、委員間討議と採決の行より後でもよい（もとのやり取りより後であることは見る）
- 討議をするかを決めた所（shinsa.discussion.proposal。2026-12-18 追加。令和5年9月の福祉文教 議第83号（起立で討議をした）、予算決算 認第1号の
  全体のファイル・認第5号（起立で討議をしなかった）。表の discussion.proposal（{lines, standing_lines, result}）がある議案だけが持つ）：
  {lines, statements, standing: [{line, text}], result}。lines は申出の行から討議をするかの結果を告げた行まで（表と同じ）。statements は委員間討議の
  statements と同じ形（委員・副委員長の ○ は {no, lines, speaker, summary} で1〜3文、委員長の言葉は {chair: true, line, text} で行にそのまま）で、
  範囲の ◆・副委員長の ○ がちょうど1回ずつ、委員長の言葉も含めて記録の順。standing は起立を求めた行・〔賛成者起立〕の行・結果を告げた行で、
  記録の行と一字も同じ（statements の委員長の言葉と二重にしない）。result は "held"（討議をした）か "not_held"（しなかった）で、表と、discussion.held と
  食い違わない。表の範囲は議案の範囲の中で、委員間討議の範囲・委員長の言葉の行（line・lines・quote_lines・closing_line）・採決の結果の行・採決のあとの
  協議と重ならない（討議をしなかった議案は、討議の委員長の言葉の行 line を None にし、言葉は standing に持つ）。proposal の ◆ は議案の範囲の数え
  （check-bill は全体のファイルの proposal.statements も）に入る。merge は proposal をそのまま運ぶ（2026-12-18、令和5年 第7段階 F。
  それまでは落としていた。変換・照合・画面は convert_sessions.py・verify_seed.py の discussion.proposal）
- 採決のあとの協議を区切りでない議案にも広げた（2026-12-18。令和5年9月の産業建設 議第103号）：表の議案の after_vote を、全体のファイルでない
  下書きも持てる（協議の範囲は議案の範囲の中。statements に使った ◆・◎ は議案の範囲の数えに入る）。表に next_day が無ければ下書きも持たない。
  表の conveyed_lines（同じ日に委員長が理事者に述べた言葉。決まったことより後の、協議の範囲の中の委員長の発言の中の行）があれば、下書きは
  conveyed（{date, file, words: [{line, text}]}。協議と同じ日、記録の行と一字も同じ）を持つ。statements の委員の発言に副委員長の ○ も入る
  （範囲の ◆・◎・副委員長の ○ がちょうど1回ずつ）
- 請願の審査の形（shinsa.petition。2026-12-18 追加。令和5年6月の福祉文教 請願第1号。表の議案に petition があるものだけが持つ。
  ほかの下書きが持てば誤り、表にあるのに持たなくても誤り）：{introducers, opening, close, result, hearing, ronten_more_statements}。
  introducers は表と同じ（紹介議員の氏名。この委員会の委員）。審査の日のやり取りの答えに、その委員の ◆（委員間討議の所でないもの）を
  入れてよく、role は「紹介議員（氏名委員）」（introducer_role）。その ◆ は範囲の ◆ の数えに入る。印の無い議案の答えは、これまでどおり ◎ だけ。
  opening は表の opening_lines の行の中の文（行の頭か「。」のすぐあとから「。」まで）を記録の順に、どの行からも1文以上。
  close は表の close_line の {line, text}：text は行の字のまま、または行の中の「○（委員長の見出し）　」のあとの字（157行は
  〔「なし」と呼ぶ者あり〕と委員長の見出しが1行で、切り分けでは other の所。切り分けは変えない）。最後のやり取りより後、委員間討議の範囲より前。
  result は表と同じで PETITION_RESULTS（採択・不採択）のどれか。results の最後の行の字と合う。
  hearing（参考人招致の回）は {date, file, range, opening, explanation, exchanges, unmatched, greetings, closing}：date・file・range が表の hearing と同じ、
  opening・closing は表の行と一字も同じ、explanation は {lines（表の explanation_lines。◎ 参考人）, speaker（「請願者（参考人）」）, summary（1〜8文）}、
  exchanges は {no, questioner, question_lines, question_summary, answers: [{lines, role, summary}]}（問いは ◆、答えは ◎ 参考人（role「請願者（参考人）」）か
  紹介議員の ◆（role は紹介議員の書き方）。問い1〜2文・答え1〜4文、数字・「」・氏名の確かめ、記録の順）、unmatched は {lines, speaker, reason}
  （◆ は委員の氏名、◎ は「請願者（参考人）」）、greetings は {lines, speaker}（2026-12-18 第11段階 追加。問いでも答えでもない挨拶だけの発言。
  発言の字が GREETING_MAX 字以下で「ありがとう」を含むものだけ。数えない・画面に出さない。speaker の決まりは unmatched と同じ）。
  範囲の ◆・◎ がこの4つのどこかにちょうど1回ずつ。
  ronten_more_statements は表の ronten_more_statements の範囲（2回目の論点整理の回）の ◆ の {no, lines, speaker, summary}（1〜3文）を記録の順にちょうど1回ずつ。
  merge は shinsa.petition を下書きのまま運ぶ（2026-12-18、令和5年 第11段階 F。それまでは落としていた。変換・照合・画面は
  convert_sessions.py の build_petition・verify_seed.py の verify_petition。挨拶の欄 greetings は、変換は読み飛ばし、照合は数えにだけ使う）
- 下書きに出さない氏名（委員会の表の hidden_names。2026-12-18 追加。令和5年6月の福祉文教。請願者・医師・病院長）：氏名そのものは表に書かず、
  記録の行の中の字の位置（spots: {file, line, at, len, who}）と切り分けの名簿の group（roster: {file, group, who}）で指す。check が実行時に記録から
  字を取り出し（漢字2〜4字でなければ、記録の字の位置がずれたとみて誤り）、その委員会のどの下書きのどの欄（要約・注記・字のままの欄・キー）にも無いことを確かめる。
  知らせる文には氏名を出さない（「欄: 請願者の氏名（または氏）が入っています」）
"""

from __future__ import annotations

import collections
import contextlib
import io
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "takayama" / "sources" / "iinkai"
SPLIT_DIR = SRC_DIR / "split"
KAIGIROKU_DIR = REPO_ROOT / "takayama" / "sources" / "kaigiroku"
DRAFTS_ROOT = REPO_ROOT / "takayama" / "committee" / "drafts"
COMMITTEE_ROOT = REPO_ROOT / "takayama" / "committee"

# 議案（まとまり）の表の項目:
#   range: 「を議題とします」の行から「審査を終了します」の行まで（審査の日の記録）
#   honkaigi_line: 「本会議における質疑は…」の行（論点整理の日の記録）
#   source_lines: 委員長のまとめの行（論点整理の日の記録。複数可）
#   points: 論点（空なら論点が出なかった議案）
#   discussion: 委員間討議。held が False なら line（省略の言葉の行）。True なら quote_lines（始めの言葉）、
#               range（討議の所。この中の ◆ は statements に入る）、closing_line（終結の言葉）
#   result_lines: 採決の結果の委員長の言葉の行（起立採決なら「起立により採決します」の行と結果の行）
#   shinsa: 審査の日の記録が委員会の shinsa と違う議案だけ（3月の予算決算特別委員会の18日の7件）。無ければ委員会の shinsa
#   discussion.line が None：委員間討議について委員長の言葉が無い議案（3月の議第30号）。下書きの quotes は空
#   discussion.lines（line の代わり。2026-12-18 追加）：「省略」の言葉が無く、委員長が申出を尋ねた行と〔「なし」と呼ぶ者あり〕の行で
#               討議が無かったと分かる議案（令和5年12月の福祉文教 議第105号、総務環境 議第111号・議第115号）。下書きの quotes はその行の順
#   no_question_line: 委員の質疑が無かった議案（範囲に ◆ が1つも無い）だけ。「質疑はないようですので…質疑を終わります」の行
#   ronten: 論点整理の日の記録が委員会の ronten と違う議案だけ（令和7年6月の産業建設 議第70号。6月13日）。無ければ委員会の ronten
#   ronten_more: 一括審査で論点整理の回が2つあるとき（令和7年6月の議第63・68・69号）の、もう1つの回。
#               [{date, file, bill_numbers, honkaigi_line, source_lines, point_nos}]。points はどちらの回の論点も通しの番号で並べ、
#               point_nos がこの回の論点。下書きは ronten.more に {date, file, bill_numbers, honkaigi_shitsugi, sources, point_nos} を持つ
#   petition: 請願の審査の形（2026-12-18 追加。令和5年6月の請願第1号）。{introducers, opening_lines, close_line, result, hearing, ronten_more_statements}
#   委員会の hidden_names: 下書きに出さない氏名の、記録の中の位置（2026-12-18 追加。令和5年6月の福祉文教）
# 会期ごとに持つ（SESSIONS）。下書きの置き場所 drafts/<会期>/<委員会>/ から会期を決める
YK_0316 = {"date": "2026-03-16", "file": "2026-03-16_yosan-kessan_shinsa.txt"}
YK_0317 = {"date": "2026-03-17", "file": "2026-03-17_yosan-kessan_shinsa.txt"}
YK7_0314 = {"date": "2025-03-14", "file": "2025-03-14_yosan-kessan_shinsa.txt"}
YK7_0918 = {"date": "2025-09-18", "file": "2025-09-18_yosan-kessan_shinsa.txt"}
YK7_0919 = {"date": "2025-09-19", "file": "2025-09-19_yosan-kessan_shinsa.txt"}
YK7_0317 = {"date": "2025-03-17", "file": "2025-03-17_yosan-kessan_shinsa.txt"}

COMMITTEES_0303 = {
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": {"date": "2026-03-03", "file": "2026-03-03_soumu-kankyou_ronten.txt"},
        "shinsa": {"date": "2026-03-11", "file": "2026-03-11_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第3号"],
                "range": [171, 233],
                "honkaigi_line": 25,
                "source_lines": [31],
                "points": [
                    "デジタル技術の活用促進状況",
                    "今回の条例の一部改正の効果",
                    "アナログ規制、デジタル規制改革の方向性",
                    "改正する個々の条例の改正内容",
                ],
                "discussion": {"held": False, "line": 228},
                "result_lines": [232],
            },
            {
                "bill_numbers": ["議第6号"],
                "range": [238, 320],
                "honkaigi_line": 38,
                "source_lines": [44],
                "points": [
                    "実費支給による事務負担",
                    "宿泊費、包括宿泊費の実費支給の上限額の根拠や金額の妥当性",
                    "財政支出への影響額",
                    "国の法律改正と市の実施時期",
                ],
                "discussion": {"held": False, "line": 315},
                "result_lines": [319],
            },
            {
                "bill_numbers": ["議第19号"],
                "range": [53, 100],
                "honkaigi_line": 51,
                "source_lines": [57],
                "points": [
                    "インフレスライドについて、３年間の契約事業のうちどの年度のものかということや、基準日の関係",
                    "物価材料単価の高騰や人件費高騰の内訳",
                    "請負金額の増額の妥当性をどのように算出したか、その精査について",
                    "社名変更の経緯やその確認ということについて",
                ],
                "discussion": {"held": False, "line": 95},
                "result_lines": [99],
            },
            {
                "bill_numbers": ["議第23号"],
                "range": [101, 166],
                "honkaigi_line": 64,
                "source_lines": [70],
                "points": [
                    "取得時期変更の経緯",
                    "令和８年度の納車時期と消防体制への影響",
                    "国の新基準の詳細",
                    "納車が遅れることの車体メーカーの責任",
                ],
                "discussion": {"held": False, "line": 161},
                "result_lines": [165],
            },
        ],
    },
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": {"date": "2026-03-03", "file": "2026-03-03_fukushi-bunkyou_ronten.txt"},
        "shinsa": {"date": "2026-03-12", "file": "2026-03-12_fukushi-bunkyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第4号"],
                "range": [62, 89],
                "honkaigi_line": 27,
                "source_lines": [35],
                "points": [],
                "discussion": {"held": False, "line": 84},
                "result_lines": [88],
            },
            {
                "bill_numbers": ["議第7号"],
                "range": [256, 332],
                "honkaigi_line": 42,
                "source_lines": [48, 51],
                "points": [
                    "給食の質をどのように維持していくのか",
                    "不登校、フリースクール、お弁当持参の生徒の対応はどうなるのか",
                    "特別会計として必要ないという判断ができるのかどうか",
                    "しまい方をどうするのか",
                    "教職員の分の給食も一般会計で賄われるのか",
                ],
                "discussion": {"held": False, "line": 327},
                "result_lines": [331],
            },
            {
                "bill_numbers": ["議第9号"],
                "range": [337, 472],
                "honkaigi_line": 60,
                "source_lines": [66],
                "points": [
                    "１１３万円の対象世帯は何件ぐらいあるのか",
                    "各軽減割合の世帯は",
                    "養護施設にいるこどもたちなどはこれまでどのような対応をされていたのか",
                    "どのくらいの負担増になるのか",
                    "周知啓発の考え方",
                ],
                "discussion": {"held": True, "quote_lines": [430], "range": [430, 464], "closing_line": 464},
                "result_lines": [468, 471],
            },
            {
                "bill_numbers": ["議第10号"],
                "range": [94, 173],
                "honkaigi_line": 75,
                "source_lines": [81],
                "points": [
                    "市民への周知、説明はどのようにするのか",
                    "介護保険料の減額見込みはどのくらいだったのか",
                ],
                "discussion": {"held": False, "line": 168},
                "result_lines": [172],
            },
            {
                "bill_numbers": ["議第11号"],
                "range": [174, 251],
                "honkaigi_line": 90,
                "source_lines": [96],
                "points": [
                    "業務の負担減に対し、地域との連携が希薄になるリスクについて",
                    "運営推進会議の負担について、どのぐらいの負担の声が上がっていたのか",
                    "地域との連携について評価は誰がするのか",
                ],
                "discussion": {"held": False, "line": 246},
                "result_lines": [250],
            },
            {
                "bill_numbers": ["議第15号"],
                "range": [477, 536],
                "honkaigi_line": 104,
                "source_lines": [110],
                "points": [
                    "現地の方の声",
                    "高山西高校の声、高山西高校の御意見",
                    "これまでどのような話合いがなされてきたのか",
                    "賃貸借契約の内容はどのようなものなのか",
                ],
                "discussion": {"held": False, "line": 531},
                "result_lines": [535],
            },
            {
                "bill_numbers": ["議第16号"],
                "range": [541, 585],
                "honkaigi_line": 119,
                "source_lines": [125],
                "points": [
                    "今シーズンの集客はどのぐらいあったのか",
                ],
                "discussion": {"held": False, "line": 580},
                "result_lines": [584],
            },
            {
                "bill_numbers": ["議第17号", "議第18号"],
                "range": [590, 640],
                "honkaigi_line": 134,
                "source_lines": [141],
                "points": [
                    "人工芝だけは後工事になるのか",
                    "工期の遅れは５か月で収まるのか",
                    "技術者の確保は",
                    "工費に、金額に係るところ",
                ],
                "discussion": {"held": False, "line": 635},
                "result_lines": [639],
            },
        ],
    },
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2026-03-03", "file": "2026-03-03_sangyou-kensetsu_ronten.txt"},
        "shinsa": {"date": "2026-03-13", "file": "2026-03-13_sangyou-kensetsu_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第5号"],
                "range": [57, 156],
                "honkaigi_line": 27,
                "source_lines": [47],
                "points": [
                    "事故のあった場合の対応でありますとか、責任の問題",
                    "もともとはこういったことは職員が行うということでその体制の問題",
                    "近隣の市町村との関係性",
                    "特に人材確保というところでの運用面",
                    "そういった狩猟免許保持者の方が高齢化している中での運用についての課題",
                ],
                "discussion": {"held": False, "line": 151},
                "result_lines": [155],
            },
            {
                "bill_numbers": ["議第8号"],
                "range": [161, 214],
                "honkaigi_line": 61,
                "source_lines": [67],
                "points": [
                    "実際の具体的な運用",
                    "事務手続上の確認事項、１日施行に対する駆け込み等の状況についての確認",
                    "主な変更点、金額以外の変更点がないのか",
                    "この条例改正による影響",
                ],
                "discussion": {"held": False, "line": 209},
                "result_lines": [213],
            },
            {
                "bill_numbers": ["議第12号"],
                "range": [338, 394],
                "honkaigi_line": 80,
                "source_lines": [89],
                "points": [
                    "周知の方法",
                    "繁忙期の問題",
                    "民間施設との関係との協議",
                ],
                "discussion": {"held": False, "line": 389},
                "result_lines": [393],
            },
            {
                "bill_numbers": ["議第13号", "議第20号", "議第21号", "議第22号"],
                "range": [219, 283],
                "honkaigi_line": 103,
                "source_lines": [115],
                "points": [
                    "それぞれの町内会等の協議の経過",
                    "譲渡する前に、それらの遊具等の施設の安全性を確保した上での譲渡になるのか",
                    "譲渡後の安全性の確保に対して市はどのように関与していくのか",
                    "町内会との協議について、責任の所在も含めてきちんと行われているのか",
                ],
                "discussion": {"held": False, "line": 278},
                "result_lines": [282],
            },
            {
                "bill_numbers": ["議第14号"],
                "range": [288, 333],
                "honkaigi_line": 127,
                "source_lines": [139],
                "points": [
                    "これまでの施設との関係性はどうであるのか",
                    "特にバリアフリーの部分の取扱い",
                    "周知方法",
                    "施設整備された後の管理体制の、施工後の施設に対する調査でありますとか、市の関与",
                    "このことによって交通の混雑というものにどれだけ貢献されるのか、その効果がどうなのか",
                    "改正後の施設のそういった高さのこと",
                ],
                "discussion": {"held": False, "line": 328},
                "result_lines": [332],
            },
        ],
    },
    # 予算決算特別委員会（3月16日・17日・18日）。論点整理の回が無い（"ronten": None）。議第28号（当初予算。16日の367行から後ろと17日）は、
    # 款ごとの区切り（parts）で持つ
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": {"date": "2026-03-16", "file": "2026-03-16_yosan-kessan_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第24号"],
                "range": [171, 284],
                "points": [],
                "discussion": {"held": False, "line": 279},
                "result_lines": [283],
            },
            {
                "bill_numbers": ["議第25号"],
                "range": [289, 313],
                "points": [],
                "discussion": {"held": False, "line": 308},
                "result_lines": [312],
                "no_question_line": 307,
            },
            {
                "bill_numbers": ["議第26号"],
                "range": [318, 340],
                "points": [],
                "discussion": {"held": False, "line": 335},
                "result_lines": [339],
                "no_question_line": 334,
            },
            {
                "bill_numbers": ["議第27号"],
                "range": [345, 362],
                "points": [],
                "discussion": {"held": False, "line": 357},
                "result_lines": [361],
                "no_question_line": 356,
            },
            # 3月18日（特別会計・企業会計の7件）。審査の日の記録が委員会の shinsa と違うので、議案ごとに shinsa を持つ。
            # 表の並びは記録の順（29・33・30・31・32・34・35）
            {
                "bill_numbers": ["議第29号"],
                "shinsa": {"date": "2026-03-18", "file": "2026-03-18_yosan-kessan_shinsa.txt"},
                "range": [86, 348],
                "points": [],
                "discussion": {"held": True, "quote_lines": [297], "range": [297, 339], "closing_line": 339},
                "result_lines": [344, 347],
            },
            {
                "bill_numbers": ["議第33号"],
                "shinsa": {"date": "2026-03-18", "file": "2026-03-18_yosan-kessan_shinsa.txt"},
                "range": [349, 425],
                "points": [],
                "discussion": {"held": True, "quote_lines": [392], "range": [392, 416], "closing_line": 416},
                "result_lines": [421, 424],
            },
            {
                "bill_numbers": ["議第30号"],
                "shinsa": {"date": "2026-03-18", "file": "2026-03-18_yosan-kessan_shinsa.txt"},
                "range": [430, 464],
                "points": [],
                # 委員間討議について委員長の言葉が無い（質疑を終えて、すぐ採決に進む。459行）。line は None、quotes は空
                "discussion": {"held": False, "line": None},
                "result_lines": [463],
                "no_question_line": 458,
            },
            {
                "bill_numbers": ["議第31号"],
                "shinsa": {"date": "2026-03-18", "file": "2026-03-18_yosan-kessan_shinsa.txt"},
                "range": [469, 583],
                "points": [],
                "discussion": {"held": False, "line": 577},
                "result_lines": [582],
            },
            {
                "bill_numbers": ["議第32号"],
                "shinsa": {"date": "2026-03-18", "file": "2026-03-18_yosan-kessan_shinsa.txt"},
                "range": [588, 647],
                "points": [],
                "discussion": {"held": False, "line": 641},
                "result_lines": [646],
            },
            {
                "bill_numbers": ["議第34号"],
                "shinsa": {"date": "2026-03-18", "file": "2026-03-18_yosan-kessan_shinsa.txt"},
                "range": [652, 756],
                "points": [],
                "discussion": {"held": False, "line": 750},
                "result_lines": [755],
            },
            {
                "bill_numbers": ["議第35号"],
                "shinsa": {"date": "2026-03-18", "file": "2026-03-18_yosan-kessan_shinsa.txt"},
                "range": [757, 856],
                "points": [],
                "discussion": {"held": False, "line": 850},
                "result_lines": [855],
            },
            # 議第28号（当初予算）。3月16日と17日の2日にまたがる。委員長が審査の方法を述べて（16日 398行）、款ごとに質疑を
            # 区切っている。区切りごとに1つの下書き（drafts/<会期>/yosan-kessan/議第28号/partNN.json）。区切りはどれも1日の中に
            # 収まる。range は持たない（ranges に2日分）。全体のこと（審査の方法・予算全体の説明・委員間討議・採決）は、
            # 9つの区切りがそろってから別のファイルに入れる（形は未定。表には先に入れておく）
            {
                "bill_numbers": ["議第28号"],
                "points": [],
                "ranges": [
                    {"shinsa": YK_0316, "range": [367, 1354]},
                    {"shinsa": YK_0317, "range": [150, 1645]},
                ],
                # 審査の方法（款ごとに区切る）の委員長の言葉
                "method_line": {"shinsa": YK_0316, "line": 398},
                # 予算全体の説明（財務部長）
                "overview_explanation": {"shinsa": YK_0316, "lines": [369]},
                # 区切り。range は「説明を求めます」の行から質疑を終える委員長の言葉の行まで（9つ目は説明が無く、質疑を始める行から）。
                # label は委員長が質疑を始めるときの言葉（open_line）の中の文字のまま
                "parts": [
                    {"no": 1, "label": "第８款消防費", "shinsa": YK_0316, "range": [403, 488], "open_line": 416, "close_line": 488},
                    {"no": 2, "label": "第１款議会費及び第２款総務費", "shinsa": YK_0316, "range": [493, 909], "open_line": 589, "close_line": 909},
                    {"no": 3, "label": "第３款民生費及び第４款衛生費", "shinsa": YK_0316, "range": [914, 1354], "open_line": 1006, "close_line": 1354},
                    {"no": 4, "label": "第５款農林水産業費及び第６款商工費", "shinsa": YK_0317, "range": [151, 685], "open_line": 220, "close_line": 685},
                    {"no": 5, "label": "第７款土木費", "shinsa": YK_0317, "range": [690, 931], "open_line": 744, "close_line": 931},
                    {"no": 6, "label": "第９款教育費", "shinsa": YK_0317, "range": [935, 1238], "open_line": 1001, "close_line": 1238},
                    {"no": 7, "label": "第１０款災害復旧費、第１１款公債費及び第１２款予備費", "shinsa": YK_0317, "range": [1243, 1295], "open_line": 1265, "close_line": 1295},
                    {"no": 8, "label": "歳入全款", "shinsa": YK_0317, "range": [1300, 1430], "open_line": 1377, "close_line": 1430},
                    {"no": 9, "label": "一般会計全般", "shinsa": YK_0317, "range": [1431, 1609], "open_line": 1431, "close_line": 1609},
                ],
                # 委員間討議（17日）と採決の結果（17日）。5回目（全体のファイル）で使う
                "discussion": {"held": True, "shinsa": YK_0317, "quote_lines": [1611], "range": [1611, 1637], "closing_line": 1637},
                "result_shinsa": YK_0317,
                "result_lines": [1641, 1644],
            },
        ],
    },
}

COMMITTEES_0306 = {
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": {"date": "2026-06-04", "file": "2026-06-04_soumu-kankyou_ronten.txt"},
        "shinsa": {"date": "2026-06-16", "file": "2026-06-16_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第40号"],
                "range": [238, 269],
                "honkaigi_line": 27,
                "source_lines": [33],
                "points": [
                    "条例改正の経緯、原因",
                ],
                "discussion": {"held": False, "line": 264},
                "result_lines": [268],
            },
            {
                "bill_numbers": ["議第42号"],
                "range": [274, 371],
                "honkaigi_line": 42,
                "source_lines": [48],
                "points": [
                    "地方税法改正の背景",
                    "市税への影響額",
                    "市民、提出義務者への周知、サポート",
                    "スイッチＯＴＣ医薬品の利用実績",
                    "地滑り防止区域、浸水被害防止区域は市内にあるのか",
                ],
                "discussion": {"held": False, "line": 366},
                "result_lines": [370],
            },
            {
                "bill_numbers": ["議第46号"],
                "range": [48, 122],
                "honkaigi_line": 57,
                "source_lines": [63],
                "points": [
                    "入札状況",
                    "更新の基準や更新計画",
                    "発注から納入までのスケジュール",
                    "契約金額変更の可能性",
                ],
                "discussion": {"held": False, "line": 117},
                "result_lines": [121],
            },
            {
                "bill_numbers": ["議第47号"],
                "range": [123, 173],
                "honkaigi_line": 72,
                "source_lines": [78],
                "points": [
                    "入札状況",
                    "更新の基準や更新計画",
                    "発注から納入までのスケジュール",
                    "契約金額の変更の可能性",
                ],
                "discussion": {"held": False, "line": 168},
                "result_lines": [172],
            },
            {
                "bill_numbers": ["議第48号"],
                "range": [174, 233],
                "honkaigi_line": 87,
                "source_lines": [93],
                "points": [
                    "入札状況",
                    "更新の基準や更新計画",
                    "発注から納入までのスケジュール",
                    "契約金額の変更の可能性",
                    "車両変更の理由",
                ],
                "discussion": {"held": False, "line": 228},
                "result_lines": [232],
            },
        ],
    },
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": {"date": "2026-06-04", "file": "2026-06-04_fukushi-bunkyou_ronten.txt"},
        "shinsa": {"date": "2026-06-17", "file": "2026-06-17_fukushi-bunkyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第41号"],
                "range": [53, 148],
                "honkaigi_line": 26,
                "source_lines": [39],
                "points": [
                    "高山市に在留する外国籍の方々、交付対象になる方の見込み人数",
                    "コンビニ交付、オンライン申請ができる上でのセキュリティや本人確認の担保は",
                    "対象の方への周知の方法は",
                    "システムの改修や連携などはテストできているのか",
                    "改修費用は発生するのか",
                    "窓口対応の負担は",
                    "改修に当たっての業務量や人員配置は",
                ],
                "discussion": {"held": False, "line": 142},
                "result_lines": [146, 147],
            },
            {
                "bill_numbers": ["議第43号"],
                "range": [153, 272],
                "honkaigi_line": 50,
                "source_lines": [63],
                "points": [
                    "市内の事業所の対象はどのくらいあるのか",
                    "現場の業務負担はどのぐらいか",
                    "事業者の保育業務に支障が出ないように、市としてはどのような支援体制が必要か",
                    "年齢に合わせた性教育の取組の現状は",
                    "現場への研修は誰がどのような内容で行うのか",
                    "専門家に相談できるのか",
                    "現場でどこまで対応できるのか",
                    "民間保育事業者への周知方法は",
                    "性犯罪履歴確認は誰がどのようなシステムで確認、把握されるのか",
                    "条例制定後の現場や市の体制は",
                    "条例制定の分かりやすい広報は",
                ],
                "discussion": {"held": False, "line": 267},
                "result_lines": [271],
            },
            {
                "bill_numbers": ["議第44号"],
                "range": [277, 321],
                "honkaigi_line": 74,
                "source_lines": [84],
                "points": [
                    "放課後児童クラブの動線、安全管理はどのように配慮されるのか",
                    "他校区から通学される児童は保護者の迎えの時間が遅くなる可能性がある、どのような対応を考えているのか",
                    "交付が完成をめどとした令和１０年だが、この時点で議案上程する必要があるのか、どういった想定なのか",
                    "準備を進められるように確認をしたい",
                ],
                "discussion": {"held": False, "line": 315},
                "result_lines": [319, 320],
            },
        ],
    },
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2026-06-04", "file": "2026-06-04_sangyou-kensetsu_ronten.txt"},
        "shinsa": {"date": "2026-06-18", "file": "2026-06-18_sangyou-kensetsu_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第45号"],
                "range": [39, 63],
                "honkaigi_line": 26,
                "source_lines": [32],
                "points": [],
                "discussion": {"held": False, "line": 57},
                "result_lines": [61, 62],
                "no_question_line": 54,
            },
        ],
    },
    # 予算決算特別委員会は論点整理の回が無い（"ronten": None）。表の議案は honkaigi_line・source_lines を持たず、points は空
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": {"date": "2026-06-19", "file": "2026-06-19_yosan-kessan_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第49号"],
                "range": [71, 137],
                "points": [],
                "discussion": {"held": False, "line": 132},
                "result_lines": [136],
            },
        ],
    },
}

# 令和8年第5回定例会（9月）。総務環境・福祉文教は、審査の回の記録が載ってから
COMMITTEES_0309 = {
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2026-09-10", "file": "2026-09-10_sangyou-kensetsu_ronten.txt"},
        "shinsa": {"date": "2026-09-25", "file": "2026-09-25_sangyou-kensetsu_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第73号"],
                "range": [40, 93],
                "honkaigi_line": 25,
                "source_lines": [31, 39],
                "points": ["高山市独自としてこの条例に基づく行為が行われるのかどうかの確認"],
                "discussion": {"held": False, "line": 88},
                "result_lines": [92],
            },
        ],
    },
}


# 令和7年第1回定例会（3月）。総務環境委員会・福祉文教委員会・産業建設委員会・予算決算特別委員会と特別委員会2つ（駅西・自総）
# 産業建設：論点整理の回は委員長だけ。議第19号・議第25号は論点なし。議第32〜34号の審査のあと（休憩をはさんで）376行に
# 市長の発言がある（after_lines。下書きの shinsa.after）
# 福祉文教：本会議の質疑の言葉は行の中の2つ目の文（honkaigi_shitsugi はその文だけ）。議第12号は言葉が無い（honkaigi_line は None）。
# 議第12号・議第36号は委員長のまとめに論点の言葉が無い（points は空）。議第14号の委員間討議に副委員長（○）の発言がある（409行）
# 令和8年3月の総務環境（委員長だけ）と違い、3月3日の論点整理の回に委員の ◆ と副委員長の ○ の発言がある
COMMITTEES_R7_0303 = {
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": {"date": "2025-03-03", "file": "2025-03-03_soumu-kankyou_ronten.txt"},
        "shinsa": {"date": "2025-03-11", "file": "2025-03-11_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第4号"],
                "range": [66, 118],
                "honkaigi_line": 24,
                "source_lines": [38],
                "points": [
                    "拘禁刑によります背景",
                    "そこに他の条例との、条文との関係があるのか",
                    "今後の周知",
                ],
                "discussion": {"held": False, "line": 113},
                "result_lines": [117],
            },
            {
                "bill_numbers": ["議第6号"],
                "range": [119, 157],
                "honkaigi_line": 51,
                "source_lines": [65],
                "points": [
                    "清算結了の登記日はいつ完了したのか",
                    "今後この条例の制定後の情報公開についての在り方であったり、理事者側の対応",
                    "市民への周知",
                ],
                "discussion": {"held": False, "line": 152},
                "result_lines": [156],
            },
            {
                "bill_numbers": ["議第7号"],
                "range": [162, 212],
                "honkaigi_line": 75,
                "source_lines": [86],
                "points": [
                    "管内におけます経験者のヒアリングがどうであったか",
                    "これまでの背景と、そして実態",
                    "今後この条例を制定された後の進め方",
                ],
                "discussion": {"held": False, "line": 207},
                "result_lines": [211],
            },
            {
                "bill_numbers": ["議第8号"],
                "range": [213, 312],
                "honkaigi_line": 97,
                "source_lines": [109, 110],
                "points": [
                    "この条例に関します影響額",
                    "民間との比較であったり他市との比較",
                    "制度上、ケース・バイ・ケースであろうかなと思いますが、そういったところの実態の確認をしていただいたり、また、認識の在り方",
                    "令和６年度におけます人事院勧告というようなことでの、そのあたりの背景",
                    "ラスパイレス指数の部分",
                ],
                "discussion": {"held": False, "line": 307},
                "result_lines": [311],
            },
            {
                "bill_numbers": ["議第9号"],
                "range": [313, 353],
                "honkaigi_line": 121,
                "source_lines": [135],
                "points": [
                    "全体の影響額",
                    "条文の内容の部分",
                    "今のこの改正による背景と目的",
                ],
                "discussion": {"held": False, "line": 348},
                "result_lines": [352],
            },
            {
                "bill_numbers": ["議第10号"],
                "range": [358, 431],
                "honkaigi_line": 145,
                "source_lines": [160],
                "points": [
                    "特別徴収義務者への周知",
                    "今後の宿泊税との整合性というようなことによります入湯税の徴収に対する影響としてはどのようなことがあるのか",
                    "市長が不適当と認める場合といったような表記がありますが、やはりこういった部分、税に対します公平性というような部分の視点",
                    "罰則規定、今回の改正によってかなり罰則の部分が重くなったというようなことで、市の裁量というような部分はどの程度考えてみえるのか",
                    "入湯税に関します妥当性",
                    "今後の使途について",
                ],
                "discussion": {"held": False, "line": 426},
                "result_lines": [430],
            },
            {
                "bill_numbers": ["議第20号"],
                "range": [436, 465],
                "honkaigi_line": 170,
                "source_lines": [183],
                "points": [
                    "条文の変更というようなことで条ずれの部分",
                    "今回についての背景",
                    "市内におけますバリアフリーの現状",
                ],
                "discussion": {"held": False, "line": 460},
                "result_lines": [464],
            },
            {
                "bill_numbers": ["議第5号"],
                "range": [470, 535],
                "honkaigi_line": 192,
                "source_lines": [202],
                "points": [
                    "本条例に対する部分での中身の確認",
                    "他の多目的センターの条例との比較",
                    "地域の利用される環境",
                    "使用料、施設利用の部分での現状と今後の在り方、考え方",
                ],
                "discussion": {"held": False, "line": 530},
                "result_lines": [534],
            },
            {
                "bill_numbers": ["議第27号"],
                "range": [536, 578],
                "honkaigi_line": 210,
                "source_lines": [220],
                "points": [
                    "積算時に対します見込みから補正に至った経緯",
                ],
                "discussion": {"held": False, "line": 573},
                "result_lines": [577],
            },
        ],
    },
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": {"date": "2025-03-03", "file": "2025-03-03_fukushi-bunkyou_ronten.txt"},
        "shinsa": {"date": "2025-03-12", "file": "2025-03-12_fukushi-bunkyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第12号"],
                "range": [68, 160],
                "honkaigi_line": None,
                "source_lines": [49],
                "points": [],
                "discussion": {"held": False, "line": 156},
                "result_lines": [159],
            },
            {
                "bill_numbers": ["議第13号"],
                "range": [165, 203],
                "honkaigi_line": 57,
                "source_lines": [68],
                "points": [
                    "現状と今までの評価をどうされているか",
                ],
                "discussion": {"held": False, "line": 198},
                "result_lines": [202],
            },
            {
                "bill_numbers": ["議第15号"],
                "range": [204, 253],
                "honkaigi_line": 92,
                "source_lines": [103],
                "points": [
                    "今の住宅の使用状況、今後の考え方",
                    "医療体制を今後どうされていくのか",
                ],
                "discussion": {"held": False, "line": 248},
                "result_lines": [252],
            },
            {
                "bill_numbers": ["議第31号"],
                "range": [254, 325],
                "honkaigi_line": 198,
                "source_lines": [213],
                "points": [
                    "タイミング",
                    "予想ができなかったのか",
                ],
                "discussion": {"held": False, "line": 320},
                "result_lines": [324],
            },
            {
                "bill_numbers": ["議第14号"],
                "range": [330, 423],
                "honkaigi_line": 75,
                "source_lines": [87],
                "points": [
                    "背景とかそれに対する影響",
                    "該当する人たち",
                    "医療の向上によってどう影響があるのか",
                ],
                "discussion": {"held": True, "quote_lines": [382], "range": [382, 415], "closing_line": 415},
                "result_lines": [419, 422],
            },
            {
                "bill_numbers": ["議第21号"],
                "range": [428, 493],
                "honkaigi_line": 110,
                "source_lines": [120],
                "points": [
                    "廃校後の関係の利用とか、その内容",
                    "子どもに対する状況",
                ],
                "discussion": {"held": False, "line": 488},
                "result_lines": [492],
            },
            {
                "bill_numbers": ["議第22号"],
                "range": [494, 526],
                "honkaigi_line": 127,
                "source_lines": [141],
                "points": [
                    "該当があるかどうか",
                    "その内容の影響等",
                ],
                "discussion": {"held": False, "line": 521},
                "result_lines": [525],
            },
            {
                "bill_numbers": ["議第36号"],
                "range": [527, 556],
                "honkaigi_line": 220,
                "source_lines": [229],
                "points": [],
                "discussion": {"held": False, "line": 551},
                "result_lines": [555],
            },
            {
                "bill_numbers": ["議第28号", "議第29号", "議第30号"],
                "range": [561, 667],
                "honkaigi_line": 164,
                "source_lines": [191],
                "points": [
                    "子どもたちの影響",
                    "業者への影響",
                    "もともと分かっていた内部施設の関係の内容、電気工事とか、そういう関係の観点",
                    "工期からの契約の問題",
                ],
                "discussion": {"held": False, "line": 662},
                "result_lines": [666],
            },
            {
                "bill_numbers": ["議第23号"],
                "range": [672, 713],
                "honkaigi_line": 146,
                "source_lines": [157],
                "points": [
                    "なぜ今のタイミングか",
                    "今までの活動というか、実績内容",
                ],
                "discussion": {"held": False, "line": 708},
                "result_lines": [712],
            },
            {
                "bill_numbers": ["議第37号"],
                "range": [714, 745],
                "honkaigi_line": 234,
                "source_lines": [250],
                "points": [
                    "地元のほうになかったのか",
                    "今後の運営に対するビジョンとか、どういう方向で行かれるのか",
                ],
                "discussion": {"held": False, "line": 740},
                "result_lines": [744],
            },
        ],
    },
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2025-03-03", "file": "2025-03-03_sangyou-kensetsu_ronten.txt"},
        "shinsa": {"date": "2025-03-13", "file": "2025-03-13_sangyou-kensetsu_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第11号"],
                "range": [68, 188],
                "honkaigi_line": 25,
                "source_lines": [31],
                "points": [
                    "法改正の背景ですとか経緯",
                    "手数料が増えることによる様々な影響",
                    "手数料収入と職員の事務負担の関係",
                ],
                "discussion": {"held": False, "line": 183},
                "result_lines": [187],
            },
            {
                "bill_numbers": ["議第16号"],
                "range": [193, 280],
                "honkaigi_line": 41,
                "source_lines": [47],
                "points": [
                    "新市場の経営戦略や収支",
                    "市場使用料の見直しの根拠",
                ],
                "discussion": {"held": False, "line": 275},
                "result_lines": [279],
            },
            {
                "bill_numbers": ["議第32号", "議第33号", "議第34号"],
                "range": [281, 370],
                "honkaigi_line": 57,
                "source_lines": [63],
                "points": [
                    "請負契約の変更の理由",
                    "変更金額の妥当性",
                    "積算根拠の確認",
                ],
                "discussion": {"held": False, "line": 365},
                "result_lines": [369],
                "after_lines": [376],
            },
            {
                "bill_numbers": ["議第17号"],
                "range": [381, 435],
                "honkaigi_line": 74,
                "source_lines": [80],
                "points": [
                    "経過措置の期間",
                ],
                "discussion": {"held": False, "line": 430},
                "result_lines": [434],
            },
            {
                "bill_numbers": ["議第18号"],
                "range": [440, 505],
                "honkaigi_line": 89,
                "source_lines": [95],
                "points": [
                    "廃止に至った経緯",
                    "譲渡への市の取組",
                    "廃止後の活用",
                ],
                "discussion": {"held": False, "line": 500},
                "result_lines": [504],
            },
            {
                "bill_numbers": ["議第19号"],
                "range": [510, 541],
                "honkaigi_line": 105,
                "source_lines": [111],
                "points": [],
                "discussion": {"held": False, "line": 536},
                "result_lines": [540],
            },
            {
                "bill_numbers": ["議第24号"],
                "range": [546, 612],
                "honkaigi_line": 121,
                "source_lines": [127],
                "points": [
                    "法改正の背景ですとか経緯の確認",
                    "条例改正による影響",
                    "人材確保の現状や人手不足の問題の関係",
                ],
                "discussion": {"held": False, "line": 607},
                "result_lines": [611],
            },
            {
                "bill_numbers": ["議第25号"],
                "range": [613, 641],
                "honkaigi_line": 136,
                "source_lines": [142],
                "points": [],
                "discussion": {"held": False, "line": 636},
                "result_lines": [640],
            },
        ],
    },
    # 予算決算特別委員会（3月14日・17日・18日。2026-12-11 追加）。論点整理の回が無い（"ronten": None）。形は令和8年3月と同じ。
    # 14日：補正予算の議第38・39号（158〜172行の委員長と副委員長の互選は、どの議案の範囲にも入れない）。議第38号は質疑0問で、
    # 委員間討議の申出を尋ねずに「委員間討議も省略します。」（245行）。18日：特別会計・企業会計の8件（記録の順。議案ごとに shinsa）。
    # 議第40号（当初予算。14日と17日）は款ごとの区切り（parts）で持つ
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": {"date": "2025-03-14", "file": "2025-03-14_yosan-kessan_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第38号"],
                "range": [173, 250],
                "points": [],
                "discussion": {"held": False, "line": 245},
                "result_lines": [249],
                "no_question_line": 244,
            },
            {
                "bill_numbers": ["議第39号"],
                "range": [255, 288],
                "points": [],
                "discussion": {"held": False, "line": 283},
                "result_lines": [287],
            },
            # 3月18日（特別会計・企業会計の8件）。表の並びは記録の順（41・46・42・43・44・45・47・48）
            {
                "bill_numbers": ["議第41号"],
                "shinsa": {"date": "2025-03-18", "file": "2025-03-18_yosan-kessan_shinsa.txt"},
                "range": [89, 271],
                "points": [],
                "discussion": {"held": True, "quote_lines": [242], "range": [242, 263], "closing_line": 263},
                "result_lines": [267, 270],
            },
            {
                "bill_numbers": ["議第46号"],
                "shinsa": {"date": "2025-03-18", "file": "2025-03-18_yosan-kessan_shinsa.txt"},
                "range": [272, 320],
                "points": [],
                "discussion": {"held": False, "line": 315},
                "result_lines": [319],
            },
            {
                "bill_numbers": ["議第42号"],
                "shinsa": {"date": "2025-03-18", "file": "2025-03-18_yosan-kessan_shinsa.txt"},
                "range": [325, 374],
                "points": [],
                "discussion": {"held": False, "line": 369},
                "result_lines": [373],
            },
            {
                "bill_numbers": ["議第43号"],
                "shinsa": {"date": "2025-03-18", "file": "2025-03-18_yosan-kessan_shinsa.txt"},
                "range": [379, 474],
                "points": [],
                "discussion": {"held": True, "quote_lines": [451], "range": [451, 466], "closing_line": 466},
                "result_lines": [470, 473],
            },
            {
                "bill_numbers": ["議第44号"],
                "shinsa": {"date": "2025-03-18", "file": "2025-03-18_yosan-kessan_shinsa.txt"},
                "range": [479, 657],
                "points": [],
                "discussion": {"held": False, "line": 652},
                "result_lines": [656],
            },
            {
                "bill_numbers": ["議第45号"],
                "shinsa": {"date": "2025-03-18", "file": "2025-03-18_yosan-kessan_shinsa.txt"},
                "range": [662, 718],
                "points": [],
                "discussion": {"held": False, "line": 713},
                "result_lines": [717],
            },
            {
                "bill_numbers": ["議第47号"],
                "shinsa": {"date": "2025-03-18", "file": "2025-03-18_yosan-kessan_shinsa.txt"},
                "range": [723, 790],
                "points": [],
                "discussion": {"held": False, "line": 785},
                "result_lines": [789],
            },
            {
                "bill_numbers": ["議第48号"],
                "shinsa": {"date": "2025-03-18", "file": "2025-03-18_yosan-kessan_shinsa.txt"},
                "range": [791, 899],
                "points": [],
                "discussion": {"held": False, "line": 894},
                "result_lines": [898],
            },
            # 議第40号（当初予算）。3月14日と17日の2日にまたがる。委員長が審査の方法を述べて（14日 340行）、款ごとに区切っている。
            # 令和8年の議第28号と同じ持ち方。区切り7は質疑が無い（17日 1262行。no_question_line。区切りの下書きでの持ち方は、その段階で決める）。
            # 区切り8の終わり（1373行）と区切り9の始まり（1374行）は、委員長の同じ発言の中
            {
                "bill_numbers": ["議第40号"],
                "points": [],
                "ranges": [
                    {"shinsa": YK7_0314, "range": [293, 1325]},
                    {"shinsa": YK7_0317, "range": [148, 1519]},
                ],
                "method_line": {"shinsa": YK7_0314, "line": 340},
                "overview_explanation": {"shinsa": YK7_0314, "lines": [295]},
                "parts": [
                    {"no": 1, "label": "第８款消防費", "shinsa": YK7_0314, "range": [344, 383], "open_line": 355, "close_line": 383},
                    {"no": 2, "label": "第１款議会費及び第２款総務費", "shinsa": YK7_0314, "range": [388, 802], "open_line": 482, "close_line": 802},
                    {"no": 3, "label": "第３款民生費及び第４款衛生費", "shinsa": YK7_0314, "range": [807, 1325], "open_line": 896, "close_line": 1325},
                    {"no": 4, "label": "第５款農林水産業費及び第６款商工費", "shinsa": YK7_0317, "range": [149, 761], "open_line": 226, "close_line": 761},
                    {"no": 5, "label": "第７款土木費", "shinsa": YK7_0317, "range": [766, 951], "open_line": 814, "close_line": 951},
                    {"no": 6, "label": "第９款教育費", "shinsa": YK7_0317, "range": [956, 1232], "open_line": 1013, "close_line": 1232},
                    {"no": 7, "label": "第１０款災害復旧費、第１１款公債費及び第１２款予備費", "shinsa": YK7_0317, "range": [1237, 1262], "open_line": 1260, "close_line": 1262, "no_question_line": 1262},
                    {"no": 8, "label": "歳入全款", "shinsa": YK7_0317, "range": [1267, 1373], "open_line": 1346, "close_line": 1373},
                    {"no": 9, "label": "一般会計全般", "shinsa": YK7_0317, "range": [1374, 1486], "open_line": 1374, "close_line": 1486},
                ],
                "discussion": {"held": True, "shinsa": YK7_0317, "quote_lines": [1488], "range": [1488, 1511], "closing_line": 1511},
                "result_shinsa": YK7_0317,
                "result_lines": [1515, 1518],
            },
        ],
    },
    # 特別委員会2つ（2026-12-11 追加）
    # 駅西：論点整理の回は3月5日（委員長のまとめは33行。22行・26行は進め方の言葉で sources に入れない）。審査は3月13日
    "ekinishi": {
        "name": "高山駅西地区まちづくり構想に関する特別委員会",
        "ronten": {"date": "2025-03-05", "file": "2025-03-05_ekinishi_ronten.txt"},
        "shinsa": {"date": "2025-03-13", "file": "2025-03-13_ekinishi_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第35号"],
                "range": [53, 107],
                "honkaigi_line": 25,
                "source_lines": [33],
                "points": [
                    "購入に当たっての価格が適正であったのか",
                    "その経過、さらにはその調整についてはどうであったのか",
                    "土地を購入した後の跡地利用について",
                ],
                "discussion": {"held": False, "line": 102},
                "result_lines": [106],
            },
        ],
    },
    # 自総：論点整理の回の記録が手元に無い（"ronten": None。予算決算特別委員会と同じ形。回が無かったとは確かめていない）
    "jichi-sougou": {
        "name": "自治基本条例等及び総合計画に関する特別委員会",
        "ronten": None,
        "shinsa": {"date": "2025-03-18", "file": "2025-03-18_jichi-sougou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第26号"],
                "range": [84, 224],
                "points": [],
                "discussion": {"held": False, "line": 220},
                "result_lines": [223],
            },
        ],
    },
}

# 令和7年第4回定例会（6月）（2026-12-12 追加。第28段階）。表と論点は Claude Code が記録から作った（論点は委員長のまとめの文の「、」の切れ目。字は記録のまま）
SK7_0613_RONTEN = {"date": "2025-06-13", "file": "2025-06-13_sangyou-kensetsu_ronten.txt"}
COMMITTEES_R7_0606 = {
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": {"date": "2025-06-05", "file": "2025-06-05_soumu-kankyou_ronten.txt"},
        "shinsa": {"date": "2025-06-13", "file": "2025-06-13_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第61号"],
                "range": [49, 152],
                "honkaigi_line": 29,
                "source_lines": [36],
                # 「市民税、市たばこ税の額への影響」は「、」で切ると「市民税」だけが残り、何についての論点か分からなくなるので1つにした
                "points": [
                    "改正の背景や経緯",
                    "市民税、市たばこ税の額への影響",
                    "たばこ税の市の対応",
                    "市民への周知",
                ],
                "discussion": {"held": False, "line": 147},
                "result_lines": [151],
            },
            {
                "bill_numbers": ["議第62号"],
                "range": [157, 194],
                "honkaigi_line": 46,
                "source_lines": [52],
                "points": [
                    "県の所管の変更ですとか手続について",
                ],
                "discussion": {"held": False, "line": 189},
                "result_lines": [193],
            },
            {
                "bill_numbers": ["議第64号"],
                "range": [199, 252],
                "honkaigi_line": 62,
                "source_lines": [68],
                "points": [
                    "無償譲渡をすることを市が判断した理由",
                    "町内会が市に土地を提供したときの経緯",
                    "土砂災害危険区域の関係",
                ],
                "discussion": {"held": False, "line": 247},
                "result_lines": [251],
            },
        ],
    },
    # 産業建設：論点整理は6月5日（議第63・65号）と6月13日（追加の議第68・69・70号）。審査は6月17日。
    # 議第63・68・69号は審査の日に一括（47行）。論点は2つの回のまとめ：委員会の ronten（6月5日）の議第63号の論点と、
    # ronten_more（6月13日）の議第68・69号の論点を、通しの番号で持つ（ronten_more の point_nos がどの論点か）。
    # 議第70号は、議案の ronten（6月13日）で委員会の ronten を替える
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2025-06-05", "file": "2025-06-05_sangyou-kensetsu_ronten.txt"},
        "shinsa": {"date": "2025-06-17", "file": "2025-06-17_sangyou-kensetsu_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第63号", "議第68号", "議第69号"],
                "range": [47, 226],
                "honkaigi_line": 33,
                "source_lines": [39, 40],
                "points": [
                    "今回の契約内容についての確認、入札等を含めて",
                    "今回の２億５,８５０万円ということに対する工事内容を明らかに",
                    "仮置場の考え方",
                    "最終的な残土処理の方向性",
                    "この入札における入札の内容",
                    "工事内容の確認",
                    "地元との協議の状況、また、課題",
                    "工事後の車田からの道路の利用",
                    "工事後の残土を盛り立てた後の跡地の整備の関係",
                    "錦町からの工事をしていくときの高低差の安全性の確認",
                ],
                "ronten_more": [
                    {
                        **SK7_0613_RONTEN,
                        "bill_numbers": ["議第68号", "議第69号"],
                        "honkaigi_line": 27,
                        "source_lines": [33],
                        "point_nos": [5, 6, 7, 8, 9, 10],
                    },
                ],
                "discussion": {"held": False, "line": 221},
                "result_lines": [225],
            },
            {
                "bill_numbers": ["議第65号"],
                "range": [227, 265],
                "honkaigi_line": 49,
                "source_lines": [55],
                "points": [
                    "現状及び利用実績等の確認",
                    "残地の処分の関係",
                    "残地利用の関係",
                ],
                "discussion": {"held": False, "line": 260},
                "result_lines": [264],
            },
            {
                "bill_numbers": ["議第70号"],
                "ronten": SK7_0613_RONTEN,
                "range": [266, 329],
                "honkaigi_line": 45,
                "source_lines": [52],
                "points": [
                    "ＪＲとの協定内容の確認",
                    "通行止め期間に対する安全対策でありますとか対応策",
                ],
                "discussion": {"held": False, "line": 324},
                "result_lines": [328],
            },
        ],
    },
    # 予算決算特別委員会（6月18日）。論点整理の回が無い（"ronten": None）。74〜93行の委員長・副委員長の互選は、どの議案の範囲にも入れない。
    # 議第66号の240・241行（質疑の終結と委員間討議の申出を尋ねる言葉）は、239行の〔「なし」と呼ぶ者あり〕のあとの見出しの無い委員長の言葉
    # （split_iinkai.py の CONTINUATION_AFTER_BRACKET）。議第67号は質疑0問（273行）で、申出を尋ねずに委員間討議を省略（274行）
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": {"date": "2025-06-18", "file": "2025-06-18_yosan-kessan_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第66号"],
                "range": [94, 248],
                "points": [],
                "discussion": {"held": False, "line": 243},
                "result_lines": [247],
            },
            {
                "bill_numbers": ["議第67号"],
                "range": [253, 279],
                "points": [],
                "discussion": {"held": False, "line": 274},
                "result_lines": [278],
                "no_question_line": 273,
            },
        ],
    },
}

# 令和7年第5回定例会（9月、reiwa7-09-teireikai。2026-12-12、第33段階）。表と論点は Claude Code が記録から作った。
# 論点整理は9月4日（3つの常任委員会）。委員の発言があっても、論点は委員長のまとめの文から「、」の切れ目で切り出す。
COMMITTEES_R7_0909 = {
    # 総務環境：審査は9月12日。議第79・80号は論点整理（55行）でも審査（265行）でも一括議題。
    # 議第73号は、質疑のあと委員が委員間討議を申し出て（134・136行）、討議を行い（137行）、申し出た委員が取り下げた（157行）。
    # 委員長がそれを諮り（159行）、「では、そのようにさせていただきます。」（161行）を終結の言葉とした。終結の言葉「委員間討議を終結します」は無い
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": {"date": "2025-09-04", "file": "2025-09-04_soumu-kankyou_ronten.txt"},
        "shinsa": {"date": "2025-09-12", "file": "2025-09-12_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第73号"],
                "range": [45, 168],
                "honkaigi_line": 26,
                "source_lines": [32],
                "points": [
                    "市長選と市議選の市の予算への影響額",
                ],
                "discussion": {"held": True, "quote_lines": [137], "range": [134, 161], "closing_line": 161},
                "result_lines": [167],
            },
            {
                "bill_numbers": ["議第75号"],
                "range": [169, 260],
                "honkaigi_line": 42,
                "source_lines": [48],
                # 2つ目は「これは取得者ですとか取得率等」までを1つにした（取得状況の中身の言葉）
                "points": [
                    "職員の対象の範囲",
                    "職員の育児休業の取得状況、これは取得者ですとか取得率等",
                    "育児休業等の取得の仕方ですとか手続きの関係",
                    "職場への影響と対応策",
                ],
                "discussion": {"held": False, "line": 255},
                "result_lines": [259],
            },
            {
                # 「１つは解散に伴う財産処分についてということで」「２つ目には、解散に伴う事務の継承等について」は見出しとして論点にしない
                "bill_numbers": ["議第79号", "議第80号"],
                "range": [265, 350],
                "honkaigi_line": 57,
                "source_lines": [63],
                "points": [
                    "県民ふれあい会館入居基金の額",
                    "財政調整積立金の額と高山市への配分額",
                    "軽自動車税申告書特別調査事務の内容と高山市の負担額",
                    "解散により、仮称で岐阜県軽自動車税事務共同処理協議会ができるということですので、この負担額など市への影響",
                ],
                "discussion": {"held": False, "line": 345},
                "result_lines": [349],
            },
        ],
    },
    # 福祉文教：審査は9月16日
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": {"date": "2025-09-04", "file": "2025-09-04_fukushi-bunkyou_ronten.txt"},
        "shinsa": {"date": "2025-09-16", "file": "2025-09-16_fukushi-bunkyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第74号"],
                "range": [53, 158],
                "honkaigi_line": 27,
                "source_lines": [33],
                "points": [
                    "市民に対しての影響",
                    "行政の負担とコスト",
                    "データの取扱い",
                    "セキュリティ",
                    "属性",
                    "該当者",
                    "負担",
                    "事務手続はどうなるのか",
                ],
                "discussion": {"held": False, "line": 153},
                "result_lines": [157],
            },
            {
                "bill_numbers": ["議第76号"],
                "range": [159, 195],
                "honkaigi_line": 44,
                "source_lines": [50],
                "points": [
                    "就労選択支援という新たなサービスによる市と市民への影響",
                    "運用",
                    "周知の方法",
                ],
                "discussion": {"held": False, "line": 190},
                "result_lines": [194],
            },
        ],
    },
    # 産業建設：審査は9月17日。議第77号のまとめは47・48行（46行は委員長の理解の言葉）
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2025-09-04", "file": "2025-09-04_sangyou-kensetsu_ronten.txt"},
        "shinsa": {"date": "2025-09-17", "file": "2025-09-17_sangyou-kensetsu_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第77号"],
                "range": [54, 135],
                "honkaigi_line": 26,
                "source_lines": [47, 48],
                "points": [
                    "利用者への説明",
                    "可決されてから導入までの期間が短い中でのそういった決定",
                    "条例の本文に、そういった宿泊税のことを金額を明記しないという問題",
                    "やはり払われなかった人の対応というのはどうなるのか",
                    "小人という定義",
                ],
                "discussion": {"held": False, "line": 130},
                "result_lines": [134],
            },
            {
                "bill_numbers": ["議第78号"],
                "range": [140, 205],
                "honkaigi_line": 64,
                "source_lines": [77],
                "points": [
                    "この宿泊業務の廃止ということについて、もう以前からも廃止されているけれども、それまでの経緯",
                    "なぜこのタイミングなのか",
                    "事前に予約を受けている者に対する説明というのはどうだったのか",
                    "バンガローということで、どういった点でそういった宿泊税を徴収するのか",
                    "人数の把握",
                    "市がどのように、直接関与できるのか",
                    "宿泊税を徴収することによって、やはり有効な利用ということの観点から、その方向性",
                ],
                "discussion": {"held": False, "line": 200},
                "result_lines": [204],
            },
        ],
    },
    # 予算決算特別委員会（9月22日。認第1号の9月18・19日はあとの段階）。論点整理の回が無い。記録の順に持つ（番号の順にしない）。
    # 認第2・4号は委員間討議があり、起立採決。認第3号は省略（412行）のあとに「以上で委員間討議を終結します。」（413行）がある。
    # 議第82・84・83号は質疑0問。委員間討議は、申出を尋ねずに省略を諮った（961・987・1017行）
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": {"date": "2025-09-22", "file": "2025-09-22_yosan-kessan_shinsa.txt"},
        "bills": [
            # 認第1号（一般会計決算。2026-12-13、第34段階）。9月18日と19日の2日にまたがる。委員長が審査の方法を述べて（18日 161行）、
            # 款ごとに13の区切りにしている（令和7年3月の議第40号と同じ持ち方）。label は質疑を始める委員長の言葉（open_line）の中の文字のまま
            # （161行の審査の方法の文と、説明を求める行は「歳入の」「歳出の」が付く）。区切り3・4は質疑が無い（no_question_line）。
            # 会計管理者の歳入歳出全体の説明（18日 166〜179行）は、区切り1の説明（165行からの発言）の中にあるので、overview_explanation は持たない（None）。
            # 区切り5は、質疑を終えた（384行）あと、休憩をはさんで、会計管理者の前の問いへの答え（389行）と、その答えを受けた問い（390行）と答弁（392行）がある。
            # after_close（質疑を終えたあとの行の範囲）に 389〜392 を持ち、range もそこまで広げる。late の答弁とやり取りは、after_close の中まで通す。
            # 18日の143〜158行（委員長・副委員長の互選）は範囲の外
            {
                "bill_numbers": ["認第1号"],
                "points": [],
                "ranges": [
                    {"shinsa": YK7_0918, "range": [159, 1328]},
                    {"shinsa": YK7_0919, "range": [146, 1290]},
                ],
                "method_line": {"shinsa": YK7_0918, "line": 161},
                "overview_explanation": None,
                "parts": [
                    {"no": 1, "label": "第１款市税", "shinsa": YK7_0918, "range": [164, 222], "open_line": 201, "close_line": 222},
                    {"no": 2, "label": "第２款地方譲与税から第１２款交通安全対策特別交付金まで", "shinsa": YK7_0918, "range": [223, 243], "open_line": 233, "close_line": 243},
                    {"no": 3, "label": "第１３款分担金及び負担金並びに第１４款使用料及び手数料", "shinsa": YK7_0918, "range": [248, 273], "open_line": 271, "close_line": 273, "no_question_line": 273},
                    {"no": 4, "label": "第１５款国庫支出金及び第１６款県支出金", "shinsa": YK7_0918, "range": [274, 316], "open_line": 314, "close_line": 316, "no_question_line": 316},
                    {"no": 5, "label": "第１７款財産収入から第２２款市債まで", "shinsa": YK7_0918, "range": [317, 392], "open_line": 339, "close_line": 384, "after_close": [389, 392]},
                    {"no": 6, "label": "第８款消防費", "shinsa": YK7_0918, "range": [393, 490], "open_line": 411, "close_line": 490},
                    {"no": 7, "label": "第１款議会費及び第２款総務費", "shinsa": YK7_0918, "range": [495, 955], "open_line": 629, "close_line": 955},
                    {"no": 8, "label": "第３款民生費及び第４款衛生費", "shinsa": YK7_0918, "range": [960, 1328], "open_line": 1074, "close_line": 1328},
                    {"no": 9, "label": "第５款農林水産業費及び第６款商工費", "shinsa": YK7_0919, "range": [147, 661], "open_line": 238, "close_line": 661},
                    {"no": 10, "label": "第７款土木費", "shinsa": YK7_0919, "range": [666, 751], "open_line": 708, "close_line": 751},
                    {"no": 11, "label": "第９款教育費", "shinsa": YK7_0919, "range": [756, 1050], "open_line": 810, "close_line": 1050},
                    {"no": 12, "label": "第１０款災害復旧費から第１２款予備費まで", "shinsa": YK7_0919, "range": [1055, 1085], "open_line": 1078, "close_line": 1085},
                    {"no": 13, "label": "一般会計全般", "shinsa": YK7_0919, "range": [1090, 1240], "open_line": 1090, "close_line": 1240},
                ],
                "discussion": {"held": True, "shinsa": YK7_0919, "quote_lines": [1243], "range": [1243, 1281], "closing_line": 1281},
                "result_shinsa": YK7_0919,
                "result_lines": [1285, 1288],
                # 採決のあとの1289行（委員長の言葉。2026-12-16 に chair_after へ移した）。1290行「審査を終了いたします。」と1291行「残余の審査」は進行の言葉
                "chair_after_lines": [1289],
            },
            {
                "bill_numbers": ["認第2号"],
                "range": [115, 320],
                "points": [],
                "discussion": {"held": True, "quote_lines": [273], "range": [273, 311], "closing_line": 311},
                "result_lines": [316, 319],
            },
            {"bill_numbers": ["認第7号"], "range": [321, 365], "points": [], "discussion": {"held": False, "line": 359}, "result_lines": [364]},
            {"bill_numbers": ["認第3号"], "range": [370, 419], "points": [], "discussion": {"held": False, "line": 412}, "result_lines": [418]},
            {
                "bill_numbers": ["認第4号"],
                "range": [424, 514],
                "points": [],
                "discussion": {"held": True, "quote_lines": [482], "range": [482, 505], "closing_line": 505},
                "result_lines": [510, 513],
            },
            {"bill_numbers": ["認第5号"], "range": [519, 654], "points": [], "discussion": {"held": False, "line": 647}, "result_lines": [653]},
            {"bill_numbers": ["認第6号"], "range": [659, 720], "points": [], "discussion": {"held": False, "line": 714}, "result_lines": [719]},
            {"bill_numbers": ["認第8号"], "range": [725, 778], "points": [], "discussion": {"held": False, "line": 773}, "result_lines": [777]},
            {"bill_numbers": ["認第9号"], "range": [779, 826], "points": [], "discussion": {"held": False, "line": 821}, "result_lines": [825]},
            {"bill_numbers": ["議第81号"], "range": [831, 936], "points": [], "discussion": {"held": False, "line": 931}, "result_lines": [935]},
            {"bill_numbers": ["議第82号"], "range": [941, 968], "points": [], "discussion": {"held": False, "line": 961}, "result_lines": [967], "no_question_line": 960},
            {"bill_numbers": ["議第84号"], "range": [969, 994], "points": [], "discussion": {"held": False, "line": 987}, "result_lines": [993], "no_question_line": 986},
            {"bill_numbers": ["議第83号"], "range": [999, 1024], "points": [], "discussion": {"held": False, "line": 1017}, "result_lines": [1023], "no_question_line": 1016},
            {"bill_numbers": ["議第85号"], "range": [1029, 1066], "points": [], "discussion": {"held": False, "line": 1061}, "result_lines": [1065]},
        ],
    },
}

# 令和7年第6回定例会（12月、reiwa7-12-teireikai。2026-12-13、第40段階）。表と論点は Claude Code が記録から作った。
# 論点整理は12月4日（3つの常任委員会）。論点は進行した人（産業建設は副委員長）のまとめの文から「、」と「。」の切れ目で切り出す。
# 「〜については」「〜に関しては」の見出しの言葉は、続く言葉と切ると何についてか分からなくなる所だけ、続く言葉とつないだ
SOUMU7_1217 = {"date": "2025-12-17", "file": "2025-12-17_soumu-kankyou_teisei.txt"}
COMMITTEES_R7_1212 = {
    # 総務環境：審査は12月12日（記録の順は 110、103〜105 一括、111、113）。12月17日は議第111号の答弁の訂正だけの回（下書きの late の答弁が source_date で指す）。
    # 議第103〜105号は、委員長が申出を尋ねた（347行）あと、委員が「委員間討論をしようとかということじゃない」と始めて意見を述べ（348行）、
    # 委員長がそれを申出として受けて（354行）、委員の意見を聞き（355〜357行）、「委員間討議を終結します」（362行）で終えた（9月の議第73号に近い形）
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": {"date": "2025-12-04", "file": "2025-12-04_soumu-kankyou_ronten.txt"},
        "shinsa": {"date": "2025-12-12", "file": "2025-12-12_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第110号"],
                "range": [61, 210],
                "honkaigi_line": 44,
                "source_lines": [50],
                # 「サウナ設備に関しては」「火災警報につきましては」は見出しとして論点にしない。「耐震ブレーカー」は記録の字のまま（説明は「感震ブレーカー」）
                "points": [
                    "一般サウナと簡易サウナの違い",
                    "市内の施設とか設備数",
                    "市内での火災事例の有無",
                    "耐震ブレーカーについては条例化に伴い期待される効果と普及に向けた市の考え方",
                    "条例改正に伴う市の対応方針",
                    "基準ですとか範囲",
                    "地域の見直しの有無",
                    "市民関係者への周知",
                ],
                "discussion": {"held": False, "line": 205},
                "result_lines": [209],
            },
            {
                "bill_numbers": ["議第103号", "議第104号", "議第105号"],
                "range": [215, 367],
                "honkaigi_line": 26,
                "source_lines": [32],
                # 3つ目は「これは駐車場利用料も含めますが、と対象駐車場、この関係」までを1つにした
                "points": [
                    "報酬給与改定に伴う影響額",
                    "民間との差の算定の根拠",
                    "通勤手当の対象者数、これは駐車場利用料も含めますが、と対象駐車場、この関係",
                    "人事院が掲げたこれからの公務の在り方の４つの視点に対する市の考え",
                ],
                "discussion": {"held": True, "quote_lines": [354], "range": [348, 362], "closing_line": 362},
                "result_lines": [366],
            },
            {
                "bill_numbers": ["議第111号"],
                "range": [372, 459],
                "honkaigi_line": 60,
                "source_lines": [66],
                # 「契約金額の変更、これについては」は見出しとして論点にしない。「余剰電力の…については、その経緯や期待される効果」は、切ると何の経緯か分からないので1つに
                "points": [
                    "インフレスライドと追加機器の契約金額と内訳",
                    "インフレスライドの根拠",
                    "見直しの経緯",
                    "余剰電力の系統連携に伴う追加設備導入については、その経緯や期待される効果",
                    "故障時の影響",
                    "追加設備の詳細ということで、機能ですとか耐用年数とか",
                    "採算性はどうなのか",
                ],
                "discussion": {"held": False, "line": 454},
                "result_lines": [458],
                # 12月17日の委員会で、森林・環境政策部長が12日の答弁を訂正した（39行）。1つの発言で2つの答弁（売り電・買い電の額と、回収の年数）を
                # 訂正しているので、訂正したやり取りのそれぞれに late の答弁として足し（uses 2）、source_date・source_file でその日の記録を指す。
                # 51〜75行（訂正についての質疑）は入れない
                "late_sources": [{"shinsa": SOUMU7_1217, "lines": [39], "uses": 2}],
            },
            {
                # 論点整理の74行は「第１１３号」と「議」が抜けている（記録の字のまま）
                "bill_numbers": ["議第113号"],
                "range": [464, 541],
                "honkaigi_line": 76,
                "source_lines": [82],
                "points": [
                    "パブリックコメントや県とのヒアリングで出された意見",
                    "過疎地域の計画における人への投資の考え方",
                    "計画に基づく有利な財政支援の内容",
                    "過疎計画に関する周知とか支援の在り方",
                ],
                "discussion": {"held": False, "line": 536},
                "result_lines": [540],
            },
        ],
    },
    # 福祉文教：審査は12月15日。委員間討議は、申出を求めた（120・263行）あと「申出がないようですので、それでは、採決を行います。」（122・265行）と言い、
    # 「省略します」の言葉は無い。議第114・115号は、申出を尋ねた（308行）あと、討議に触れずに「それでは、採決を行います。」（310行）と言っている。
    # 239行「（「２４０人」と呼ぶ者あり）」は発言でない行のまま
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": {"date": "2025-12-04", "file": "2025-12-04_fukushi-bunkyou_ronten.txt"},
        "shinsa": {"date": "2025-12-15", "file": "2025-12-15_fukushi-bunkyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第106号"],
                "range": [57, 126],
                "honkaigi_line": 27,
                "source_lines": [33],
                # 「今の虐待の事例ですけど、高山市内での不適切事案の実態はどうなのか」は1つにした
                "points": [
                    "現場にどんな影響があるのか",
                    "職員の配置基準が満たされているか",
                    "適正配置となっているか",
                    "目的という点で説明が不十分なのではないか",
                    "特に今後事業者向けに説明をしていくに当たりもっと分かりやすい説明が必要なのではないか",
                    "特例の一般制度化",
                    "今の虐待の事例ですけど、高山市内での不適切事案の実態はどうなのか",
                    "内部通報に頼るだけで果たしてそれでしっかりと虐待の防止ができるのか",
                ],
                "discussion": {"held": False, "line": 122},
                "result_lines": [125],
            },
            {
                "bill_numbers": ["議第107号", "議第108号"],
                "range": [127, 269],
                "honkaigi_line": 44,
                "source_lines": [50],
                # 「職員配置、乳幼児６人に…それで大丈夫なのか」「行政側、事業者側の…について」「法改正によるものだが、…なのか」は1つにした
                "points": [
                    "利用者が混乱しないように周知はしっかりされるのか",
                    "職員の配置の現状は",
                    "使い勝手や利用料金に変化はあるのか",
                    "ファミリーサポートとの違い",
                    "一時保育との違いも",
                    "どのような基準で適用が決定されるのか",
                    "職員配置、乳幼児６人に１人以上、無資格者が入ってもいいということではあるが、それで大丈夫なのか",
                    "事業者負担が増えることが考えられる手当は見合うものになるのか",
                    "行政側、事業者側の事務負担との費用対効果について",
                    "法改正によるものだが、現行の本市の制度と照らし合わせたとき本当に意義あるものなのか",
                ],
                "discussion": {"held": False, "line": 265},
                "result_lines": [268],
            },
            {
                "bill_numbers": ["議第114号", "議第115号"],
                "range": [274, 314],
                "honkaigi_line": 61,
                "source_lines": [68],
                "points": [
                    "なぜ公募なのか",
                    "直近評価や状況について",
                    "指定管理料の増額の理由や中身について",
                    "地元の要望をどの程度聞けているのか",
                    "駐車場について",
                    "庁内でその後どのような協議がなされたのか",
                ],
                "discussion": {"held": False, "line": 308},
                "result_lines": [313],
            },
        ],
    },
    # 産業建設：論点整理（12月4日）は副委員長（益田大輔）が進行した。論点は進行した副委員長のまとめの文から切り出す。審査は12月16日（委員長 小井戸真人）。
    # 議第112号は委員間討議（214〜251行。副委員長の ○ 221・224・245行も statements）と起立採決（255・258行）
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2025-12-04", "file": "2025-12-04_sangyou-kensetsu_ronten.txt"},
        "shinsa": {"date": "2025-12-16", "file": "2025-12-16_sangyou-kensetsu_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第109号"],
                "range": [52, 139],
                "honkaigi_line": 26,
                "source_lines": [32],
                "points": [
                    "改正内容の国が指定した食品のリストについて",
                    "事業者の努力義務のところも含めたコスト指標について",
                    "同じ食品でも付加価値がある場合どういう対応なのかであるとか",
                    "合理的な価格決定というのは生産者目線なのか消費者目線なのか",
                    "条例ができて変わるところはどこなのか",
                    "市の権限はどこまでなのか",
                ],
                "discussion": {"held": False, "line": 134},
                "result_lines": [138],
            },
            {
                "bill_numbers": ["議第112号"],
                "range": [144, 259],
                "honkaigi_line": 38,
                "source_lines": [44],
                "points": [
                    "予定価格の妥当性",
                    "土地所有者との話合いや工事の進捗",
                    "予定どおりいくのかどうか",
                    "残りの土地取得の進捗状況",
                    "全体の工程の中で、さらに土地の取得が必要かどうか",
                ],
                "discussion": {"held": True, "quote_lines": [214], "range": [214, 251], "closing_line": 251},
                "result_lines": [255, 258],
            },
            {
                "bill_numbers": ["議第116号"],
                "range": [264, 332],
                "honkaigi_line": 50,
                "source_lines": [56],
                # 1つ目と2つ目は、切ると言葉が途中で切れるので、「、」でつながる所を1つにした
                "points": [
                    "この施設の活用の方向性、これからの方向性、考え方であるとか",
                    "事業企画も含めて新規就農者のきっかけ、広がり、体験につながっているのかどうか",
                    "倉庫の耐震未調査の問題はどうなっているのか",
                    "農家先生が減っていることに関しての現状",
                    "採算ベースの中の指定管理料との関係",
                ],
                "discussion": {"held": False, "line": 327},
                "result_lines": [331],
            },
        ],
    },
    # 予算決算特別委員会（12月17日）。論点整理の回が無い。記録の順に持つ（117・118・120・122・119・121・123）。
    # 95〜110行（開会、委員長・副委員長の互選）は範囲の外。議第122・119・121号は質疑0問で、委員間討議は申出を尋ねずに省略（422・450・476行）
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": {"date": "2025-12-17", "file": "2025-12-17_yosan-kessan_shinsa.txt"},
        "bills": [
            {"bill_numbers": ["議第117号"], "range": [111, 318], "points": [], "discussion": {"held": False, "line": 312}, "result_lines": [317]},
            {"bill_numbers": ["議第118号"], "range": [323, 362], "points": [], "discussion": {"held": False, "line": 356}, "result_lines": [361]},
            {"bill_numbers": ["議第120号"], "range": [363, 403], "points": [], "discussion": {"held": False, "line": 397}, "result_lines": [402]},
            {"bill_numbers": ["議第122号"], "range": [404, 428], "points": [], "discussion": {"held": False, "line": 422}, "result_lines": [427], "no_question_line": 421},
            {"bill_numbers": ["議第119号"], "range": [433, 456], "points": [], "discussion": {"held": False, "line": 450}, "result_lines": [455], "no_question_line": 449},
            {"bill_numbers": ["議第121号"], "range": [457, 482], "points": [], "discussion": {"held": False, "line": 476}, "result_lines": [481], "no_question_line": 475},
            {"bill_numbers": ["議第123号"], "range": [487, 531], "points": [], "discussion": {"held": False, "line": 525}, "result_lines": [530]},
        ],
    },
}

# 令和6年第5回定例会（12月、reiwa6-12-teireikai。2026-12-16）。表と論点は Claude Code が記録から作った。
# いまは産業建設委員会の議第100号（高山市宿泊税条例）だけ。ほかの議案と委員会は、別に作っている表を、あとで足す
# （sangyou-kensetsu の bills の並びに足し、委員会を足す）。
# 議第100号は、産業建設委員会と総務環境委員会の連合審査会（12月17日）で説明と質疑をし、そのあと産業建設委員会（12月17日）で
# 質疑（0問）・委員間討議・採決をした。論点整理は、産業建設（12月5日）と総務環境（12月5日。連合審査の申出を受けることを決めた回）の2つ。
# 表の項目（この形だけ。2026-12-16 追加）:
#   ronten_more[].committee: その回の委員会の名前。これがある議案は、論点ごとに committee を持つ（委員会の回の論点は委員会の名前）
#   rengou: 連合審査会 {name, shinsa: {date, file}, range（「を議題とします」の行から質疑を終える委員長の言葉の行まで）,
#           opening_line（「本連合審査会は質疑のみとなります」の行）, closing_line（質疑を終える言葉の行）,
#           explanation（[{lines, role}]）, member_committees（委員の委員会の分け。{委員会の名前: [氏名]}）}。
#           やり取り・unmatched の行は連合審査会のファイルの行
#   skipped_explanation_line: 委員会の審査の日に、理事者の説明を省いた委員長の言葉の行
#   no_question_words_line: 委員会の審査の日に、質疑が無かった委員長の言葉の行（no_question にはしない）
#   result_not_bill: {行: kind}。results のうち、議案の結果でない採決（継続審査の採決）の行
SK6_1217 = {"date": "2024-12-17", "file": "2024-12-17_sangyou-kensetsu_shinsa.txt"}
SOUMU6_1205_RONTEN = {"date": "2024-12-05", "file": "2024-12-05_soumu-kankyou_ronten.txt"}
SOUMU6_1211_RONTEN = {"date": "2024-12-11", "file": "2024-12-11_soumu-kankyou_ronten.txt"}
COMMITTEES_R6_1212 = {
    # 令和6年第5回定例会（12月、reiwa6-12-teireikai）の総務環境委員会の表。COMMITTEES_R7_1212["soumu-kankyou"] と同じ形。
    # 論点整理は12月5日（議第105・106号。議第100号の連合審査の協議と論点整理もあるが、受け持たない）と、12月11日（追加の議第125〜127号と、議第106号のやり直し）。
    # 審査は12月13日。記録の順は 125〜127（一括。84行）、105（268行）、106（343行）（83行「レジュメの順」）。議第100号は表に入れない。
    # 委員会の ronten は12月5日（はじめの論点整理の回）。議第125〜127号は議案の ronten で12月11日に替える（令和7年6月の議第70号と同じ持ち方）。
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": SOUMU6_1205_RONTEN,
        "shinsa": {"date": "2024-12-13", "file": "2024-12-13_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                # 一括議題（84行）・一括の質疑・一括の委員間討議で、採決だけ分けた（253〜262行）。
                # 論点整理は12月11日（23行で一括議題）。41行の委員長のまとめは〔「休憩」と呼ぶ者あり〕（42行）で切れ、休憩のあと47行で言い直している。
                # まとめの全文（source_lines）は言い直した47行だけ（41行は途中で切れた言葉なので入れず、下書きの doubts に書く）。
                # 論点1は「、」で切ると「そういった部分の根拠」だけが残り、何の根拠か分からないので、前の「人勧に基づく…ので」とつないだ
                "bill_numbers": ["議第125号", "議第126号", "議第127号"],
                "ronten": SOUMU6_1211_RONTEN,
                "range": [84, 263],
                "honkaigi_line": 25,
                "source_lines": [47],
                "points": [
                    "人勧に基づくというところでありますので、そういった部分の根拠",
                    "今後進めていく部分の手順というようなところについての確認",
                    "民間との整合性はしっかりと取れているのか",
                ],
                # 委員間討議：委員長が申出を求めた（220行）あと、副委員長が意見を述べて申出とし（221行）、委員長が討議を始めた（222行）。
                # 範囲は申出の221行から（令和7年9月の議第73号と同じく、始めの言葉より前の申出の発言も statements に入る）。終結は251行
                "discussion": {"held": True, "quote_lines": [222], "range": [221, 251], "closing_line": 251},
                # 採決は分けた：253行で3件を諮り、254行〔「異議あり」〕、255行 副委員長「私は議第１２５号だけ反対させていただきます。」のあと、
                # 議第125号は起立採決（256行「起立により採決をいたします。」、259行「起立多数です。…」）、議第126・127号は異議なし（262行）。
                # 起立採決の決まり（「起立により採決します」の行と結果の行）に合わせ、256・259・262の3行を記録の順に持つ
                "result_lines": [256, 259, 262],
            },
            {
                # 論点整理は12月5日（22行で議題）。本会議の質疑は24行
                # 論点1は「やはり軟弱地盤」だけでは何を確かめるか分からないので「軟弱地盤、事前の確認が…できていたのか」を1つに。
                # 論点2は「物価スライドを見越しての契約…であったと思うが、今回どのような背景があり、そして、この補正となっていったのか」を1つに（切ると前半が論点にならない）。
                # 「というようなところの視点」「というような部分の視点」などの言い終わりは論点に入れない
                "bill_numbers": ["議第105号"],
                "range": [268, 338],
                "honkaigi_line": 24,
                "source_lines": [44],
                "points": [
                    "軟弱地盤、事前の確認がしっかりできていたのか",
                    "物価スライドを見越しての契約というようなことであったと思うが、今回どのような背景があり、そして、この補正となっていったのか",
                    "こういった部分についての今後の対応",
                    "今の請け負ってみえます工事事業者というようなところの体制の状況",
                    "変更理由について、どういったところのチェックによって、今こういった補正というような形になってきたのか",
                ],
                # 334行「申出はありませんので、それでは、採決を行います。」（「省略」の言葉が無い。令和7年12月の福祉文教と同じ扱い）
                "discussion": {"held": False, "line": 334},
                "result_lines": [337],
            },
            {
                # 論点整理が2回：12月5日（53〜95行。委員の意見 58〜82行、まとめ 85・86行）と、12月11日（55〜71行。ウェブ版市民意見交換会の意見と陳情を受けたやり直し。
                # 委員の意見は休憩中（60〜62行）で記録に無く、まとめは64行）。令和7年6月の議第63・68・69号の ronten_more の形にならう。
                # 1つ目の回（委員会の ronten）を12月5日、ronten_more を12月11日にした：6月の形は、委員会の ronten がはじめの（日の早い）論点整理の回で、
                # あとから足した回を ronten_more に持つ（変換も1つ目の回の日を ronten_date にする）。12月11日の回は、12月5日の論点整理を前提に
                # 「論点整理で確認していくことがないか」（59行）を足した回なので、あとの回にした。
                # ronten_more の bill_numbers は、この議案1件（まとまりの議案と同じ）。12月11日の回には本会議の質疑の言葉が無い（55行は議題の言葉）ので honkaigi_line は None。
                # 12月5日の論点：「今後の運営状況、これまでの運営状況の確認と今後の運営の在り方」は「今後の運営状況」だけを切り出すと
                # あとの「これまでの…」と重なるので1つに。「いわゆる自然保護、管理体制」は、直前の「運営の在り方」の言い換え（いわゆる）で、
                # 切ると「いわゆる自然保護」が残るので1つに。「自主事業、そして指定管理事業といったところのすみ分け」は1つに。
                # 86行の「市として、指定管理のガイドラインに即して、市はどのようにこれまでチェックして、管理監督をしてきたのか」は1つに。
                # 12月11日の論点：64行の3つの「〜いただきたいと思いますし」の切れ目で3つ。1つ目は「、」で切ると何ができていたのかが分からないので1つに
                "bill_numbers": ["議第106号"],
                "range": [343, 480],
                "honkaigi_line": 55,
                "source_lines": [85, 86],
                "points": [
                    "事業シートを含みます評価というような部分の確認",
                    "今後の運営状況、これまでの運営状況の確認と今後の運営の在り方",
                    "いわゆる自然保護、管理体制",
                    "自主事業、そして指定管理事業といったところのすみ分け",
                    "指定管理料の増額の部分",
                    "市として、指定管理のガイドラインに即して、市はどのようにこれまでチェックして、管理監督をしてきたのか",
                    "これまでの市の指導であったり管理といったところの部分、そういった指定管理を預けるに至るまでのそういった部分、しっかりと責任を持ってできていたのか",
                    "今後そういった運営がしっかりできていくのか",
                    "これまでの市の対応も含めて、今後の市の対応",
                ],
                "ronten_more": [
                    {
                        **SOUMU6_1211_RONTEN,
                        "bill_numbers": ["議第106号"],
                        "honkaigi_line": None,
                        "source_lines": [64],
                        "point_nos": [7, 8, 9],
                    },
                ],
                "discussion": {"held": False, "line": 475},
                # 480行「以上で第１０６号の審査を終了いたします。」は「議」が無い（記録の字のまま。範囲の終わり）
                "result_lines": [479],
            },
        ],
    },
    # 福祉文教委員会（令和6年12月定例会）。論点整理は12月5日、審査は12月16日（委員長 榎隆司。坂下美千代委員は12月16日は欠席、13行）。
    # 範囲は「を議題とします」の行から「審査を終了します」の行まで。記録の順は 99、101、104、107〜113 一括（98行「レジュメの順」）。
    # 107〜113 は論点整理の回（89行）も審査の回（266行）も「一括議題」で、質疑・委員間討議の申出（336行）・採決（340〜342行）も一括なので、まとまりで1つ。
    # 委員間討議は、どの議案も申出を尋ねたあと「申出がないようですので、委員間討議を省略します。」（130・169・256行）、
    # 107〜113 は「…省略いたします。」（338行）。討議の範囲は無い。
    # 本会議の質疑の言葉は、どの議案も議案の説明と同じ行の中の2つ目の文「本会議における質疑はありませんでした。」（22・45・63・90行）。
    # 論点は、委員長のまとめの文から、論点の事柄の部分を記録の字のまま切り出した（令和7年3月の福祉文教（同じ委員長）の切り方にならう）。
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": {"date": "2024-12-05", "file": "2024-12-05_fukushi-bunkyou_ronten.txt"},
        "shinsa": {"date": "2024-12-16", "file": "2024-12-16_fukushi-bunkyou_shinsa.txt"},
        "bills": [
            {
                "bill_numbers": ["議第99号"],
                "range": [99, 135],
                "honkaigi_line": 22,
                # 36行（休憩のあとのまとめ）。「この議案については」「進めていただきたい」は進め方の言葉なので、事柄の部分だけを論点にした
                "source_lines": [36],
                "points": [
                    "時期とかタイミングの問題",
                ],
                "discussion": {"held": False, "line": 130},
                "result_lines": [134],
            },
            {
                "bill_numbers": ["議第101号"],
                "range": [140, 174],
                "honkaigi_line": 45,
                # 55行。「場所とか、いろいろな問題がありますけれども」は、委員長が触れたうえで「運営方針、それから今後の体制も含めて」を
                # 論点にしている（51〜52行で委員が場所のことは論点にしたくないと言っている）ので、論点にしない
                "source_lines": [55],
                "points": [
                    "運営方針",
                    "今後の体制も含めてどう考えているのか",
                ],
                "discussion": {"held": False, "line": 169},
                "result_lines": [173],
            },
            {
                "bill_numbers": ["議第104号"],
                "range": [179, 261],
                "honkaigi_line": 63,
                # 78行。2つ目の論点は「その中にも、…契約された内容か」を1つにした（「その中にも」は1つ目の論点を受ける言葉なので外した）。
                # 「スタック」は記録の字のまま。3つ目は「空調の問題」を受けた「それも」が分からなくなるので、前の句から1つにした。
                # 2文目の「その木下さんの群像については、また聞いていただいてもいいのかなというふうに思います。」は、
                # 1文目の「というふうな論点でお願いしたい」の外にあるので論点にしない（下書きの doubts に書く）
                "source_lines": [78],
                "points": [
                    "入札の状況というか内容",
                    "今までのスタックの状況とか、いろいろなところでどんどん変わっていくものですから、そこをしっかり踏まえて契約された内容か",
                    "今は空調の問題がありますけれども、それもしっかりと後づけでもできる仕様になっているのか",
                ],
                "discussion": {"held": False, "line": 256},
                "result_lines": [260],
            },
            {
                "bill_numbers": ["議第107号", "議第108号", "議第109号", "議第110号", "議第111号", "議第112号", "議第113号"],
                "range": [266, 343],
                "honkaigi_line": 90,
                # 109行。「という観点から、それから」「についてを論点にして」の切れ目で2つ
                "source_lines": [109],
                "points": [
                    "利用者の人数、そういう動向が今後どうなっていくのか",
                    "指定管理料の変化の内容",
                ],
                "discussion": {"held": False, "line": 338},
                "result_lines": [342],
            },
        ],
    },
    # 産業建設：論点整理は12月5日、審査は12月17日（連合審査会のあと）
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2024-12-05", "file": "2024-12-05_sangyou-kensetsu_ronten.txt"},
        "shinsa": SK6_1217,
        "bills": [
            {
                # 論点整理（12月5日）：連合審査会の申入れを決めた言葉（37・38・40行。39行は〔「異議なし」と呼ぶ者あり〕）と、
                # 委員長のまとめ（53行「８つの論点」）。本会議の質疑の言葉は44行（45〜47行に続くが、行は44行の全文）。
                # 総務環境の回（12月5日）：申出を受けることを決めた言葉（146・148行）と、委員長のまとめ（181行）。本会議の質疑は152行。
                # 2つの委員会で同じことを言っている論点があっても、1つにまとめない
                "bill_numbers": ["議第100号"],
                "range": [83, 182],
                "honkaigi_line": 44,
                "source_lines": [37, 38, 40, 53],
                "points": [
                    "宿泊税の使途や配分決定方法の関係",
                    "観光ビジョンの策定について",
                    "観光を活用した持続可能な地域づくりを支える体制の支援、組織運営体制の関係",
                    "税率と税収の精査について",
                    "要望、陳情、パブリックコメント等の市民意見の対応ですとか反映について",
                    "事業者、宿泊者、市民への丁寧な説明や情報提供",
                    "入湯税の使い道も含めて入湯税はどうなるのかということについて",
                    "宿泊税徴収システム改修等の行政支援について",
                    "宿泊税の設定の背景",
                    "使途との在り方",
                    "宿泊税導入に対する意義",
                    "課税に対する意義",
                    "納税に対します徴収、その適正なフローの確認",
                    "宿泊事業者等への理解が進んでいるのか",
                    "入湯税というこれまでの法定目的税というような部分があったわけですが、そういったところの再度確認",
                    "入湯税との差別化ができているのか",
                    "県であり、近隣の自治体との関連",
                ],
                "ronten_more": [
                    {
                        "date": "2024-12-05",
                        "file": "2024-12-05_soumu-kankyou_ronten.txt",
                        "committee": "総務環境委員会",
                        "bill_numbers": ["議第100号"],
                        "honkaigi_line": 152,
                        "source_lines": [146, 148, 181],
                        "point_nos": [9, 10, 11, 12, 13, 14, 15, 16, 17],
                    },
                ],
                # 連合審査会（12月17日）。説明は54行（54〜94行）、質疑は98〜484行（休憩 291〜294行）、質疑を終える言葉は487行。
                # 委員の委員会の分け：渡辺甚一（議長）は産業建設として数える。片野晶子は連合審査会でも副委員長（○ の問い）
                "rengou": {
                    "name": "産業建設委員会総務環境委員会連合審査会",
                    "shinsa": {"date": "2024-12-17", "file": "2024-12-17_rengou_shinsa.txt"},
                    "range": [52, 487],
                    "opening_line": 51,
                    "closing_line": 487,
                    "explanation": [{"lines": [54], "role": "飛騨高山プロモーション戦略部長"}],
                    "member_committees": {
                        "産業建設委員会": ["西本泰輝", "片野晶子", "丸山純平", "中村匠郎", "渡辺甚一", "中筬博之", "松山篤夫", "水門義昭"],
                        "総務環境委員会": ["石原正裕", "上嶋希代子", "戸田柳平", "平戸芳文", "伊東寿充", "西田稔", "岩垣和彦", "車戸明良"],
                    },
                },
                # 産業建設委員会（12月17日）：説明を省いた言葉（84行）、質疑が無かった言葉（87行）。
                # 委員間討議は、副委員長が申し出て理由（継続審査の意見）を述べ（90〜94行）、委員長が討議を始めた（95・96行）。
                # 休憩（97〜100行）のあと101行から討議、170行で終結。継続審査の採決（172・174行）は否決、原案の採決（178・181行）は起立多数
                "skipped_explanation_line": 84,
                "no_question_words_line": 87,
                "discussion": {"held": True, "quote_lines": [95, 96], "range": [90, 170], "closing_line": 170},
                "result_lines": [172, 174, 178, 181],
                "result_not_bill": {172: "継続審査の採決", 174: "継続審査の採決"},
            },
            # ここから、議第100号のほかの議案（記録の順：102、103、114〜120 一括）
            {
                # 論点整理 62〜72行。審査 187〜263行（186行の休憩を解く言葉の発言の中の187行「次に、事件２、…を議題とします。」から）
                "bill_numbers": ["議第102号"],
                "range": [187, 263],
                "honkaigi_line": 63,
                "source_lines": [69],
                # 「法改正の背景ですとか」の「ですとか」は外した（令和7年9月の「利用者への説明であるとか」と同じ）。
                # 「事業者のメリット、デメリット」は、切ると「デメリット」だけで何のことか分からないので1つにした。
                # 「対象となる企業の確認といった方法で審査を進めてまいりたい」の「といった方法で…」は進め方の言葉なので外した
                "points": [
                    "法改正の背景",
                    "事業者のメリット、デメリット",
                    "対象となる企業の確認",
                ],
                "discussion": {"held": False, "line": 258},
                "result_lines": [262],
            },
            {
                # 論点整理 73〜83行。審査 268〜298行
                "bill_numbers": ["議第103号"],
                "range": [268, 298],
                "honkaigi_line": 74,
                "source_lines": [80],
                # 「入札の執行状況ですとか発注者としての現場管理」は「、」で切れていないので1つ（令和7年12月の「基準ですとか範囲」と同じ）。
                # 「それから工事の内容等につきまして」は「それから」「につきまして」を外した。「そういったことにつきまして審査を進めて…」は進め方の言葉
                "points": [
                    "入札の執行状況ですとか発注者としての現場管理",
                    "工事の内容等",
                ],
                "discussion": {"held": False, "line": 293},
                "result_lines": [297],
            },
            {
                # 論点整理 84〜96行（96行の終わりの言葉は見出しの無い行。切り分けで発言でない行（other）になった）。審査 303〜409行。
                # 説明は3人の部長（305 農政部長、312 飛騨高山プロモーション戦略部長、319 都市政策部長）。採決は一括
                "bill_numbers": ["議第114号", "議第115号", "議第116号", "議第117号", "議第118号", "議第119号", "議第120号"],
                "range": [303, 409],
                "honkaigi_line": 85,
                "source_lines": [91],
                # 「それから、他の委員会にも議案が上がっておりますので、そういったところの論点との関係も踏まえて審査を進めて…」は、
                # 審査の進め方の言葉（ほかの委員会の論点との関係も踏まえて進める）とみて論点にしない（下書きの doubts に書く）
                "points": [
                    "指定管理料について物価高騰の関係ですとか額の増額などについてどうなのか",
                ],
                "discussion": {"held": False, "line": 404},
                "result_lines": [408],
            },
        ],
    },
    # 予算決算特別委員会（令和6年12月18日）。論点整理の回が無い（前の会期の予算決算と同じく ronten は None）。
    # 委員長は渡辺甚一（議長）。出席者の一覧（6行）が委員長、89・92行の見出しは「議長」、95行（互選で決まった）から「委員長」。
    # 89〜104行（開会、委員長・副委員長の互選）は範囲の外。範囲は「を議題とします」の行から採決の結果の行まで
    # （この日の記録には議案ごとの「審査を終了します」の言葉が無い）。
    # 記録の順に持つ（121・128・122・129・132・123・130・131。番号の順ではない）。
    # 議第128号は委員間討議（349〜376行。申出は346〔「委員長」〕・347・348〔「はい」〕、上嶋希代子 ◆8・小井戸真人 ◆5）と起立採決（380・383行）。
    # 議第122号は、申出を尋ねずに「委員間討議はないと思いますので」（420行）。議第129・132・123・130・131号は質疑0問で、
    # 申出を尋ねずに「委員間討議も省略します。」（450・475・499・527・551行）。
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": {"date": "2024-12-18", "file": "2024-12-18_yosan-kessan_shinsa.txt"},
        "bills": [
            {"bill_numbers": ["議第121号"], "range": [105, 259], "points": [], "discussion": {"held": False, "line": 255}, "result_lines": [259]},
            {
                "bill_numbers": ["議第128号"],
                "range": [260, 383],
                "points": [],
                # 討議の範囲は、討議を始める言葉（349行）から終結の言葉（376行）まで。345〜348行の申出のやり取りは範囲の外（◆ は無い）
                "discussion": {"held": True, "quote_lines": [349], "range": [349, 376], "closing_line": 376},
                "result_lines": [380, 383],
            },
            # 420行「本案の採決に当たって、委員間討議はないと思いますので、よろしくお願いします。」（申出を尋ねていない）
            {"bill_numbers": ["議第122号"], "range": [388, 425], "points": [], "discussion": {"held": False, "line": 420}, "result_lines": [425]},
            {"bill_numbers": ["議第129号"], "range": [426, 454], "points": [], "discussion": {"held": False, "line": 450}, "result_lines": [454], "no_question_line": 449},
            {"bill_numbers": ["議第132号"], "range": [455, 480], "points": [], "discussion": {"held": False, "line": 475}, "result_lines": [480], "no_question_line": 474},
            {"bill_numbers": ["議第123号"], "range": [481, 504], "points": [], "discussion": {"held": False, "line": 499}, "result_lines": [504], "no_question_line": 498},
            {"bill_numbers": ["議第130号"], "range": [509, 531], "points": [], "discussion": {"held": False, "line": 527}, "result_lines": [531], "no_question_line": 526},
            {"bill_numbers": ["議第131号"], "range": [532, 555], "points": [], "discussion": {"held": False, "line": 551}, "result_lines": [555], "no_question_line": 550},
        ],
    },
}

# 令和6年第4回定例会（9月、reiwa6-09-teireikai）。表と論点は Claude Code が記録から作った。
# 論点整理は9月5日（3つの常任委員会）。論点は委員長のまとめの文から、論点の事柄の部分を記録の字のまま「、」と「。」の切れ目で
# 切り出す。切ると何についてか分からない所は続く言葉とつなぐ。「というような部分の視点」「という観点から」などの言い終わりと、
# 進め方の言葉（「そこら辺を含めて質疑させていただく」など）は論点に入れない。
# 範囲は「を議題とします」の行から「審査を終了します」の行まで（その言葉が無い予算決算の議案は採決の結果の行まで）。
YK6_0919 = {"date": "2024-09-19", "file": "2024-09-19_yosan-kessan_shinsa.txt"}
YK6_0920 = {"date": "2024-09-20", "file": "2024-09-20_yosan-kessan_shinsa.txt"}
FB6_1011_RONTEN = {"date": "2024-10-11", "file": "2024-10-11_fukushi-bunkyou_ronten.txt"}
FB6_1018 = {"date": "2024-10-18", "file": "2024-10-18_fukushi-bunkyou_shinsa.txt"}
COMMITTEES_R6_0909 = {
    # 総務環境：論点整理は9月5日、審査は9月13日。議第90号の1件。
    # 9月5日の委員の意見は休憩中（26〜27行、午前9時29分〜36分）で記録に無く、29行で委員長がまとめた（30行は進め方の言葉）。
    # 本会議では議第90号に除斥があった（第1号 510行）が、この委員会の記録には除斥の言葉が無い（委員でない議員の除斥）
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": {"date": "2024-09-05", "file": "2024-09-05_soumu-kankyou_ronten.txt"},
        "shinsa": {"date": "2024-09-13", "file": "2024-09-13_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                # 29行。1つ目は「今後、土地であり、また金額についても、どのような流れ、…どのように進めていくのか」を1つに
                # （「、」で切ると「今後」「土地であり」が何のことか分からない）。「というような部分の視点であったり」
                # 「というような部分であったり」「というようなことをまた確認いただく…」は言い終わりなので入れない
                "bill_numbers": ["議第90号"],
                "range": [45, 123],
                "honkaigi_line": 23,
                "source_lines": [29],
                "points": [
                    "今後、土地であり、また金額についても、どのような流れ、そしてまた活用をどのように進めていくのか",
                    "これまでの経緯を踏まえた再確認",
                    "市民の皆様方からどのような御意見が寄せられておったのか",
                ],
                "discussion": {"held": False, "line": 118},
                "result_lines": [122],
            },
        ],
    },
    # 福祉文教：論点整理は9月5日、審査は9月17日（記録の順 81、82、83、85、86、87、88・89 一括）。議第97・98号（一括）は
    # 9月26日の本会議で付託され、同じ日に閉会中の継続審査になった（第5号 309〜315行）。論点整理は10月11日、審査は10月18日。
    # 議案の ronten・shinsa で替える（令和7年6月の議第70号、3月の予算決算の18日の議案と同じ持ち方）。
    # 9月5日の意見は記録の上で順に述べた（休憩中ではない）。委員の意見のあとに委員長がまとめる形で、まとめの行は議案ごとに1つ
    # （88・89 は3つ）。委員間討議は、議第81号が「じゃ、申出がないようということで。」（130行。「省略」の言葉が無い。令和6年12月の
    # 総務環境 議第105号の334行と同じ扱い）、ほかは「申出がないようですので、委員間討議を省略（いた）します。」。
    # 本会議の質疑の言葉は、23行「本議会における質疑はありませんでした。」（「本会議」でなく「本議会」。記録の字のまま）、
    # 51行「本会議における質問はありませんでした。」、73行「本会議における質問が１議員からありました。…」（行の全文）
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": {"date": "2024-09-05", "file": "2024-09-05_fukushi-bunkyou_ronten.txt"},
        "shinsa": {"date": "2024-09-17", "file": "2024-09-17_fukushi-bunkyou_shinsa.txt"},
        "bills": [
            {
                # 9月5日 21〜48行。37行（38〜42行は休憩と「先ほどまとめさせていただいた方向で」の進め方の言葉）。
                # 頭の「今、」は外した。「そこら辺を含めて質疑させていただく」は進め方の言葉。審査 79〜135行
                "bill_numbers": ["議第81号"],
                "range": [79, 135],
                "honkaigi_line": 23,
                "source_lines": [37],
                "points": [
                    "これに該当する人数",
                    "影響する人数",
                    "産後ケアの実施の影響",
                    "子育て支援につながる",
                    "マイナカードを持っていない人の影響",
                ],
                "discussion": {"held": False, "line": 130},
                "result_lines": [134],
            },
            {
                # 9月5日 49〜70行。61行「改正に伴う影響、それから該当が何人みえるかという論点で」。審査 140〜169行
                "bill_numbers": ["議第82号"],
                "range": [140, 169],
                "honkaigi_line": 51,
                "source_lines": [61],
                "points": [
                    "改正に伴う影響",
                    "該当が何人みえるか",
                ],
                "discussion": {"held": False, "line": 164},
                "result_lines": [168],
            },
            {
                # 9月5日 71〜107行。委員の意見（76〜97行）のあと、98行は「意見をありがとうございました。ちょっと休憩させてもらいます。」だけで、
                # まとめは休憩（99〜100行）のあとの102行（103〔「異議なし」〕、104行で決定）。頭の「主に」は外した。
                # 2つ目は「医療機関、薬局も含めての連携」を「、」で切ると「医療機関」だけが残るので1つに。
                # 3つ目は「それの周知方法、利用方法」の「それの」が前の「住民の方で…不安を持ってみえる方」を受けるので、つないで1つに
                # （「利用方法」だけを切り出すと何の利用方法か分からない）。「についての角度から議論していただく」は言い終わり。
                # 73行の本会議の質問の中身（マイナ保険証の登録者数など）は論点にしない。審査 174〜221行
                "bill_numbers": ["議第83号"],
                "range": [174, 221],
                "honkaigi_line": 73,
                "source_lines": [102],
                "points": [
                    "マイナンバーカードとの関連事項",
                    "医療機関、薬局も含めての連携をどのようにされているのか",
                    "住民の方でかなり不安を持ってみえる方がありますので、それの周知方法、利用方法",
                ],
                "discussion": {"held": False, "line": 216},
                "result_lines": [220],
            },
            {
                # 9月5日 108〜136行。まとめは127行だけ（128行は〔「異議なし」〕、130行は進め方の言葉）。
                # 1つ目は「秋神研修センターについては」と切ると「今までの利用状況」が何のことか分からないので1つに。
                # 「秋神研修センターについてはそういう形でということで」は区切りの言葉なので入れない。
                # 4つ目は「公民館の管理については、…と思うんですけど、利用制限」を1つに（「とかそういう観点で…」は言い終わり）。
                # 「そういうニーズがどのようなものがあるのか」と「キッチンカー含めてですけど、そういうニーズ」は「、それから」の切れ目で2つ。審査 226〜298行
                "bill_numbers": ["議第85号"],
                "range": [226, 298],
                "honkaigi_line": 110,
                "source_lines": [127],
                "points": [
                    "秋神研修センターについては、今までの利用状況",
                    "後の利用",
                    "今までの使っていた機能がどうで、それがどう移行されていくのか",
                    "公民館の管理については、今までの物品販売とかいろいろな形もされていたと思うんですけど、利用制限",
                    "そういうニーズがどのようなものがあるのか",
                    "キッチンカー含めてですけど、そういうニーズ",
                ],
                "discussion": {"held": False, "line": 293},
                "result_lines": [297],
            },
            {
                # 9月5日 137〜161行。153行「皆さんの意見の抜粋ですが、」のあと「、それから」の切れ目で4つ。
                # 「の観点から」「という観点から」「についての観点から」は言い終わりなので外した。
                # 150行は議会事務局長が倉田委員の問い（売店の許可）に答えた言葉で、論点にしない。審査 303〜367行
                "bill_numbers": ["議第86号"],
                "range": [303, 367],
                "honkaigi_line": 139,
                "source_lines": [153],
                "points": [
                    "ネーミングライツの関係",
                    "料金体系",
                    "スポーツ施設プラス公園",
                    "指定管理への移行の在り方",
                ],
                "discussion": {"held": False, "line": 362},
                "result_lines": [366],
            },
            {
                # 9月5日 162〜182行。177行。頭の「ビッグアリーナについては、」は議案の名前なので外した。
                # 「についての関連から質疑をする」は言い終わり。審査 368〜405行
                "bill_numbers": ["議第87号"],
                "range": [368, 405],
                "honkaigi_line": 164,
                "source_lines": [177],
                "points": [
                    "夏も含めて温度管理についてどのようにされていくのか",
                    "物品販売",
                ],
                "discussion": {"held": False, "line": 400},
                "result_lines": [404],
            },
            {
                # 9月5日 183〜244行（183行で一括議題）。まとめは214・215・216行（217・219行は〔「異議なし」〕）。
                # 214行：「ただ受入れだけの問題じゃなくて、そういうふうなのを含めた形で聞いて確認したい。」は、前の論点の聞き方の言葉なので入れない。
                # 「先ほどの何が問題があって…」の「先ほどの」は外した。
                # 215行：「土地というか土の軟弱土というか、そういうのがあったんやけど、もともと検査するときに…把握できなかったのかとか、それの経緯」
                # は「それの経緯」が前を受けるので1つに。「残土の処理の跡地へ持っていったところで、川があるということで、川への影響」も1つに。
                # 「一応問題が出てくると思うんですが、そんなような角度で質問していく」は言い終わり。
                # 216行：「いろいろな契約の在り方についても質問がありましたけど、それを含めて質問していただければ」の「契約の在り方」。
                # 191行は委員長が坂下委員の意見に経緯を述べた言葉（まとめではない）。
                # 現地調査と委員派遣の話（220〜243行。9月13日に大八グラウンドの現地調査、240〜243行で委員派遣の承認要求を委員長に一任）は
                # 論点にしない。審査の日の411行「去る１３日に現地調査を行いましたので、それを踏まえて審査をお願いしたい」。現地調査の記録は手元に無い。
                # 審査 410〜475行。採決は一括（472〜474行。「議第８８号及び８９号」と後ろに「議第」が無いのは記録の字のまま）
                "bill_numbers": ["議第88号", "議第89号"],
                "range": [410, 475],
                "honkaigi_line": 185,
                "source_lines": [214, 215, 216],
                "points": [
                    "無償から有償に変わった",
                    "無償受入体制からどういうふうに変わってきた",
                    "何が問題があってそういうふうに変わったか",
                    "土地というか土の軟弱土というか、そういうのがあったんやけど、もともと検査するときにそこら辺は把握できなかったのかとか、それの経緯",
                    "残土の処分に至った経緯",
                    "緊急を要したのかどうか",
                    "工事の工期に影響はなかったのか",
                    "残土の処理の跡地へ持っていったところで、川があるということで、川への影響",
                    "増水したときの残土の削り",
                    "いろいろな契約の在り方",
                ],
                "discussion": {"held": False, "line": 470},
                "result_lines": [474],
            },
            {
                # 閉会中の継続審査（9月26日 第5号 309〜315行）。論点整理は10月11日（20行「閉会中の継続審査となりました、追認議案２件」、
                # 22行で一括議題）、審査は10月18日（43行「事件１、閉会中の継続審査について。」、46行「一括議案とします」は記録の字のまま）。
                # 委員長報告と議決は12月定例会（2024-12-02 第1号 192〜217行）。
                # 10月11日：意見は記録の上で順に述べた（29〜48行。36・38行は委員長が倉田委員の問いに答えた言葉）。休憩（50〜51行）のあと53行で
                # 委員長がまとめ、57行で終了。そのあと58行で委員長が「審査当日は、継続審査につながるような質疑を…」と言いかけ、
                # 59〜60行で議会事務局長が「今の議案はもう継続審査の議案なので」と訂正を申し出て、61行で委員長が「決議などにつながるような、
                # 委員間討議ですべき重要な論点があると考える委員は、委員間討議の申出を」と訂正した。58〜61行は論点のまとめの外なので
                # source_lines に入れない（下書きの doubts に書く）。
                # 53行の論点：1つ目は「今までの経緯、特に…移行の内容」を1つに（「特に」は経緯の中身）。3つ目は「ほかの事業でも…なかったのか、
                # 特に消耗品関係のものはなかったのか」を1つに（「、そういう論点。」は言い終わり）。5つ目は「デジタル化について、先ほどコストダウンの
                # 話もしましたけれども、掛図の問題もそういう問題になっていかないか」を1つに。6つ目は「ＤＸのデジタル教科書の扱いというか、活用方法」を1つに
                # （言い直し）。7つ目と8つ目は「保管と利用形態についても、どういう保管がされているのか」と「例えば、財産なので財産目録をつくるとか、
                # …そういう管理の仕方」（「について、主に論点として質問していただく」は言い終わり）。
                # 10月18日：説明は教育委員会事務局長が2件まとめて（48〜64行）、質疑 66〜177行。委員間討議は、委員長が申出を求めた（178行）あと
                # 小井戸委員が意見を述べて申出とし（179行）、委員長が「委員間討議したいという申出がありました」と討議を始めた（180行）。
                # 範囲は申出の179行から（令和6年12月の総務環境 議第125〜127号の221行と同じ）。終結は200行。
                # 採決（202〜204行）のあと、205〜206行で委員長が理事者に申し添えた（範囲の中。○ なので数には入らない）。継続審査の印はあとで足す
                "bill_numbers": ["議第97号", "議第98号"],
                "ronten": FB6_1011_RONTEN,
                "shinsa": FB6_1018,
                # 閉会中の継続審査（shinsa.keizoku。2026-12-16 追加）：9月26日の本会議で継続審査に決した言葉（第5号 315行）、
                # 委員長が継続審査であることを述べた言葉（10月11日 20行、10月18日 44行）、本会議の採決（令和6年第5回定例会、12月2日 第1号 217行）
                "keizoku": {
                    "decision": {"date": "2024-09-26", "file": "2024-09-26_dai5gou.txt", "line": 315},
                    "chair_words": [
                        {"date": "2024-10-11", "file": "2024-10-11_fukushi-bunkyou_ronten.txt", "line": 20},
                        {"date": "2024-10-18", "file": "2024-10-18_fukushi-bunkyou_shinsa.txt", "line": 44},
                    ],
                    "vote": {"date": "2024-12-02", "session": "令和6年第5回定例会", "file": "2024-12-02_dai1gou.txt", "line": 217},
                },
                "range": [46, 207],
                "honkaigi_line": 25,
                "source_lines": [53],
                "points": [
                    "今までの経緯、特に平成２７年、令和２年、令和６年の移行の内容",
                    "デジタルの分で上がった分の詳細な中身",
                    "ほかの事業でもそういうものはなかったのか、特に消耗品関係のものはなかったのか",
                    "伝票をつくるときにチェック体制はどうなっているのか",
                    "デジタル化について、先ほどコストダウンの話もしましたけれども、掛図の問題もそういう問題になっていかないか",
                    "ＤＸのデジタル教科書の扱いというか、活用方法",
                    "保管と利用形態についても、どういう保管がされているのか",
                    "例えば、財産なので財産目録をつくるとか、そういうことはあると思うんですけれども、そういう管理の仕方",
                ],
                "discussion": {"held": True, "quote_lines": [180], "range": [179, 200], "closing_line": 200},
                "result_lines": [204],
                # 採決のあとの委員長の申し添え（205・206行。理事者への言葉）。207行「審査を終了します。」は進行の言葉なので入れない
                "chair_after_lines": [205, 206],
            },
        ],
    },
    # 産業建設：論点整理は9月5日（19行「建設委員会を開会します。」は「産業」が無い。記録の字のまま）、審査は9月18日。議第84号の1件。
    # 9月5日の論点の意見は休憩中（26〜27行、午前9時30分〜44分）で記録に無く、29〜33行で委員長が4つの論点をまとめた（29・34行は前後の言葉）。
    # 37行の水門委員の発言は現地調査（サイクリングロード）についてで、論点のまとめではない
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2024-09-05", "file": "2024-09-05_sangyou-kensetsu_ronten.txt"},
        "shinsa": {"date": "2024-09-18", "file": "2024-09-18_sangyou-kensetsu_shinsa.txt"},
        "bills": [
            {
                # 本会議の質疑の言葉は23行の2つ目の文「本会議における質疑はありませんでした。」。
                # 30行：「今回のこういった経緯とか指定管理とする効果」は「、」で切れていないので1つ。「課題、マイナス面」は言い直しなので1つ。
                # 「についてひとつ論点として伺いたいということ」は言い終わり。
                # 31行：「別条例で管理するということですけれども、ほかの都市公園で…ないのか」は、切ると何のことか分からないので1つ。
                # 32行：「施設の複合化とか多機能化というのは、…こういったことで使い勝手は悪くならないか」を1つ（「というような御心配」は言い終わり）。
                # 33行：「年間を通じて…ですけれども、その一体管理、水辺空間も含めたその辺は、指定管理になるとどういった管理になるのか」を1つ。
                # 審査 51〜151行
                "bill_numbers": ["議第84号"],
                "range": [51, 151],
                "honkaigi_line": 23,
                "source_lines": [30, 31, 32, 33],
                "points": [
                    "今回のこういった経緯とか指定管理とする効果",
                    "課題、マイナス面",
                    "別条例で管理するということですけれども、ほかの都市公園で体育施設が併設されている都市公園はないのか",
                    "どのような場合に都市公園を別条例で管理することとなるのか",
                    "施設の複合化とか多機能化というのは、これからの課題としてあるんですけれども、こういったことで使い勝手は悪くならないか",
                    "年間を通じて市民に利用していただきたいということですけれども、その一体管理、水辺空間も含めたその辺は、指定管理になるとどういった管理になるのか",
                ],
                "discussion": {"held": False, "line": 146},
                "result_lines": [150],
            },
        ],
    },
    # 予算決算特別委員会（9月19・20日は認第1号、24日は特別会計の決算と補正予算）。論点整理の回が無い。記録の順に持つ（番号の順にしない）。
    # 委員長は渡辺甚一（議長）。9月19日 141〜156行は委員長・副委員長の互選で範囲の外（令和6年12月の12月18日 89〜104行と同じ形）。
    # 24日の記録の順は 認第2・7・3・4・5・6・8・9号、議第91・92号（どれも1件ずつ議題）。113行は「開議」（ほかの日は「開会」）。
    # 認第2号は委員間討議（219〜239行）と起立採決（243・246行）。議第91号は委員間討議（891〜923行）。議第92号は質疑0問で、
    # 申出を尋ねずに「委員間討議も省略します。」（951行）。「本案の採択に当たって」（279・340・518・572行）は記録の字のまま
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": {"date": "2024-09-24", "file": "2024-09-24_yosan-kessan_shinsa.txt"},
        "bills": [
            # 認第1号（一般会計決算）。9月19日と20日の2日にまたがる。委員長が審査の方法を述べて（19日 159行）、款ごとに13の区切りにしている
            # （令和7年9月の認第1号と同じ持ち方）。range は説明を求める行から質疑を終結する行まで。label は質疑を始める委員長の言葉
            # （open_line。「ただいま説明のありました…について、御質疑はありませんか。」）の中の字のまま。説明を求める行とは字が違う所がある：
            # 区切り1は162行「歳入の第１款市税」、区切り2は241行「第２款地方譲与税から第１２款交通安全対策特別交付金についてまで」、
            # 区切り6は456行「支出の第８款消防費」（159行の方法の文は「歳出の第８款消防費」）、区切り7は566行「歳出の第１款議会費及び第２款総務費」。
            # 区切り12は、委員長の言葉（998行・1020行、159行の方法の文も）が「第１０款公債費から第１２款災害復旧費まで」で、
            # 財務部長の説明（999行）は「第１０款公債費及び第１１款予備費について」と名前が違う（label は委員長の言葉の字のまま）。
            # 区切り13（一般会計全般）は説明が無く、1038行「次に、一般会計全般について御質疑はありませんか。」が質疑を始める言葉（range の始めも1038行）。
            # 会計管理者の歳入歳出全体の説明（19日 167行「市税の前に、歳入歳出全体の説明をさせていただきます。」〜）は、区切り1の説明（163行からの発言）の
            # 中にあるので、overview_explanation は持たない（None）。
            # 質疑を終えたあとの答え・問い（after_close）・質疑の無い区切り（no_question_line）は無い。ただし20日 1107〜1108行の建設部長の
            # 「先ほどの中筬委員の御質問についてのお答え」は、区切り12（中筬委員の問い 1021〜1026行、災害復旧工事の受注者負担）への答えが、
            # 区切り13の中（質疑終結 1109行の直前）に入っている（下書きでは区切り13の範囲の行として扱い、どう持つかを doubts に書く）。
            # 区切り7は質疑を始める言葉（728行）のすぐあとに昼の休憩（729〜731行）があり、最初の問いは733行。
            # 19日 1445〜1447行（残余は明日、散会）、20日 143〜144行（開会、もう一度議題にする言葉）は区切りの外
            {
                "bill_numbers": ["認第1号"],
                "points": [],
                "ranges": [
                    {"shinsa": YK6_0919, "range": [157, 1444]},
                    {"shinsa": YK6_0920, "range": [144, 1133]},
                ],
                "method_line": {"shinsa": YK6_0919, "line": 159},
                "overview_explanation": None,
                "parts": [
                    {"no": 1, "label": "第１款市税", "shinsa": YK6_0919, "range": [162, 240], "open_line": 199, "close_line": 240},
                    {"no": 2, "label": "第２款地方譲与税から第１２款交通安全対策特別交付金まで", "shinsa": YK6_0919, "range": [241, 260], "open_line": 251, "close_line": 260},
                    {"no": 3, "label": "第１３款分担金及び負担金並びに第１４款使用料及び手数料", "shinsa": YK6_0919, "range": [265, 302], "open_line": 291, "close_line": 302},
                    {"no": 4, "label": "第１５款国庫支出金及び第１６款県支出金", "shinsa": YK6_0919, "range": [303, 355], "open_line": 344, "close_line": 355},
                    {"no": 5, "label": "第１７款財産収入から第２２款市債まで", "shinsa": YK6_0919, "range": [356, 451], "open_line": 380, "close_line": 451},
                    {"no": 6, "label": "第８款消防費", "shinsa": YK6_0919, "range": [456, 561], "open_line": 474, "close_line": 561},
                    {"no": 7, "label": "第１款議会費及び第２款総務費", "shinsa": YK6_0919, "range": [566, 1144], "open_line": 728, "close_line": 1144},
                    {"no": 8, "label": "第３款民生費及び第４款衛生費", "shinsa": YK6_0919, "range": [1149, 1444], "open_line": 1271, "close_line": 1444},
                    {"no": 9, "label": "第５款農林水産業費及び第６款商工費", "shinsa": YK6_0920, "range": [145, 564], "open_line": 236, "close_line": 564},
                    {"no": 10, "label": "第７款土木費", "shinsa": YK6_0920, "range": [569, 660], "open_line": 602, "close_line": 660},
                    {"no": 11, "label": "第９款教育費", "shinsa": YK6_0920, "range": [665, 993], "open_line": 716, "close_line": 993},
                    {"no": 12, "label": "第１０款公債費から第１２款災害復旧費まで", "shinsa": YK6_0920, "range": [998, 1033], "open_line": 1020, "close_line": 1033},
                    {"no": 13, "label": "一般会計全般", "shinsa": YK6_0920, "range": [1038, 1109], "open_line": 1038, "close_line": 1109},
                ],
                # 委員間討議：1110行で申出を求め（「採決」でなく「採択に当たって」。記録の字のまま）、倉田委員がそのまま意見を述べて申出とした（1111行）。
                # 委員長の「申出がありましたので」の言葉は無く、1112行「ただいまの倉田委員の発言について確認したいことや、また御意見等はございますか。」を
                # 始めの言葉にした。範囲は申出の1111行から（令和6年12月の総務環境 議第125〜127号の221・222行と同じ形）。
                # 休憩（1124〜1127行、午後5時27分〜39分）をはさみ、1128行で終結を諮り、1130行「以上で委員間討議を終結します。」
                "discussion": {"held": True, "shinsa": YK6_0920, "quote_lines": [1112], "range": [1111, 1130], "closing_line": 1130},
                # 採決は異議なし（1131〜1133行。起立ではない）。結果の行は1133行だけ（「異議なしと認めます。よって、…決しました。」が1行）。
                # 採決のあとの1134行は委員長が理事者に「しっかり精度のある予算にしていただきたいという御意見があったことを付け加えておきます」と
                # 申し添えた言葉（下の chair_after_lines）。この日の記録には
                # 「審査を終了します」の言葉が無いので、20日の range は採決の結果の1133行まで。1136行「散会します。」と1137行「閉会」は合わない
                "result_shinsa": YK6_0920,
                "result_lines": [1133],
                # 採決のあとの1134行（委員長の申し添え）は chair_after_lines（2026-12-16。全体のファイルの shinsa.chair_after）。1135行「残余の審査」は進行の言葉
                "chair_after_lines": [1134],
            },
            {
                # 委員間討議：217行で申出を求め、218〔「委員長」と呼ぶ者あり〕、219行「申出がありましたので、これより委員間討議を行います。」。
                # 220行で坂下委員に理由を求め、221〜234行で討議（休憩 225〜228行）、237行で終結を諮り、239行で終結。
                # 採決は起立（241行で諮り、242〔「異議あり」〕、243行「起立によって採決します。」、246行「起立多数であります。…」）
                "bill_numbers": ["認第2号"],
                "range": [115, 246],
                "points": [],
                "discussion": {"held": True, "quote_lines": [219], "range": [219, 239], "closing_line": 239},
                "result_lines": [243, 246],
            },
            {"bill_numbers": ["認第7号"], "range": [247, 285], "points": [], "discussion": {"held": False, "line": 281}, "result_lines": [285]},
            {"bill_numbers": ["認第3号"], "range": [290, 346], "points": [], "discussion": {"held": False, "line": 342}, "result_lines": [346]},
            {"bill_numbers": ["認第4号"], "range": [351, 405], "points": [], "discussion": {"held": False, "line": 401}, "result_lines": [405]},
            # 520行「ないようですので、委員間討議を省略します。」（「申出が」が無い）。521行「これより採択を行いたい」は記録の字のまま
            {"bill_numbers": ["認第5号"], "range": [410, 524], "points": [], "discussion": {"held": False, "line": 520}, "result_lines": [524]},
            {"bill_numbers": ["認第6号"], "range": [529, 578], "points": [], "discussion": {"held": False, "line": 574}, "result_lines": [578]},
            {"bill_numbers": ["認第8号"], "range": [583, 648], "points": [], "discussion": {"held": False, "line": 644}, "result_lines": [648]},
            {"bill_numbers": ["認第9号"], "range": [649, 727], "points": [], "discussion": {"held": False, "line": 723}, "result_lines": [727]},
            {
                # 委員間討議：889行で申出を求め、890〔挙手する者あり〕、891行「申出がありましたので、これより委員間討議を行います。」。
                # 892行で倉田委員に理由を求め、893〜916行で討議（休憩 901〜904・917〜920行）、921行で諮り、923行で終結。採決は異議なし（925〜927行）。
                # 採決のあとの928行は委員長が理事者に「当初予算の積算の精度をしっかり高めていただきたいということや、
                # 市民や議会へ丁寧な説明を行っていただくというところを申し添えておきます。」と言った言葉（表に持つ形が無いので、ここに書くだけ）。
                # 929行「以上で、事件９、議第９１号…を終わります。」があるので、range はそこまで
                "bill_numbers": ["議第91号"],
                "range": [732, 929],
                "points": [],
                "discussion": {"held": True, "quote_lines": [891], "range": [891, 923], "closing_line": 923},
                "result_lines": [927],
                # 採決のあとの委員長の申し添え（928行。理事者への言葉）。929行「以上で、…を終わります。」は進行の言葉なので入れない
                "chair_after_lines": [928],
            },
            # 質疑0問（948行で質疑を求め、949〔「なし」〕、950行で終結）。申出を尋ねずに「委員間討議も省略します。」（951行）
            {"bill_numbers": ["議第92号"], "range": [934, 955], "points": [], "discussion": {"held": False, "line": 951}, "result_lines": [955], "no_question_line": 950},
        ],
    },
}

# 令和6年6月定例会（令和6年第3回定例会）
YK6_0618 = {"date": "2024-06-18", "file": "2024-06-18_yosan-kessan_shinsa.txt"}
COMMITTEES_R6_0606 = {
    # 総務環境：論点整理は6月4日、審査は6月13日（記録の順 75、70、77。論点整理の回の順は 70、75、77）。
    # 6月4日の委員の意見は、どの議案も休憩中（議第70号 25〜27行 午前9時28分〜35分、議第75号 38〜40行 9時37分〜45分、
    # 議第77号 51〜53行 9時47分〜58分）で記録に無く（委員の ◆ は0）、委員長のまとめ（29・42・55行）だけがある
    # （令和6年9月の総務環境 9月5日の議第90号と同じ）。論点整理の回の範囲は 70：21〜33、75：34〜46、77：47〜59。
    # まとめの文は終わりが審査の進め方の言葉（「といった方法で審査を進めて…よろしいでしょうか」）につながっている。論点は、論点を並べている所までを
    # 「、」の切れ目で切り出す（どこで切ったかは議案ごとに書く）。
    # 6月13日は、出席の欄に「（副議長）山腰恵一」（14行）と、傍聴議員 坂下美千代（15行）がある（名簿のくせは直さない）。
    # 委員間討議はどれも「申出がないようですので、委員間討議を省略いたします。」
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": {"date": "2024-06-04", "file": "2024-06-04_soumu-kankyou_ronten.txt"},
        "shinsa": {"date": "2024-06-13", "file": "2024-06-13_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                # 6月4日 34〜46行、まとめは42行。「ただいま御意見がありましたとおり、」は前置き。「…今後進めていく上でのスケジュール」までを論点にし、
                # 「といったところが皆様方からいただいた論点ではなかったかなと思っておりますが、といったような方法で審査を進めても…」は言い終わり・進め方。
                # 1つ目は「での部分であったり」を外した。4つ目は「１０年後」だけでは何のことか分からないので「、」をまたいで1つに。
                # 「というようなこと」「というような部分」は言い終わりなので外した。
                # 2つ目の「１８億円といった予算への妥当性」は字のまま（数字を直さない。何の額かを足さない）。
                # 6月13日 94行（平戸委員「トータルで１８億５,９００万円」）、95行（消防署長「全て建築も含んだ総事業費」）、104・107行（伊東委員）。
                # 審査 53〜145行（53行で議題、144行で結果、145行「以上で議第７５号の審査を終了いたします。」）
                "bill_numbers": ["議第75号"],
                "range": [53, 145],
                "honkaigi_line": 36,
                "source_lines": [42],
                "points": [
                    "機能向上",
                    "１８億円といった予算への妥当性",
                    "今後の運用の在り方",
                    "１０年後、更新を迎えるに当たってのそういった部分での想定",
                    "計画的な財政運営をどうするのか",
                    "今後進めていく上でのスケジュール",
                ],
                "discussion": {"held": False, "line": 140},
                "result_lines": [144],
            },
            {
                # 6月4日 21〜33行、まとめは29行。「本案につきましては、ただいま御意見がありましたように、」は前置き。
                # 「…どういったシステムであったのか」までを論点にし、「というようなことを、また論点として審議、審査していただきたいなということを
                # 思っております。といった方法で審査を進めてまいりたいと思いますが、よろしいでしょうか。」は言い終わり・進め方（29行は2文）。
                # 「というような部分」「といった部分」「といった部分の御確認であったり」は言い終わりなので外した。
                # 4つ目は頭の「こういった」を外し、「といった部分の実態」の「実態」は論点の中身なので残した。
                # 5つ目の「そういったところの、」は前の論点（公益信託による寄附金の控除）を受けるので、つないで1つに。
                # 審査 150〜198行（150行で議題、197行で結果、198行「以上で、議第７０号の審査を終了いたします。」）
                "bill_numbers": ["議第70号"],
                "range": [150, 198],
                "honkaigi_line": 23,
                "source_lines": [29],
                "points": [
                    "周知について",
                    "法改正に伴う背景",
                    "各全体像",
                    "公益信託による寄附金の控除の見直しといった部分の実態",
                    "そういったところの、どういったシステムであったのか",
                ],
                "discussion": {"held": False, "line": 193},
                "result_lines": [197],
            },
            {
                # 6月4日 47〜59行、まとめは55行。「本件につきましては、ただいま御意見ありました」は前置き。
                # 「…その根拠」までを論点にし、「といったところをまた１つ論点というようなことにさせていただきたいと思いますが、といったような方法で
                # 審査を進めてまいりたいと思いますが、よろしいでしょうか。」は言い終わり・進め方。
                # 「であったり」「といった部分」「の部分であったり」「といったものがあればというようなこと」は言い終わりなので外した。
                # 6つ目は「その根拠」が前の「これまでの土地取得に対します理由」を受けるので、つないで1つに。
                # 50行で委員長が「令和６年２月１６日の委員会で報告がありました…議論も踏まえて」と述べている（論点にはしない）。
                # 委員会の記録に除斥の言葉は無い（6月13日の出席の欄の9人は委員で、除斥の対象ではない）。
                # 審査 203〜261行（203行で議題、260行で結果、261行「以上で、議第７７号の審査を終了いたします。」）
                "bill_numbers": ["議第77号"],
                "range": [203, 261],
                "honkaigi_line": 49,
                "source_lines": [55],
                "points": [
                    "解散時期の妥当性",
                    "スケジュール",
                    "代位弁済等に関わる見通し",
                    "市民への分かりやすい周知",
                    "将来展望",
                    "これまでの土地取得に対します理由、その根拠",
                ],
                "discussion": {"held": False, "line": 256},
                "result_lines": [260],
            },
        ],
    },
    # 福祉文教：論点整理は6月4日、審査は6月14日（記録の順 69、73、71、72、74、76。論点整理の回の順は 69、71、72、73、74、76）。
    # 6月4日の意見は記録の上で順に述べた（休憩中ではない）。委員の ◆ のあとに副委員長（水野千惠子）の ○ の意見があり、そのあと委員長がまとめる形。
    # 論点整理の回の議案の範囲は 69：21〜49、71：50〜78、72：79〜99、73：100〜131、74：132〜168、76：169〜190（191〜193行は全体の締め）。
    # 議案の外の委員の ◆ 8つ（214・216・218・220・222・224・225・246行）は所管事務の調査（194行から）で、議案の範囲に入るものは無い。
    # 山腰恵一（副議長）は福祉文教の委員（6月4日 11行、出席の欄の委員の並びの中に「（副議長）」）。
    # 本会議の質疑の言葉は、23行「本会議における質疑については、特にありませんでした。」、ほかは「本会議における質疑はありませんでした。」。
    # 委員間討議は議第76号だけ（坂下委員の申出）。ほかは「申出がないようですので、委員間討議を省略（いた）します。」
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": {"date": "2024-06-04", "file": "2024-06-04_fukushi-bunkyou_ronten.txt"},
        "shinsa": {"date": "2024-06-14", "file": "2024-06-14_fukushi-bunkyou_shinsa.txt"},
        "bills": [
            {
                # 6月4日 21〜49行。委員の意見 27〜38行、副委員長 40行「私もないです。」。まとめは41行。
                # 「今お聞きしますと、」は前置き。「ということと」「という形と」は言い終わり。「それから、あとは、」は切れ目の言葉。
                # 3つ目は記録の字のまま「進学から就学に」（委員の意見 28・35・37行は「就職」。字を直さない）。
                # 「もろもろあると思うので、その辺を聞きたいということで、特にはないでしょうか。」は言い終わり。42〜43行は進め方の言葉。
                # 審査 51〜113行
                "bill_numbers": ["議第69号"],
                "range": [51, 113],
                "honkaigi_line": 23,
                "source_lines": [41],
                "points": [
                    "現状",
                    "困窮とか貧困にあえいでいる人たちのサポート",
                    "進学から就学になったいろいろな条件等",
                ],
                "discussion": {"held": False, "line": 108},
                "result_lines": [112],
            },
            {
                # 6月4日 100〜131行。委員の意見 104〜117行（113〜117行は倉田委員の問いと委員長の言葉。118〜120行は休憩）、
                # 副委員長 122行。まとめは126行（2文）。
                # 1つ目は「非常勤を常勤扱いにするということを、…それの対応というか、本当に確保できるのか」を1つに
                # （「本当に確保できるのか」だけでは何を確保するのか分からない）。「という問題」は言い終わり。
                # 3つ目は2文目の「いろいろな形で今人材不足から影響すること」（「を聞いていただければいいのかなというふうに考えます」は言い終わり）。
                # 審査 114〜157行
                "bill_numbers": ["議第73号"],
                "range": [114, 157],
                "honkaigi_line": 102,
                "source_lines": [126],
                "points": [
                    "非常勤を常勤扱いにするということを、そもそも人員不足、それから人材不足から出てきている問題ということもあるものですが、それの対応というか、本当に確保できるのか",
                    "人材育成に向けてどのように取り組んでいくのか",
                    "いろいろな形で今人材不足から影響すること",
                ],
                "discussion": {"held": False, "line": 152},
                "result_lines": [156],
            },
            {
                # 6月4日 50〜78行。委員の意見 55〜65行、副委員長 66〜68行。まとめは71行。
                # 「今皆さんの意見を聞かせていただくと、一応」は前置き。「のところと」は言い終わり。
                # 「いろいろなことがあると思いますけど、その辺の考え」は前に並べたことをまとめる言葉なので入れない。
                # 5つ目は「高山市として、今後それに対する安全対策をどのように考えていかれるのか」を1つに
                # （「というような論点で進めていただければと思いますが、よろしいでしょうか。」は言い終わり・進め方）。
                # 73行（具体的な園のことを聞いてもよい）は進め方の言葉。審査 162〜216行
                "bill_numbers": ["議第71号"],
                "range": [162, 216],
                "honkaigi_line": 52,
                "source_lines": [71],
                "points": [
                    "現状",
                    "ヒューマンエラー",
                    "高齢化によるドライバーの問題",
                    "目視の問題",
                    "高山市として、今後それに対する安全対策をどのように考えていかれるのか",
                ],
                "discussion": {"held": False, "line": 211},
                "result_lines": [215],
            },
            {
                # 6月4日 79〜99行。委員の意見 83〜90行、副委員長 91〜92行。まとめは94行。
                # 「影響はないということなんだけど、実際、」は前置きとして外した。「とか」は言い終わり。
                # 3つ目は頭の「それに」を外した（「というところを論点にして聞きたいということ」は言い終わり）。
                # 4つ目は頭の「当然」を外し、「３歳未満も含めて、本当にそれで対応できるのかどうか」を1つに。
                # 95行は〔「なし」と呼ぶ者あり〕（「異議なし」でない。記録の字のまま）。審査 217〜279行
                "bill_numbers": ["議第72号"],
                "range": [217, 279],
                "honkaigi_line": 81,
                "source_lines": [94],
                "points": [
                    "現場の人数の割り振り",
                    "この人数を算定した根拠",
                    "本当に影響がないかどうか",
                    "３歳未満も含めて、本当にそれで対応できるのかどうか",
                ],
                "discussion": {"held": False, "line": 274},
                "result_lines": [278],
            },
            {
                # 6月4日 132〜168行。委員の意見 136〜144行、副委員長 145〜146行。まとめは147行と149行（147行の終わりは
                # 「あと倉田さんが言われた、もともとの設計の……。」で途中で切れ、148行の倉田委員の言い直しのあと、149行「修復の内容という形で。」）。
                # 147行：「もう」「実際、」を外した。「というのと」「ということも踏まえてお聞きしたいという話があったと思いますし」は言い終わり。
                # 3つ目「舗装のほうも含めて重要な案件があったのかというその内訳」と4つ目「７２０万円の内訳」は「、」の切れ目で2つ。
                # 「７２０万円」は字のまま（145行の副委員長の意見は「７２８万円」。数字を直さない）。
                # 「あと倉田さんが言われた、もともとの設計の……。」は途中で切れて人の名前を含むので論点にしない（149行が言い直し）。
                # 155〜165行は現地調査の要否のやり取り（行わない）。審査 284〜333行
                "bill_numbers": ["議第74号"],
                "range": [284, 333],
                "honkaigi_line": 134,
                "source_lines": [147, 149],
                "points": [
                    "最初から分かっていなかったのか",
                    "視察に行ったときに、あのときにはもう分かっていなかったのか",
                    "舗装のほうも含めて重要な案件があったのかというその内訳",
                    "７２０万円の内訳",
                    "修復の内容",
                ],
                "discussion": {"held": False, "line": 328},
                "result_lines": [332],
            },
            {
                # 6月4日 169〜190行。委員の意見 173〜182行、副委員長 183〜184行。まとめは185・186行。
                # 176行の坂下委員の言葉「ここでは反対しないんですが、でも保険証をなくすというのは反対なので…」は、論点整理の回の発言（範囲の中）。
                # 論点のまとめには入っていない（下書きの側で irregular に書く）。181行の小井戸委員も国のやり方への疑問を述べている。
                # 185行：1つ目は「マイナンバーカードの利用状況、発行状況」を1つに（「発行状況」だけでは何の発行状況か分からない）。
                # 「聞きたいと言われたというふうに思います。」は言い終わり。
                # 186行：「あとは、」を外した。「課題に対する周知方法」の「もあると思うんですけれども、その辺についても確認したいという御意見だったと
                # 思いますが、そのほうで進めていただくということでよろしいでしょうか。」は言い終わり・進め方。
                # 審査 338〜426行。
                # 委員間討議：388行で申出を求め、389〔発言する者あり〕、390行「他にありますでしょうか。」、391行「申出がありましたので、
                # これより委員間討議を行います。」（390〜392行は委員長の1つの発言）、392行で坂下委員に理由を求め、393〜409行で討議
                # （話したのは 坂下 393・倉田 395・小井戸 398・益田 399・沼津 401・山腰 402・副委員長 水野 403（○）・坂下 406・倉田 409。
                # 394・405・408行は委員長）、休憩（410〜413行）、415行で終結を諮り、418行「それでは、以上で委員間討議を終結いたします。」。
                # 副委員長の ○（403行）は statements に入れる（委員間討議の中の副委員長の発言の決まり。check も討議の所の ◆ と副委員長の ○ を数える）。
                # 409行の倉田委員の言葉は委員長への確認で、休憩に入った（休憩中のことは記録に無い）。
                # 採決は起立（420行で諮り、421〔「異議あり」と呼ぶ者あり〕（名前は無い）、422行「起立により採決します。」、423行、424〔賛成者起立〕、
                # 425行「起立多数です。よって、…決しました。」。令和6年9月の認第2号と同じ形）。誰が賛成・反対かは記録に無い
                "bill_numbers": ["議第76号"],
                "range": [338, 426],
                "honkaigi_line": 171,
                "source_lines": [185, 186],
                "points": [
                    "マイナンバーカードの利用状況、発行状況",
                    "改正に伴う影響がどのようになるのか",
                    "周知がどのように進められるのか",
                    "課題に対する周知方法",
                ],
                "discussion": {"held": True, "quote_lines": [391], "range": [391, 418], "closing_line": 418},
                "result_lines": [422, 425],
            },
        ],
    },
    # 予算決算特別委員会（6月18日）。論点整理の回が無い（"ronten": None）。記録の順に持つ（番号の順にしない）：議第78・80・79号。
    # 87行は「開議」。88〜103行（議長が開会、委員長の互選で渡辺甚一（議長）、副委員長の指名で山腰恵一）は範囲の外。
    # 範囲は「を議題とします」の行から「審査を終了します」の行まで。どの議案も質疑があり（質疑0問の議案は無い）、委員間討議は
    # 「申出がないようですので、委員間討議を省略します。」、採決は異議なし
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": YK6_0618,
        "bills": [
            # 一般会計補正予算（第3号）。104行で議題、242行で結果、243行「以上で議第７８号の審査を終了します。」
            {"bill_numbers": ["議第78号"], "range": [104, 243], "points": [], "discussion": {"held": False, "line": 238}, "result_lines": [242]},
            # 一般会計補正予算（第4号。予備費）。6月10日の追加上程の議案で、説明と質疑が同じ日（この日）。244行で議題、295行で結果、296行で終了
            {"bill_numbers": ["議第80号"], "range": [244, 296], "points": [], "discussion": {"held": False, "line": 291}, "result_lines": [295]},
            # 国民健康保険事業特別会計補正予算（第2号）。301行で議題、342行で結果、343行で終了。
            # 330行で委員長が「そのほかございますか。」のあと331行「先ほどの答弁はできますか。」と促し、332行で医療政策課長が
            # 片野委員の最初の問い（319行。予防接種健康被害救済制度の認定件数）に答えた（320行の医療保健部長「今この場面では把握して
            # おりませんので、少しお時間をいただきたい」のあとの答え。休憩は無い）。
            # 範囲の中で、問いと離れた答弁（下書きで、どのやり取りの答弁にするかを書く）
            {"bill_numbers": ["議第79号"], "range": [301, 343], "points": [], "discussion": {"held": False, "line": 338}, "result_lines": [342]},
        ],
    },
}


# 令和6年第1回定例会（3月、reiwa6-03-teireikai）（2026-12-17 追加。第16段階）。表と論点は Claude Code が記録から作った
# （論点は委員長のまとめの文の「、」の切れ目。字は記録のまま）。付託の数：総務環境7、福祉文教13、産業建設12、予算決算特別14（46件）。
# 範囲・討議・起立は「委員会の下調べ_令和6年3月.md」と記録で確かめた。表の並びは記録の順。
YK6_0319 = {"date": "2024-03-19", "file": "2024-03-19_yosan-kessan_shinsa.txt"}
YK6_0321 = {"date": "2024-03-21", "file": "2024-03-21_yosan-kessan_shinsa.txt"}
YK6_0322 = {"date": "2024-03-22", "file": "2024-03-22_yosan-kessan_shinsa.txt"}
SK6_0318 = {"date": "2024-03-18", "file": "2024-03-18_sangyou-kensetsu_shinsa.txt"}
COMMITTEES_R6_0303 = {
    # 総務環境：論点整理は3月6日（委員の意見はどの議案も休憩中で記録に無く、委員長のまとめだけ。議第3号の77行の伊東委員の ◆ は
    # 審査の進め方の言葉）。審査は3月14日（記録の順 9、2、3、4、5、8、7）。14日の出席の欄に「議長」（14行）と傍聴議員3人（15〜17行）。
    # 議第4号は委員間討議（申出は371行の上嶋委員。「申し出ます」の言葉は無く理由をそのまま述べる）と起立採決（388・391行）。
    # 359行で一度質疑を終えたあと、360〔「先ほどの答弁、回答」〕、362行 伊東委員、365行 市民課長が前の答弁を補う（下書きで late）、369行で改めて終える
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": {"date": "2024-03-06", "file": "2024-03-06_soumu-kankyou_ronten.txt"},
        "shinsa": {"date": "2024-03-14", "file": "2024-03-14_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                # 3月6日 22〜40行、まとめは30〜32行（33行は「大きく言えば、この３つくらいに…」の進め方の言葉）。
                # 31行の2つ目は頭の「または」を残した（字のまま）。審査 62〜105行
                "bill_numbers": ["議第9号"],
                "range": [62, 105],
                "honkaigi_line": 24,
                "source_lines": [30, 31, 32],
                "points": [
                    "目的と背景",
                    "市内には該当物件はあるのかないのか",
                    "またはできる見込みは想定されるのか",
                    "業務の、このようなできた場合の業務体制はしっかり整っているのか",
                    "市内の事業者に影響はあるのか",
                    "その金額の妥当性や法律についても、合わせてどのような影響があるか",
                ],
                "discussion": {"held": False, "line": 100},
                "result_lines": [104],
            },
            {
                # 3月6日 41〜58行、まとめは49〜50行。50行の「その内容については、どういう内容かは、…住民の監査請求の件かもしれないし」は
                # 2点目の補いなので論点にしない。審査 110〜167行
                "bill_numbers": ["議第2号"],
                "range": [110, 167],
                "honkaigi_line": 43,
                "source_lines": [49, 50],
                "points": [
                    "なぜ改正をしたかというような内容、すなわち何で条ずれが起きたのか",
                    "その内容についてはどのようになっているか",
                    "行政運営上どのような影響がこのことにあるのか",
                ],
                "discussion": {"held": False, "line": 162},
                "result_lines": [166],
            },
            {
                # 3月6日 60〜86行。本会議の質疑あり（62〜65行。62行「本会議における質疑はありました。」を honkaigi_line にする。
                # 令和6年12月の総務環境 152行と同じ）。まとめは71〜73行と、それを言い直した74〜76行。論点は言い直し（74〜76行）から切り出す。
                # 78行の「社会福祉協議会のこと」は論点のまとめに入れていない。審査 172〜276行
                "bill_numbers": ["議第3号"],
                "range": [172, 276],
                "honkaigi_line": 62,
                "source_lines": [74, 75, 76],
                "points": [
                    "今回の見直しの狙い、課題はどういうふうになって見直ししたのか",
                    "年齢範囲がしっかり分かる、どんな範囲なのか",
                    "こども政策の方向性はどういうふうになっているのか",
                    "教育委員会との連携",
                    "こども家庭センターと発達支援センターの違い",
                    "これで医療保健の推進はできるのか",
                    "医療政策の方向性というものをどのように考えているのか",
                    "国民年金課というものの意図と、どのようなことの政策をしようとしているのか",
                ],
                "discussion": {"held": False, "line": 271},
                "result_lines": [275],
            },
            {
                # 3月6日 87〜107行、まとめは95〜98行。審査 281〜392行。
                # 委員間討議：370行で申出を尋ね、371〜372行 上嶋委員（申出の理由）、373〜375行 委員長「原案のとおり可決すべきものと決してよいか悪いか、
                # これを基軸に委員間討議を行います。」、376〜381行（岩垣・伊東・石原・戸田・平戸）、384行で終結。
                # 起立：386行で諮り、387〔「異議あり」〕、388行「起立によりまして採決を行います。」、391行「起立多数です。」
                "bill_numbers": ["議第4号"],
                "range": [281, 392],
                "honkaigi_line": 89,
                "source_lines": [95, 96, 97, 98],
                "points": [
                    "市民生活の影響はどうなるか",
                    "行政業務の影響はどうなるか",
                    "その方法は、マイナンバーを含めた、どのような給付とか、いろいろなことの業務をする場合の考えか",
                    "マイナンバーを活用する場合の不同意の同意ということがあったりして、ここら辺の確認はどのようにしてやられて、給付をされるのか",
                    "今の保険証の関係",
                ],
                "discussion": {"held": True, "quote_lines": [373, 374], "range": [371, 384], "closing_line": 384},
                "result_lines": [388, 391],
            },
            {
                # 3月6日 108〜127行、まとめは116〜120行（121行は進め方の言葉）。審査 397〜500行
                "bill_numbers": ["議第5号"],
                "range": [397, 500],
                "honkaigi_line": 110,
                "source_lines": [116, 117, 118, 119, 120],
                "points": [
                    "本案の改正を行うためにどれくらいの規模になるか",
                    "影響額はどれくらいになるか",
                    "この概要で定められた月数とか、それから、時間とか、そういうことがこのとおりにいくのか",
                    "一般職のように、勤務評定とか成績表とか、いろいろなことの違いはなく、一律にこのように支給するのか",
                    "テレワークとか在宅勤務とかというようなことをどのように加味されるのか",
                    "６か月という縛りはどのような弊害が出てくるのか",
                    "配偶者控除についても、諸々のこういうことで、それを行うための課題",
                    "指定管理についての影響",
                    "諸々の周りの労働環境に関して、どのような影響があるか",
                    "ほかの自治体との状況はどうか",
                    "高山市の妥当性",
                ],
                "discussion": {"held": False, "line": 495},
                "result_lines": [499],
            },
            {
                # 3月6日 129〜149行、まとめは137〜140行。137行の「上嶋さんが言ったように、…」は人の名前を含む補いなので論点に入れない。審査 501〜568行。
                # 委員間討議の省略は563行「省略いたします。」
                "bill_numbers": ["議第8号"],
                "range": [501, 568],
                "honkaigi_line": 131,
                "source_lines": [137, 138, 139, 140],
                "points": [
                    "現状で一体どれくらい職員を派遣したのか",
                    "その後の今後の予定、今度は復旧になるんですが、そのときはどのような予定があるのか",
                    "派遣された職員はどのような業務をされている、どのようなことなのか",
                    "１,０８０円という根拠はどこから来ているんですか",
                    "全体像はどのような形になって、こういうふうになっているのか",
                    "１,０８０円のほかにどんな加算額があったりするのか",
                    "ちゃんと１,０８０円の妥当性",
                    "今から高山市全体が被災に遭った場合、職員の今みたいな条例を改正する部分とリンクするところがあるかとか、考え方はどうなのか",
                ],
                "discussion": {"held": False, "line": 563},
                "result_lines": [567],
            },
            {
                # 3月6日 150〜164行、まとめは158行。審査 569〜618行。委員間討議の省略は613行「それでは、省略いたします。」
                "bill_numbers": ["議第7号"],
                "range": [569, 618],
                "honkaigi_line": 152,
                "source_lines": [158],
                "points": [
                    "獣医師の採用状況というのがどうなって",
                    "どのような、今業務の内容を求めているのか",
                    "金額の妥当性といいますか、６万円、５万円ということの根拠",
                    "処遇改善のほかにどんな課題があって、確保をしようとしているのか",
                ],
                "discussion": {"held": False, "line": 613},
                "result_lines": [617],
            },
        ],
    },
    # 福祉文教：論点整理は3月6日（意見はどの議案も休憩中で記録に無く、委員長のまとめだけ。議案の中の ◆ は0）。審査は3月15日。
    # 一括審査が2組（議第21・22・11・12号、議第23・24号。どちらも論点整理の回でも一括）。bill_numbers は記録（議題の言葉）の順。
    # 議第14号は委員間討議（608行 坂下委員の申出）と起立採決（634・637行）。623行は副委員長が「◆水野千惠子委員」の見出しで話している
    # （切り分けの道具の例外。記録の字のまま）
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": {"date": "2024-03-06", "file": "2024-03-06_fukushi-bunkyou_ronten.txt"},
        "shinsa": {"date": "2024-03-15", "file": "2024-03-15_fukushi-bunkyou_shinsa.txt"},
        "bills": [
            {
                # 3月6日 23〜38行、まとめは31行。「人員ですね」は字のまま短い（「人員」だけ）。
                # 26行の「議第８６号…から、議第８８号…までの３件」は前の会期（令和5年9月）の議案への言及。審査 64〜195行
                "bill_numbers": ["議第21号", "議第22号", "議第11号", "議第12号"],
                "range": [64, 195],
                "honkaigi_line": 25,
                "source_lines": [31],
                "points": [
                    "１１号で小規模保育事業というようなところで、それがどう有利なのか",
                    "人員",
                    "今、小規模という限定をしてしまうと、今後移住とかという話で、児童なり生徒、そして園児が増えた場合にどのような対応になるのか",
                    "給食に関しましては、要は園児から中学校までということで、いろいろな層がありますので、その点の調理をどのような形で、人的も含めてやれるのか",
                ],
                "discussion": {"held": False, "line": 190},
                "result_lines": [194],
            },
            {
                # 3月6日 39〜52行、まとめは47行。審査 200〜252行
                "bill_numbers": ["議第10号"],
                "range": [200, 252],
                "honkaigi_line": 41,
                "source_lines": [47],
                "points": [
                    "なぜこの時期なのか",
                    "ホームページの掲載に関して",
                ],
                "discussion": {"held": False, "line": 247},
                "result_lines": [251],
            },
            {
                # 3月6日 53〜66行、まとめは61行。審査 253〜305行
                "bill_numbers": ["議第13号"],
                "range": [253, 305],
                "honkaigi_line": 55,
                "source_lines": [61],
                "points": [
                    "今のこの法律改正された、要は背景ですね、そういったことに伴って、現場の状態がどのように影響があるのか",
                    "グループホームの関係ですね、そっちでどのような対応がされていくのか",
                ],
                "discussion": {"held": False, "line": 300},
                "result_lines": [304],
            },
            {
                # 3月6日 67〜81行、まとめは75行（76行は進め方の言葉）。3つ目は「、」で切ると何の影響か分からないので1つに。審査 306〜376行
                "bill_numbers": ["議第15号"],
                "range": [306, 376],
                "honkaigi_line": 69,
                "source_lines": [75],
                "points": [
                    "改正における効果",
                    "今の料金改正に伴いまして、基金を取り崩してやられるという、それの影響とか、今後の方針",
                    "今の１３段階で、今の改正が、もともとは、市は１３段階ですけど、国に合わせて１３段階というふうな一覧表が出ていますけれども、その辺の、要は金額が多少変わるものですから、それに対する影響",
                ],
                "discussion": {"held": False, "line": 371},
                "result_lines": [375],
            },
            {
                # 3月6日 82〜96行、まとめは90行（91行は資料を読み直す進め方の言葉）。1つ目は例を並べた所を1つに。審査 377〜554行
                "bill_numbers": ["議第16号"],
                "range": [377, 554],
                "honkaigi_line": 84,
                "source_lines": [90],
                "points": [
                    "例えば、書面表示が、今度ウェブサイトにも掲載するというような形に変わったり、今の次のページですけれども、努力義務を緩和するとか、いろいろな表現の仕方で、そこの内容",
                    "介護支援専門員の人数の話",
                ],
                "discussion": {"held": False, "line": 549},
                "result_lines": [553],
            },
            {
                # 3月6日 97〜110行、まとめは105行。「小井戸委員のほうから」「副委員長のほうから」は人を指す言葉なので外した。
                # 4つ目は「退職者の医療制度、…どのぐらいの数なのか」を1つに。審査 559〜638行。
                # 委員間討議：607行で申出を尋ね、608行 ◆坂下委員「委員間討議を申し出ます。」、609行で始め、611〜627行、630行で終える。
                # 起立：632行で諮り、633〔「異議あり」〕、634行「起立により採決をします。」、637行「起立多数です。」
                "bill_numbers": ["議第14号"],
                "range": [559, 638],
                "honkaigi_line": 99,
                "source_lines": [105],
                "points": [
                    "今の後期高齢者支援賦課金の限度額についての変更",
                    "その下の低所得者の保険料の基準額の見直し",
                    "全体のお話と部分的な値上がりというのは、それが全体に対してどのような形で影響するのか",
                    "退職者の医療制度、説明はあったんですけど、またあえてその辺もまた問いただして聞いてもらって、どのぐらいの数なのか",
                ],
                "discussion": {"held": True, "quote_lines": [609], "range": [608, 630], "closing_line": 630},
                "result_lines": [634, 637],
            },
            {
                # 3月6日 111〜124行、まとめは119行。審査 639〜668行
                "bill_numbers": ["議第33号"],
                "range": [639, 668],
                "honkaigi_line": 113,
                "source_lines": [119],
                "points": [
                    "今はこの委託を廃止して、影響はないのか",
                    "過去の実績については、どのような形で取られていたのか",
                    "マイナンバーでの取得が可能になったので、この委託自体の廃止につながったのか",
                ],
                "discussion": {"held": False, "line": 663},
                "result_lines": [667],
            },
            {
                # 3月6日 125〜139行、まとめは133行。4つ目は「、」で切ると「明記が１０％以内というのはないな」が残るので1つに。審査 673〜741行
                "bill_numbers": ["議第23号", "議第24号"],
                "range": [673, 741],
                "honkaigi_line": 127,
                "source_lines": [133],
                "points": [
                    "市民以外の方の対応はどのような形になるのか",
                    "使い方の関係",
                    "予約システムの関係でどのような形になるか",
                    "使用料の関係で、明記が１０％以内というのはないな、実際１０％なのか、０から１０％の間で変動するのか",
                    "図書館については、面積要件というような形で記載されているけれども、その辺の取扱い",
                ],
                "discussion": {"held": False, "line": 736},
                "result_lines": [740],
            },
            {
                # 3月6日 140〜152行、まとめは148行。審査 742〜779行
                "bill_numbers": ["議第25号"],
                "range": [742, 779],
                "honkaigi_line": 142,
                "source_lines": [148],
                "points": [
                    "料金の改定ということで、高校生をどのような形で捉えていくのか",
                    "団体が利用した場合に割引制度が実際明記されていませんが、そういった可能性はあるのか",
                    "多目的に利用するという形の中で、使用料がどのような対応でされるのか",
                ],
                "discussion": {"held": False, "line": 774},
                "result_lines": [778],
            },
        ],
    },
    # 産業建設：論点整理は3月6日。委員の意見が記録にある（休憩中ではない）。委員長は委員の意見をまとめて述べていない議案が多い。
    # 論点は、委員長が論点として審査で聞いてほしいことを述べた言葉からだけ切り出す（委員の意見からは切り出さない。
    # 令和7年9月の「委員の発言があっても、論点は委員長のまとめの文から」と同じ）。そうした言葉が無い議案は論点なし
    # （議第6・29・20・26・27・28号、議第31・32号。議第31・32号の179行は途中で切れていて、まとめになっていない）。
    # 87行は事件番号が抜けている（「次に、議第１８号」。記録の字のまま）。副委員長（西本泰輝）は ○ で話す（193行だけ ◆ の見出し）。
    # 審査は3月18日。一括審査が2組（議第17・30号、議第31・32号）。議第26号は質疑0問（552行）。
    # 議第18号は委員間討議（389行 片野委員。附帯決議・附帯意見を付けるかの討議。405行は ○ 副委員長）のあと異議なし（起立なし。413行「決します。」）。
    # 415行は採決のあとの委員長の言葉（理事者への求め。chair_after_lines）。
    # 420〜421行：休憩のあと、農政部長が議第6号の答弁（中筬委員の問い）を訂正。議第18号の審査の後・議第19号の前で、どの議案の範囲にも
    # 入らない。議第6号の late_sources（同じ日の記録。2026-12-17 に同じ日も受けるようにした。要約の頭の日付は要らない）に持つ
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2024-03-06", "file": "2024-03-06_sangyou-kensetsu_ronten.txt"},
        "shinsa": SK6_0318,
        "bills": [
            {
                # 3月6日 24〜37行。委員の意見 29〜31行、委員長のまとめは無い（32行「そのほか何か」）。審査 73〜132行。
                # 委員間討議の言葉は127行「申出がないようなので、委員間討議は終了します。」（「省略」ではない。字のまま）
                "bill_numbers": ["議第6号"],
                "range": [73, 132],
                "honkaigi_line": 26,
                "source_lines": [],
                "points": [],
                "discussion": {"held": False, "line": 127},
                "result_lines": [131],
                "late_sources": [{"shinsa": SK6_0318, "lines": [421]}],
            },
            {
                # 3月6日 38〜52行。委員の意見 43〜47行、委員長のまとめは無い（46行は片野委員への問い返し）。審査 133〜194行
                "bill_numbers": ["議第29号"],
                "range": [133, 194],
                "honkaigi_line": 40,
                "source_lines": [],
                "points": [],
                "discussion": {"held": False, "line": 189},
                "result_lines": [193],
            },
            {
                # 3月6日 53〜86行。委員の意見 58〜72行（副委員長 70・71・75・77行）。74行の委員長の言葉（審査でしっかり詰めてほしいこと）から切り出す。
                # 79〜85行は現地調査（3月13日）。審査 199〜307行
                "bill_numbers": ["議第17号", "議第30号"],
                "range": [199, 307],
                "honkaigi_line": 56,
                "source_lines": [74],
                "points": [
                    "本当に譲渡がいいのか悪いのか",
                    "譲渡に当たってのそういう審査の中で、どういうふうな審査の中で譲渡に至ったか",
                    "どの辺の基準でそういうふうになったんや",
                ],
                "discussion": {"held": False, "line": 302},
                "result_lines": [306],
            },
            {
                # 3月6日 87〜107行。委員の意見 93〜98行。97行（中村委員の意見を受けた委員長の言葉）と100行（「そのほか何か」のあとの言葉）から切り出す。
                # 97行の「ジェック」は事業者の名前（字のまま）。審査 312〜414行。
                # 委員間討議：388行で申出を尋ね、389行 ◆片野委員、390〜392行 委員長、391行「片野委員より委員間討議の申出がありましたので、これより
                # 原案のとおり可決すべきものと決してよいか、委員間討議をしたいと思いますが。」、394〜396行 休憩、398行「附帯決議をつけるのがどうなのか
                # ということでの委員間討議」、409行で終結。412〔「異議なし」〕、413行（起立なし）。
                "bill_numbers": ["議第18号"],
                "range": [312, 414],
                "honkaigi_line": 89,
                "source_lines": [97, 100],
                "points": [
                    "初め指定管理をジェックにするに当たって、そういうふうになったのか",
                    "前の業者からそういう意向があって外した経緯",
                    "行政としては、指定管理を含めて委託が主になっていた中で、あえて直営にする意味合い",
                ],
                "discussion": {"held": True, "quote_lines": [391], "range": [389, 409], "closing_line": 409},
                "result_lines": [413],
                "chair_after_lines": [415],
            },
            {
                # 3月6日 108〜130行。113〜115行は条ずれの議案の聞き方の話。121行の委員長の言葉（中村委員の意見を受けて、審査で聞いてほしいこと）から切り出す。
                # 審査 422〜449行
                "bill_numbers": ["議第19号"],
                "range": [422, 449],
                "honkaigi_line": 110,
                "source_lines": [121],
                "points": [
                    "もっと市営住宅の条件の緩和なり、もっと条件の入りやすい体制を取ってほしい、できんのか",
                ],
                "discussion": {"held": False, "line": 444},
                "result_lines": [448],
            },
            {
                # 3月6日 131〜142行。委員の意見 135〜137行、委員長のまとめは無い（139行「それでは、そのような意見をお願いします。」）。審査 450〜532行
                "bill_numbers": ["議第20号"],
                "range": [450, 532],
                "honkaigi_line": 133,
                "source_lines": [],
                "points": [],
                "discussion": {"held": False, "line": 527},
                "result_lines": [531],
            },
            {
                # 3月6日 143〜149行。委員の意見なし（146行は「聞けば定義的なことぐらい」の進め方の言葉）。審査 537〜558行。
                # 質疑0問：552行「質疑はないようですので、以上で質疑を終わります。」、553行「委員間討議も省略します。」
                "bill_numbers": ["議第26号"],
                "range": [537, 558],
                "honkaigi_line": 145,
                "source_lines": [],
                "points": [],
                "discussion": {"held": False, "line": 553},
                "result_lines": [557],
                "no_question_line": 552,
            },
            {
                # 3月6日 150〜158行。委員の意見なし。審査 559〜588行
                "bill_numbers": ["議第27号"],
                "range": [559, 588],
                "honkaigi_line": 152,
                "source_lines": [],
                "points": [],
                "discussion": {"held": False, "line": 583},
                "result_lines": [587],
            },
            {
                # 3月6日 159〜171行。副委員長（○）164・166行、◆中筬 165行。委員長のまとめは無い。審査 589〜644行
                "bill_numbers": ["議第28号"],
                "range": [589, 644],
                "honkaigi_line": 161,
                "source_lines": [],
                "points": [],
                "discussion": {"held": False, "line": 639},
                "result_lines": [643],
            },
            {
                # 3月6日 172〜203行。委員の意見 177・186〜197行。179行の委員長の言葉は途中で切れ（「…固定資産税を含めて。」で休憩）、
                # 195〜198行は進め方の言葉なので、論点なし。審査 645〜724行
                "bill_numbers": ["議第31号", "議第32号"],
                "range": [645, 724],
                "honkaigi_line": 174,
                "source_lines": [],
                "points": [],
                "discussion": {"held": False, "line": 719},
                "result_lines": [723],
            },
        ],
    },
    # 予算決算特別委員会（3月19・21・22日）。論点整理の回が無い（"ronten": None）。委員長は水門義昭（議長）。
    # 3月19日 167〜181行は委員長の互選と副委員長の指名で、どの議案の範囲にも入れない（167〜170行は ○水門義昭議長 の見出し）。
    # 19日：補正予算の議第34〜38号。議第34号は記録では「補正予算（第１１号）」（182・185・187行。本会議の3月26日に号数と総額が整理された）。
    # 議第35〜38号は質疑0問（346・378・403・430行）で、申出を尋ねずに「委員間討議は省略させていただきます。」。
    # 議第35号の339〜342行は、説明のあとの財務部長の説明の足し（訂正ではない。下書きでは explanation の2つ目の行）。
    # 議第39号（当初予算。19日と21日）は款ごとの区切り（parts）。21日 1571〜1645行の「決議について」の協議と、22日 89〜92行の委員長の意見と
    # 市長の言葉は、議第39号の採決のあとの協議（after_vote）。
    # 22日：特別会計・企業会計の8件（記録の順 40・45・41・42・43・44・46・47）。議第40・42号は委員間討議と起立採決、議第43号は委員間討議のあと異議なし。
    # 議第47号は、採決のお諮り（925行）のあとに答弁の訂正（932行）があり、質疑に戻って（933行）、935行で改めて質疑を終えた（reopen_range）
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": YK6_0319,
        "bills": [
            # 182行で議題、309行で結果、310行で終了
            {"bill_numbers": ["議第34号"], "range": [182, 310], "points": [], "discussion": {"held": False, "line": 305}, "result_lines": [309]},
            {"bill_numbers": ["議第35号"], "range": [315, 352], "points": [], "discussion": {"held": False, "line": 347}, "result_lines": [351], "no_question_line": 346},
            {"bill_numbers": ["議第36号"], "range": [357, 384], "points": [], "discussion": {"held": False, "line": 379}, "result_lines": [383], "no_question_line": 378},
            {"bill_numbers": ["議第37号"], "range": [389, 409], "points": [], "discussion": {"held": False, "line": 404}, "result_lines": [408], "no_question_line": 403},
            {"bill_numbers": ["議第38号"], "range": [414, 436], "points": [], "discussion": {"held": False, "line": 431}, "result_lines": [435], "no_question_line": 430},
            # 議第39号（当初予算）。3月19日と21日の2日にまたがる。委員長が審査の方法を述べて（19日 482行）、款ごとに9つに区切っている
            # （令和7年3月の議第40号と同じ持ち方。区切りの組み方は違う：令和6年は第１０款が区切り4に入り、区切り7は第１１款と第１２款）。
            # range は「説明を求めます」の行から質疑を終える行まで（区切り9は説明が無く、質疑を始める行から）。label は open_line の中の字のまま。
            # 区切り4は650行で一度「質疑を終結……。」、653行 雇用・産業創出課長の答弁の訂正（下書きで late）、657行で改めて終える。
            # 区切り7は質疑0問（1148行）。区切り8の終わり（1285行）と区切り9の始まり（1286行）は委員長の同じ発言の中。
            # 委員間討議（21日 1449〜1546行。申出は倉田委員と上嶋委員）と起立採決（1561・1564行）は全体のファイル（part00）
            {
                "bill_numbers": ["議第39号"],
                "points": [],
                "ranges": [
                    {"shinsa": YK6_0319, "range": [441, 1472]},
                    {"shinsa": YK6_0321, "range": [149, 1566]},
                ],
                "method_line": {"shinsa": YK6_0319, "line": 482},
                "overview_explanation": {"shinsa": YK6_0319, "lines": [443]},
                "parts": [
                    {"no": 1, "label": "第８款消防費", "shinsa": YK6_0319, "range": [485, 583], "open_line": 501, "close_line": 583},
                    {"no": 2, "label": "第１款議会費及び第２款総務費", "shinsa": YK6_0319, "range": [588, 1086], "open_line": 690, "close_line": 1086},
                    {"no": 3, "label": "第３款民生費及び第４款衛生費", "shinsa": YK6_0319, "range": [1091, 1472], "open_line": 1170, "close_line": 1472},
                    {"no": 4, "label": "第５款農林水産業費、第６款商工費及び第１０款災害復旧費", "shinsa": YK6_0321, "range": [150, 657], "open_line": 231, "close_line": 657},
                    {"no": 5, "label": "第７款土木費", "shinsa": YK6_0321, "range": [662, 794], "open_line": 707, "close_line": 794},
                    {"no": 6, "label": "第９款教育費", "shinsa": YK6_0321, "range": [799, 1129], "open_line": 850, "close_line": 1129},
                    {"no": 7, "label": "第１１款公債費及び第１２款予備費", "shinsa": YK6_0321, "range": [1134, 1148], "open_line": 1146, "close_line": 1148, "no_question_line": 1148},
                    {"no": 8, "label": "歳入全款", "shinsa": YK6_0321, "range": [1153, 1285], "open_line": 1228, "close_line": 1285},
                    {"no": 9, "label": "一般会計全般", "shinsa": YK6_0321, "range": [1286, 1446], "open_line": 1286, "close_line": 1446},
                ],
                "discussion": {"held": True, "shinsa": YK6_0321, "quote_lines": [1449], "range": [1449, 1546], "closing_line": 1546},
                "result_shinsa": YK6_0321,
                "result_lines": [1561, 1564],
                # 採決のあとの協議（2026-12-17 追加）。21日 1567〜1570行の休憩（1569〔理事者退席〕）のあと、1571行で再開し、
                # 1572行「それでは、先ほどの委員間討議の中で出されました決議についてを議題とします。」で始め、委員だけで協議した
                # （◆11：倉田8・車戸2・益田1、◎8：議会事務局長）。決まったこと：1634〜1635行（1636〔「異議なし」〕）、1637〜1638行
                # （1639〔「異議なし」〕）、1640〜1642行（1643〔「異議なし」〕）。1644〜1645行（お礼と散会）は入れない。
                # 不規則発言：1602〔発言する者あり〕、1623〔発言する者あり〕、1628〔「何を言っているのや」〕（irregular に行だけ）。
                # 翌日（22日）：89〜90行 委員長、91〜92行 市長（議第40号の議題 93行より前）。市長の言葉（91・92行）は文の切れ目で止めて引いてよい。
                # 90行は頭の市長への呼びかけも含めて、行の終わりまで記録の字のまま引く（チャットの側の決定、2026-12-17。head_cut はやめた）
                # announced_lines：採決の前（委員間討議の終結 1546行のあとの休憩を解いた 1551行の発言の中）に、委員長が「決議を行うべきとの
                # 意見がありました」「議案の採決の後、改めて協議を行います」と述べた 1552〜1553行（チャットの側の決定、2026-12-17）。
                # 1547〜1548・1551・1554・1557〜1558行（休憩・再開・流れの言葉）は入れない
                "after_vote": {
                    "shinsa": YK6_0321,
                    "announced_lines": [1552, 1553],
                    "range": [1571, 1645],
                    "opening_line": 1572,
                    "decided_lines": [1634, 1635, 1636, 1637, 1638, 1639, 1640, 1641, 1642, 1643],
                    "irregular_lines": [1602, 1623, 1628],
                    "next_day": {"shinsa": YK6_0322, "lines": [89, 90, 91, 92], "cut_ok_lines": [91, 92]},
                },
            },
            # 3月22日（特別会計・企業会計の8件）。表の並びは記録の順（40・45・41・42・43・44・46・47）。
            # 87〜92行（開会、委員長の意見、市長の言葉）は議第39号の after_vote
            {
                # 委員間討議：276行で申出を尋ね、277〔挙手する者あり〕、280行で始め、282〜284行 坂下委員（申出の理由）、286行 委員長が福祉文教委員会での
                # 議論を尋ね、287行 ◆沼津委員（福祉文教委員長）、305〜307行で終結。起立：310〔「異議あり」〕、311行・314行
                "bill_numbers": ["議第40号"],
                "shinsa": YK6_0322,
                "range": [93, 315],
                "points": [],
                "discussion": {"held": True, "quote_lines": [280], "range": [280, 307], "closing_line": 307},
                "result_lines": [311, 314],
            },
            {"bill_numbers": ["議第45号"], "shinsa": YK6_0322, "range": [316, 369], "points": [], "discussion": {"held": False, "line": 364}, "result_lines": [368]},
            {"bill_numbers": ["議第41号"], "shinsa": YK6_0322, "range": [374, 428], "points": [], "discussion": {"held": False, "line": 423}, "result_lines": [427]},
            {
                # 497行（松山委員の次の問いへの答えの頭で、前の答弁を直している）。委員間討議：518〜519行 委員長（福祉文教委員会での議論に触れる）、
                # 520〜524行 名前の無い声、526〜527行で始め、528〜531行 坂下委員、533 倉田・534 益田、538行で終結。
                # 起立：541〔「異議あり」〕、542行、545行「着席お願いします。」、546行「起立多数です。…」
                "bill_numbers": ["議第42号"],
                "shinsa": YK6_0322,
                "range": [433, 547],
                "points": [],
                "discussion": {"held": True, "quote_lines": [526], "range": [526, 538], "closing_line": 538},
                "result_lines": [542, 546],
            },
            {
                # 委員間討議：683行 ◆小井戸委員（申出。賛成の立場）、684〜685行 委員長、686〜698行、703行で終結。690〔「違うんじゃない」〕。
                # 起立は無い（706〔「異議なし」〕、707行）
                "bill_numbers": ["議第43号"],
                "shinsa": YK6_0322,
                "range": [552, 708],
                "points": [],
                "discussion": {"held": True, "quote_lines": [684, 685], "range": [683, 703], "closing_line": 703},
                "result_lines": [707],
            },
            {"bill_numbers": ["議第44号"], "shinsa": YK6_0322, "range": [713, 769], "points": [], "discussion": {"held": False, "line": 764}, "result_lines": [768]},
            {"bill_numbers": ["議第46号"], "shinsa": YK6_0322, "range": [774, 842], "points": [], "discussion": {"held": False, "line": 837}, "result_lines": [841]},
            {
                # 888〜890行は説明の数字の訂正（889行 水道部長。下書きでは explanation の2つ目の行）。
                # 925行で採決を諮ったあと、926・928・931行 名前の無い声、932行 下水道課長の答弁の訂正（下書きで late）、933行で質疑に戻り、935行で終える。
                # reopen_range（2026-12-17 追加）：この範囲の late の答弁は、委員間討議（923行）より後でもよい
                "bill_numbers": ["議第47号"],
                "shinsa": YK6_0322,
                "range": [843, 940],
                "points": [],
                "discussion": {"held": False, "line": 923},
                "result_lines": [939],
                "reopen_range": [925, 935],
            },
        ],
    },
}


# 令和5年第5回定例会（12月、reiwa5-12-teireikai）。2026-12-18。表と論点は Claude Code が記録から作った（指示書 令和5年 第2段階の C、
# 委員会の下調べ_令和5年12月.md）。議案番号は令和6年12月の委員会の議案（議第99〜132号）と重なるので、show・check-bill は --session が要る。
# 範囲は「を議題とします」の行から「審査を終了します」の行まで（その言葉が無い予算決算の議案は採決の結果の行まで）。
# 論点は委員長のまとめの文から、論点の事柄の部分を記録の字のまま「、」と「。」の切れ目で切り出す（令和6年の会期と同じ切り方）。
# 切ると何についてか分からない所は続く言葉とつなぐ。「というようなお話もございました」などの言い終わりと、進め方の言葉は論点に入れない。
# 起立採決・委員間討議は、どの委員会にも無い（採決はどれも「異議なし」）。
# 指定管理者の一括審査の2つ（福祉文教 議第116〜135号、産業建設 議第136〜162号）だけ、やり取りに about_bills（どの議案のことか）を持てる
# （about_bills_allowed）。ファイル名は file_key（続き番号の3件以上は「議第116号〜議第135号.json」）
SOUMU5_1206_RONTEN = {"date": "2023-12-06", "file": "2023-12-06_soumu-kankyou_ronten.txt"}
FB5_1213_RONTEN = {"date": "2023-12-13", "file": "2023-12-13_fukushi-bunkyou_ronten.txt"}
COMMITTEES_R5_1212 = {
    # 総務環境：論点整理は12月6日、審査は12月14日（委員長 車戸明良。上嶋希代子委員は2日とも欠席（12月6日 13行、12月14日 14行））。
    # 審査の記録の順は 109、111、115、106〜108 一括、112（60行「レジュメの順」）。論点整理の回の順は 106、107、108、109、111、112、115。
    # 12月14日の出席の欄：（議長）水門義昭（13行。委員として出席、発言は無い）、傍聴議員 坂下美千代・山腰恵一・中筬博之（15〜17行）。
    # 切り分けの名簿は、傍聴議員の2人目・3人目（16・17行）を出席議員として持っている（名簿のくせは直さない。話し手としては出てこない）。
    # 12月6日の委員の発言が記録にあるのは、議第106号（31〜40行。戸田・伊東の ◆5）と議第112号（117行 伊東委員 ◆1。旧支所の活用。
    # 委員長が118行で論点に加えた）。ほかの議案の意見は休憩中で、委員長のまとめだけ。議案の外の ◆8（144〜171行、ぎかいだより）は入れない。
    # 委員間討議は、どの議案も申出を尋ねたあと討議なし。採決はどれも異議なし
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": SOUMU5_1206_RONTEN,
        "shinsa": {"date": "2023-12-14", "file": "2023-12-14_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                # 12月6日 73〜86行（73行「議第１０９号です。」は「事件４、」が72行。記録の字のまま）。まとめは81行（1文）。
                # 「まず、」「ということと」「とか」は切れ目の言葉。3つ目は「ということも、行政上の判断を聞くということですか。」の前まで。
                # 審査 62〜99行。94行「申出がないようですので、委員間討議は省略いたします。」
                "bill_numbers": ["議第109号"],
                "range": [62, 99],
                "honkaigi_line": 75,
                "source_lines": [81],
                "points": [
                    "市民の生活に行政運営上、影響があるか",
                    "改正しても意味がというか、該当しないが、規則などの改正など、実例はあるか",
                    "こういうことはしっかり準備はするべきなのか",
                ],
                "discussion": {"held": False, "line": 94},
                "result_lines": [98],
            },
            {
                # 12月6日 87〜101行。90行は9月14日の委員会の議論を踏まえる言葉（論点にしない）。まとめは95・96行。
                # 1つ目は「という、今までの経緯を含めての論点と」の「を含めての論点と」を外した。「その辺の確認をしながら、その制度のことを審査するということ」は進め方。
                # 3つ目の「という中で質疑をしてもらいたい」は進め方。96行の「その財源についての論点ということに分かれると思いますが、ほかに…」は言い終わり。
                # 審査 100〜164行（164行「以上で第１１１号の審査を終了いたします。」は「議」が無い。記録の字のまま）。
                # 136行 消防総務課長が134行の「１２４名」を「１２３名」に訂正（範囲の中。もとのやり取りに late で付けるかは下書きで決める）。
                # 160行「それでは、委員間討議の申出はないようですので、採決に入ります。」（「省略」の言葉が無い）
                "bill_numbers": ["議第111号"],
                "range": [100, 164],
                "honkaigi_line": 89,
                "source_lines": [95, 96],
                "points": [
                    "なぜ勤続年数４５年としたかという、今までの経緯",
                    "退団時の報酬なのか",
                    "当事者や市民意見等の御意見はどのように理解しているか",
                    "財源措置",
                    "どれぐらいの影響額があるか",
                    "積立金は今あって、その状況は、今後財源はどのようにして確保しながらやっていくのか",
                    "将来負担をどうするか",
                ],
                # 委員間討議：「省略」の言葉が無いので、委員長が申出を尋ねた158行と〔「なし」と呼ぶ者あり〕の159行（採決に入る160行ではなく）
                "discussion": {"held": False, "lines": [158, 159]},
                "result_lines": [163],
            },
            {
                # 12月6日 124〜138行、まとめは132行。「その中に長寿命化の論点も加えるということです」は「長寿命化」だけを論点にした。
                # 審査 165〜208行。204行「それでは、ないようでございますので、採決を行います。」（「省略」の言葉が無い）
                "bill_numbers": ["議第115号"],
                "range": [165, 208],
                "honkaigi_line": 126,
                "source_lines": [132],
                "points": [
                    "小型ポンプ車にした導入時のどんな議論というか、話合いがあってこのようにしたのか",
                    "導入時における今の車両の機能とか、車種も含めて、そういう経緯はどのようになっているのか",
                    "更新計画についてどうなっているか",
                    "長寿命化",
                    "旧車両についてもどのように措置をされるのか",
                    "財源はどのように確保してやるのか",
                    "入札方法を別としたが、これの意図と、どうしてこういうふうに別枠で今回上程をされたか",
                ],
                # 委員間討議：「省略」の言葉が無いので、申出を尋ねた202行と〔「なし」と呼ぶ者あり〕の203行（採決を行う204行ではなく）
                "discussion": {"held": False, "lines": [202, 203]},
                "result_lines": [207],
            },
            {
                # 一括審査（12月14日 213行「３件につきましては関連がありますので、一括議題といたします。」）。説明は総務部長1人（215行から）。
                # 採決は3件まとめて（387行で諮り、389行「…議第１０８号までの３件については、原案のとおり可決すべきものと決しました。」）。
                # 本会議の起立採決と賛否（議第106号）は議案の側に入っているので、委員会の下書きに足さない。
                # 論点整理は12月6日に1件ずつ（106：22〜44行、107：45〜57行、108：58〜71行）。委員会の ronten を議第106号の回にし、
                # 議第107・108号の回を ronten_more に持つ（令和7年6月の議第63・68・69号と同じ形。同じ日・同じ記録の、別の議題の所）。
                # 議第106号：まとめは30行（休憩 27〜28 のあと）。そのあと委員の発言（31〜40行 戸田・伊東）を受けて、36行で委員長が論点を1つ加えた。
                # 41行「今、意見が出されたようなことを論点として」は進め方。30行の「理事者側に聞く」「この辺をメインにして聞くのと、あと、サブ的には」
                # 「もうちょっと突っ込めば」「ということが精いっぱいかなと思うんですが」は前置き・言い終わりとして外した。
                # 議第107号：52行。「先ほどと同じですね」「というようなことのほぼ同じような状況を」は外した。
                # 議第108号：66行。「まず、」「そして、２番目は、」「それから、」「さらには、」「また、」は切れ目の言葉。
                # 3つ目は「これの先ほど議論がありますように」を含めて1つ（切ると何の準備か分からない）。5つ目は「の確認をする」の「をする」を外した。
                # 坂下議員の反対討論（第5号 203行）に当たる所は 298〜303行・364〜368行（下調べの3）。坂下議員は12月14日は傍聴議員（15行）
                "bill_numbers": ["議第106号", "議第107号", "議第108号"],
                "range": [213, 390],
                "honkaigi_line": 24,
                "source_lines": [30, 36],
                "points": [
                    "今回は期末手当のみの報酬という、そのことの理由",
                    "議員報酬は関連して、いつから上がっているのか",
                    "この今の人事院勧告でやってきたことが、これを上程されなかった経緯はあるのか",
                    "特別職報酬等審議会についての質問、かけるかかけないかという、このすみ分けはどうですか",
                    "他都市はどのような状況になっていますか",
                    "議員の期末手当はどれぐらい増額になるか",
                    "人事院勧告のなぜ根拠としてこの上程をしたか",
                    "なぜ人事院勧告を根拠とするか",
                    "どれぐらいの増額になるか",
                    "こういう事例はあるのか",
                    "特別職報酬等審議会にかけなくてもいいのか",
                    "他都市の状況はどうか",
                    "今回の人事院勧告のポイントはどういうふうであったか",
                    "人事院勧告を踏まえて、市の組織体制における給与改定の考え方はどういう考え方で改正したのか",
                    "在宅勤務等手当とか、いろいろ新設がありますが、これの先ほど議論がありますように、どのような準備をしているのか",
                    "該当しない者もあるのは、この考え方はどうなのか",
                    "新型インフルエンザ等々が特定というふうになったが、これの確認",
                    "派遣対象についてはどのように想定していくのか、現在どうなっているのか",
                    "条例改正による財政の影響額というか、どのような影響を与えるのか",
                    "施行日の違いというのはどういうふうに捉えているのか",
                ],
                "ronten_more": [
                    {
                        **SOUMU5_1206_RONTEN,
                        "bill_numbers": ["議第107号"],
                        "honkaigi_line": 47,
                        "source_lines": [52],
                        "point_nos": [8, 9, 10, 11, 12],
                    },
                    {
                        **SOUMU5_1206_RONTEN,
                        "bill_numbers": ["議第108号"],
                        "honkaigi_line": 60,
                        "source_lines": [66],
                        "point_nos": [13, 14, 15, 16, 17, 18, 19, 20],
                    },
                ],
                "discussion": {"held": False, "line": 385},
                "result_lines": [389],
            },
            {
                # 12月6日 106〜123行。109行は令和4年10月19日の委員会の議論を踏まえる言葉（「令和４月１０月１９日」は記録の字のまま）。
                # まとめは116行と、117行の伊東委員の発言を受けた118行（委員長が論点に加えた）。
                # 116行：「について審査したらどうかと、応札等々ですね」「など聞いたらどうかというのがありました」「を聞くということです」
                # 「というようなことでよろしいですか」は言い終わり。2つ目は「実施設計、令和４年の１０月のときの報告では…」の前置きを外した。
                # 審査 395〜447行（447行「これで議第１１２号の審査を終了いたします。」）。432行 契約管財課長の訂正（範囲の中）
                "bill_numbers": ["議第112号"],
                "range": [395, 447],
                "honkaigi_line": 108,
                "source_lines": [116, 118],
                "points": [
                    "入札についての状況",
                    "実施計画で新たに盛り込んだ内容はあるか、その辺の違いというか、変わったこと",
                    "供用開始の確認",
                    "複合施設というふうに捉えていますが、この機能はどういうふうに見ているのか",
                    "どのようにこの施設を生かすのかという方向性、職員体制も含めて",
                    "財源措置は、県とか国の補助というものもあるのか、どういう財源でこれが今締結をしようとしているのか",
                    "ランニングコストについてどのように考えているか",
                    "この共同企業体というものの現在の取扱いと今後の方向性",
                    "旧支所のどのような活用方法を見いだしているのか、どのような方向性を持ってみえるか",
                ],
                "discussion": {"held": False, "line": 442},
                "result_lines": [446],
            },
        ],
    },
    # 福祉文教：論点整理は12月6日（議第104・105・110・113・114・116〜135・169号）と12月13日（追加の議第170・171号。12月12日の本会議で付託）。
    # 審査は12月15日（委員長 沼津光夫。3回とも欠席なし）。審査の記録の順は 105、104、110、170、171、169、113・114 一括、116〜135 一括（74行「レジュメの順」）。
    # 論点整理が2回あるのは、令和6年12月の総務環境（12月5日・11日）と同じ持ち方：委員会の ronten を12月6日にし、
    # 議第170・171号は議案の ronten で12月13日に替える。
    # 12月15日の出席の欄：傍聴議員 中筬博之（14行。名簿に入っていない。話し手としては出てこない）。榎隆司は「（副議長）」の注記つきの委員。
    # 12月6日の委員の意見はどの議案も休憩中で、委員長のまとめだけ。ただし議第113・114号の93〜95行（榎・山腰。現地調査のやり取りで論点の中身ではない）と、
    # 議第116〜135号のまとめ（107〜112行）のあとの116〜120行（榎・倉田。榎委員が作った一覧表の話）は、委員の発言が記録にある。
    # 12月6日 43行（9月15日の委員会の議第83号を踏まえる言葉）は論点に入れない。
    # 12月13日の委員会運営（53〜84行。指定管理の在り方を12月15日にどう扱うかの話し合い。委員 ◆8・議会事務局長 ◎3）は、議案の審査ではないので入れない（下書きの doubts に1行）。
    # 委員間討議はどの議案も申出を尋ねたあと討議なし。採決はどれも異議なし
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": {"date": "2023-12-06", "file": "2023-12-06_fukushi-bunkyou_ronten.txt"},
        "shinsa": {"date": "2023-12-15", "file": "2023-12-15_fukushi-bunkyou_shinsa.txt"},
        "bills": [
            {
                # 12月6日 40〜59行。まとめは50〜53行（49行は前置き、54行は進め方）。43行（9月の議第83号）は論点に入れない。
                # 1つ目は「どこからの動きなのかということで、要は、市民からなのか行政からなのか」を1つに。4つ目は「というお話がございました」の前まで。
                # 審査 75〜135行。129行で申出を尋ね、131行「それでは、採決を行います。」（「省略」の言葉が無い。令和7年12月の福祉文教 310行と同じ）
                "bill_numbers": ["議第105号"],
                "range": [75, 135],
                "honkaigi_line": 42,
                "source_lines": [50, 51, 52, 53],
                "points": [
                    "この改正法案につきまして、どこからの動きなのかということで、要は、市民からなのか行政からなのか",
                    "マイナンバーカードを持たない人についてのどのような対応をされるのか",
                    "９月議会でも同等の改正案があったんですけど、なぜ９月議会で議案を提案できなかったのか",
                    "所得関係等のいろいろな情報が補足されるようなことが予想されるということで、それについての確認",
                    "なぜこの時期にこの条例改正が出てくるのか",
                ],
                # 委員間討議：「省略」の言葉が無いので、申出を尋ねた129行と〔「なし」と呼ぶ者あり〕の130行（採決を行う131行ではなく）
                "discussion": {"held": False, "lines": [129, 130]},
                "result_lines": [134],
            },
            {
                # 12月6日 22〜39行。まとめは30〜33行（34行は進め方）。30行の「マイナンバーカード自体がなければ…」以下は委員長の見方で論点にしない。
                # 審査 140〜202行
                "bill_numbers": ["議第104号"],
                "range": [140, 202],
                "honkaigi_line": 24,
                "source_lines": [30, 31, 32, 33],
                "points": [
                    "マイナンバーカードの普及率",
                    "コンビニの、実際にどのぐらいの実績があるのか",
                    "現行の印鑑登録カード、これについては、今後どのような形で、廃止するのかどうなのか",
                    "スマートフォン等のいろいろなオンライン、インターネット等で確認する場合に暗証番号が必要になるというようなところで、その辺をどのように周知または設定をされるのか",
                    "公的機関という市役所以外の場所での申請云々",
                ],
                "discussion": {"held": False, "line": 197},
                "result_lines": [201],
            },
            {
                # 12月6日 60〜76行。まとめは69・70行（68行は前置き、71行は進め方）。審査 203〜244行
                "bill_numbers": ["議第110号"],
                "range": [203, 244],
                "honkaigi_line": 62,
                "source_lines": [69, 70],
                "points": [
                    "内容の変更点について確認",
                    "改正に伴いまして、市民の影響はどのような形になってくるのか",
                    "条文の中で特に利用料以外のというような内容、細かな内容についても確認",
                ],
                "discussion": {"held": False, "line": 239},
                "result_lines": [243],
            },
            {
                # 論点整理は12月13日 23〜36行。まとめは31行（32行は進め方）。「その辺も含めて確認をしていきたい」は進め方なので、
                # 4つ目は「７００円というちょっと新しい項目」だけ。3つ目は「事務の流れが具体的に示していただくと分かりやすいのかなと」の「事務の流れ」まで。
                # 審査 245〜297行
                "bill_numbers": ["議第170号"],
                "ronten": FB5_1213_RONTEN,
                "range": [245, 297],
                "honkaigi_line": 25,
                "source_lines": [31],
                "points": [
                    "改正に伴ってなぜこの時期に今やるのか",
                    "業務の内容",
                    "どのような形で、今後の話も含めてですけど、事務の流れ",
                    "７００円というちょっと新しい項目",
                ],
                "discussion": {"held": False, "line": 292},
                "result_lines": [296],
            },
            {
                # 論点整理は12月13日 37〜52行。まとめは45行。46行（資料の略図だけでは理解できない、質疑で明確に）は進め方とみて入れない。
                # 3つ目は「サンプルとして、…このぐらいのお金になるとか」、4つ目は「それをトータルしますと、」の後から。
                # 審査 298〜385行
                "bill_numbers": ["議第171号"],
                "ronten": FB5_1213_RONTEN,
                "range": [298, 385],
                "honkaigi_line": 39,
                "source_lines": [45],
                "points": [
                    "単胎と多胎の妊娠の場合の違い",
                    "手続上どのような手続でなされるのか",
                    "サンプルとして、どのような形で今、特例みたいな形で、こういった場合はこのぐらいのお金になるとか",
                    "市が４分の１を持つと言っていますけど、どのぐらいの年間の予算になるのか",
                ],
                "discussion": {"held": False, "line": 380},
                "result_lines": [384],
            },
            {
                # 12月6日 128〜144行。まとめは137・138行。137行の「前の委員会でやられました施設のパースについては、…展示されておりました」は
                # 委員長がパースを見たいと思ったという話と展示の紹介で、問うことの形になっていないので論点にしない（下書きの doubts に書く）。
                # 審査 390〜429行（390行「請負工事契約の締結」は記録の字のまま）
                "bill_numbers": ["議第169号"],
                "range": [390, 429],
                "honkaigi_line": 130,
                "source_lines": [137, 138],
                "points": [
                    "入札の状況",
                    "工期について",
                    "大学に発信をする",
                ],
                "discussion": {"held": False, "line": 424},
                "result_lines": [428],
            },
            {
                # 一括審査（12月6日 77行・12月15日 434行で一括議題）。12月6日のまとめは85〜88行（84行は前置き、89行は進め方）。
                # 93〜96行は現地調査のやり取り（論点ではない）。98行は「その後、それぞれ採決」と言うが、12月15日は一括で採決（531・533行。
                # 531行「２件までについて」は記録の字のまま）。説明は市民活動部長（436行。「ただいま議案となりました」は記録の字のまま）。
                # 523行 ○水野千惠子副委員長「小井戸委員と重複しましたので。」は問いを取り下げた言葉（◆ でない。下書きの irregular などで持つかは下書きで決める）。
                # 88行の「補助の関係、最後にちょっと出ましたけれども、」は外して「いろいろな国、県の補助がないもんで、…」から。
                # 審査 434〜534行
                "bill_numbers": ["議第113号", "議第114号"],
                "range": [434, 534],
                "honkaigi_line": 79,
                "source_lines": [85, 86, 87, 88],
                "points": [
                    "何社の応札があったのか",
                    "予定価格との開きはどうなのか",
                    "工期については冬場を迎えてどのように考えてみえるのか",
                    "暑さ対策、今年特に暑かったということで、いろいろな設計を出す段階でそのような対応はなされているのか",
                    "トイレはどうなのか",
                    "人工芝が当初の委員会ではかなり専門性があるもんで、外注自体をある意味地元の業者という形ではなくて、市外の専門業者に発注するようなお話があったんやけど、それがどのような形でこういった形になったのか",
                    "いろいろな国、県の補助がないもんで、どのような形の財源の補助裏を確保されたのか",
                ],
                "discussion": {"held": False, "line": 529},
                "result_lines": [533],
            },
            {
                # 指定管理者の一括審査（20件）。12月6日 100行・12月15日 539行で一括議題。採決も一括（707・709行）。
                # 説明は4人（541 市民活動部長＝116〜123号、563 福祉部長＝124〜131号、578 市民保健部長＝132号、584 教育委員会事務局長＝133〜135号）。
                # explanation は {lines, role} の配列（令和6年12月の一括審査と同じ）。最初の質疑は594行。
                # 12月6日：101行「２０グループ９５施設」（委員長報告は「９７施設」）。本会議の質疑の言葉は102行（「別紙のとおり質疑がございました」）。
                # まとめは109・111行（108行は前置き、110行は榎委員の一覧表へのお礼、112行は進め方）。委員の意見は休憩中（105〜106行）。
                # まとめのあとの116〜120行（榎・倉田。一覧表の点数の出どころの話）は委員の発言が記録にあるが、論点の中身ではない。
                # 122行（大八グラウンド・中山の総合グラウンド場の関係も質疑してほしい）は、異議なしのあとの委員長の言葉で、論点に入れない（下書きの doubts に書く）。
                # 109行：1つ目は「今の指定管理者の在り方」。2つ目は「施設の整備、…考え方、在り方について考えたらどうか」を1つに（切ると何の改善か分からない）。
                # 111行：3つ目は「今の賃金とか、やはり雇用について」。4つ目は「差額の中で…マイナスというような形が今、出ています」まで
                # （「ので、その辺について総体的に聞いてみたいというような御意見もございました」は言い終わり）。
                # やり取りに about_bills（どの議案のことか）を持てる。660〜661行・697〜699行の市長の発言（問いに直接答えない）は下書きで扱いを決める
                "bill_numbers": [f"議第{n}号" for n in range(116, 136)],
                "range": [539, 710],
                "honkaigi_line": 102,
                "source_lines": [109, 111],
                "points": [
                    "今の指定管理者の在り方",
                    "施設の整備、今、所有権、要は高山市の施設について指定管理者制度という形で出しているわけですけれども、その辺の根本的な、例えば改善をしようとすると、別予算のような形で、例えばエアコンですとかいろいろな設備については改修する必要があるというようなところで、考え方、在り方について考えたらどうか",
                    "今の賃金とか、やはり雇用について",
                    "差額の中でマイナスになっている、プラスになっている、委員の意見としては、この物価高で当然プラスになるんやけれども、マイナスというような形が今、出ています",
                ],
                "discussion": {"held": False, "line": 705},
                "result_lines": [709],
                "about_bills_allowed": True,
            },
        ],
    },
    # 産業建設：論点整理は12月6日、審査は12月18日（委員長 渡辺甚一。欠席なし）。水門義昭（議長）は委員（「（議長）」の注記つき）。
    # 12月18日の出席の欄：傍聴議員 坂下美千代・山腰恵一・小井戸真人（14〜16行）。切り分けの名簿は16行の小井戸・15行の山腰を出席議員として持っている
    # （17行は「理事者」の字が無い。切り分けの道具に例外あり）。どちらも話し手としては出てこない。
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2023-12-06", "file": "2023-12-06_sangyou-kensetsu_ronten.txt"},
        "shinsa": {"date": "2023-12-18", "file": "2023-12-18_sangyou-kensetsu_shinsa.txt"},
        "bills": [
            {
                # 指定管理者の一括審査（27件）。12月6日 21行・12月18日 67行で一括議題。
                # 12月6日：本会議の質疑の言葉は23行「本会議における質疑は、お手元の別紙として……。」（24行〔発言する者あり〕のあと、
                # 25〜30行で委員長が益田議員の本会議の質疑と答弁を読み上げた。益田議員は産業建設の委員ではない）。
                # 33〜34行 ◆水門義昭委員（議長。指定管理者制度の在り方は総務環境委員会の所管）は委員の発言が記録にある。36行の確認は進め方。
                # 論点は休憩（40〜41行 9:38〜11:11）のあとの委員長のまとめ（43・44行）だけ。44行「飛騨民俗村の附帯決議の取扱い」は委員長のまとめの字のまま
                # 論点に入れる（12月18日に附帯決議・討議の話は出ない。下書きの doubts に書く）。44行の「については、当日しっかり決定…」以下は進め方。
                # 51行「一括採択」は記録の字のまま。
                # 12月18日：説明は6人（69 農政部長、80 商工労働部長、95 飛騨高山プロモーション戦略部長、121 建設部長、129 都市政策部長、139 水道部長）。
                # 最初の質疑は146行。副委員長 ○西本泰輝 の問い 413・420・425・431行。採決は件数を言わない「本案」（445・447行。記録の字のまま）。
                # 448行で「２７件の審査を終了」。議案の外の施設（高山観光案内所。371〜379・395〜402行）の問いも範囲の中のやり取りとして持つ。
                # やり取りに about_bills（どの議案のことか）を持てる。説明の中の指定管理者の所在地・代表者の氏名（72行など）はどこにも写さない
                "bill_numbers": [f"議第{n}号" for n in range(136, 163)],
                "range": [67, 448],
                "honkaigi_line": 23,
                "source_lines": [43, 44],
                "points": [
                    "指定管理者が変更になったところ",
                    "金額の増減が大きい施設など",
                    "飛騨民俗村の附帯決議の取扱い",
                ],
                "discussion": {"held": False, "line": 443},
                "result_lines": [447],
                "about_bills_allowed": True,
            },
            {
                # 12月6日 54〜66行。62行「本案については、ただいま意見があったとおりということで審査を進めていきたい」（論点の言葉が無い。論点なし）。
                # 審査 449〜474行（453行「第２４４号の２」、474行「指定管理者の指定変更」は記録の字のまま）
                "bill_numbers": ["議第163号"],
                "range": [449, 474],
                "honkaigi_line": 56,
                "source_lines": [62],
                "points": [],
                "discussion": {"held": False, "line": 469},
                "result_lines": [473],
            },
        ],
    },
    # 予算決算特別委員会（12月19日）。論点整理の回が無い（ronten は None）。委員は全議員で、上嶋希代子委員は欠席（29行）。傍聴議員の欄は無い。
    # 82〜97行は開会と委員長・副委員長の互選（範囲の外。82・85行の見出しは「議長」、88行から「委員長」。委員長は水門義昭（議長）、副委員長は榎隆司）。
    # 記録の順は 164、172、165、166、167、168。議案ごとの「以上で…審査を終了」の言葉が無いので、範囲の終わりは採決の結果の行。
    # 議第165・166・168号は質疑0問で、申出を尋ねずに「本案について委員間討議を省略させていただきます。」（424・528行）・
    # 「本案についての委員間討議は省略させていただきます。」（458行）と言う（令和6年までの「省略」の形）。
    # 議第164号の 275〜279行：委員長「何かのどこかの答弁の修正ですか。」、276・278行 ◎医療課長が益田委員の最初の問いへの答弁を訂正
    # （範囲の中の、同じ日の訂正。もとのやり取りの answers に late で付ける）。136行の議第111号は説明の中の言及
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": {"date": "2023-12-19", "file": "2023-12-19_yosan-kessan_shinsa.txt"},
        "bills": [
            {"bill_numbers": ["議第164号"], "range": [98, 298], "points": [], "discussion": {"held": False, "line": 294}, "result_lines": [298]},
            {"bill_numbers": ["議第172号"], "range": [299, 403], "points": [], "discussion": {"held": False, "line": 399}, "result_lines": [403]},
            {"bill_numbers": ["議第165号"], "range": [408, 428], "points": [], "discussion": {"held": False, "line": 424}, "result_lines": [428], "no_question_line": 423},
            {"bill_numbers": ["議第166号"], "range": [433, 462], "points": [], "discussion": {"held": False, "line": 458}, "result_lines": [462], "no_question_line": 457},
            {"bill_numbers": ["議第167号"], "range": [467, 502], "points": [], "discussion": {"held": False, "line": 498}, "result_lines": [502]},
            {"bill_numbers": ["議第168号"], "range": [507, 532], "points": [], "discussion": {"held": False, "line": 528}, "result_lines": [532], "no_question_line": 527},
        ],
    },
}


# 令和5年第4回定例会（9月、reiwa5-09-teireikai）。2026-12-18。表と論点は Claude Code が記録から作った（指示書 令和5年 第6段階の C、
# 委員会の下調べ_令和5年9月.md）。議案番号は令和6年9月の委員会の議案（議第81〜98号・認第1〜9号）と重なるので、show・check-bill は --session が要る。
# 範囲は「を議題とします」の行から「審査を終了します」の行まで（その言葉が無い予算決算の議案は採決の結果の行まで）。
# 論点は委員長のまとめの文から、論点の事柄の部分を記録の字のまま「、」と「。」の切れ目で切り出す（令和5年12月と同じ切り方）。
# 論点整理の回で意見が休憩中で、委員長のまとめにも論点の項目が並ばない議案（福祉文教 9月6日の3つ、産業建設 9月6日の議第89〜91号・議第92号・議第93号、
# 9月13日の議第103号）は、論点が0（points は空。source_lines は委員長のまとめの言葉の行。令和5年12月の議第163号と同じ形）。
# 討議をするかを起立で決めた所（福祉文教 議第83号、予算決算 認第1号・認第5号）は、表の discussion.proposal（下の check の「討議をするかを決めた所」）。
# 産業建設 議第103号の採決のあとの「委員会としての要望、意見」は after_vote（同じ日の理事者への言葉は conveyed_lines。next_day は無い）。
# 議案に入れない所：所管事務（その中の委員間討議も）、福祉文教 9月15日の秘密会（432〜442行）、論点整理の回の所管事務・委員会運営、予算決算の互選（9月20日 138〜153行）。
# ファイル名は file_key（続き番号の3件以上は「議第86号〜議第88号.json」）
SK5_0919 = {"date": "2023-09-19", "file": "2023-09-19_sangyou-kensetsu_shinsa.txt"}
SK5_0913_RONTEN = {"date": "2023-09-13", "file": "2023-09-13_sangyou-kensetsu_ronten.txt"}
YK5_0920 = {"date": "2023-09-20", "file": "2023-09-20_yosan-kessan_shinsa.txt"}
YK5_0921 = {"date": "2023-09-21", "file": "2023-09-21_yosan-kessan_shinsa.txt"}
COMMITTEES_R5_0909 = {
    # 総務環境：論点整理は9月6日、審査は9月14日（委員長 車戸明良。欠席なし）。審査の記録の順は 82、85（51行「レジュメの順番」）。
    # 9月14日の出席の欄：（議長）水門義昭（14行。委員ではない。発言なし）、傍聴議員 坂下美千代・山腰恵一・小井戸真人（15〜17行）。
    # 切り分けの名簿は、傍聴議員の2人目・3人目（16・17行）と議長（14行）を出席議員・委員として持っている（名簿のくせは直さない。話し手としては出てこない）。
    # 9月6日の委員の発言が記録にあるのは議第82号の 31行（◆上嶋委員「市長において特別の理由があるというのは何になのか…」）と
    # 36行（○西田稔副委員長「周知方法。」。37行で委員長が論点に入れた）。どちらも委員長のまとめの論点の言葉ではないので sources に入れず、下書きの doubts に行と字を書く。
    # 議案の外の所管事務（9月14日 264〜630行。協議事項1の中の委員間討議 339〜358行を含む）は入れない。採決はどれも異議なし
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": {"date": "2023-09-06", "file": "2023-09-06_soumu-kankyou_ronten.txt"},
        "shinsa": {"date": "2023-09-14", "file": "2023-09-14_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                # 9月6日 23〜45行。本会議の質疑の言葉は24行の2つ目の文（「本会議におけます質疑はありませんでした。」）。
                # まとめは33・34・37行（32行「それを含めて…論点を整理してみたい」・35行「まだ、ほかにありませんか。」・38行「以上のような論点で…」は進め方）。
                # 33行：「まず、」「さらには、」は切れ目の言葉、「について論点になるかなということ」「という、そういう影響についてですね」は言い終わり。
                # 「…起こってきているのではないかとか、しっかり規則等々で…」は「とか、」で切った。
                # 37行：「周知方法も出ましたね」のあとの説明の部分（「ということで、周知方法と」の前まで）を論点にした。
                # 審査 52〜119行（54行から久々野支所長の説明。委員長は「説明は終わりました」と言わず66行で質疑に入る）
                "bill_numbers": ["議第82号"],
                "range": [52, 119],
                "honkaigi_line": 24,
                "source_lines": [33, 34, 37],
                "points": [
                    "条例改正の背景",
                    "この条例だけに関する以外の施設についても関連した、このような状況が起こってきているのではないか",
                    "しっかり規則等々で、同じような歩調を合わせる必要はないか",
                    "市長について、市長の権限って、どんなふうで市長が認めるんですか",
                    "どのように皆さんに、今までの条例を変えたよという周知をして、市民に使い勝手のよい施設にするには、使用方法にするにはどうするか",
                ],
                "discussion": {"held": False, "line": 114},
                "result_lines": [118],
            },
            {
                # 9月6日 47〜67行。本会議の質疑の言葉は49行。まとめは休憩（54〜55行）のあとの58〜60行（57行は前置き、61〜62行は進め方）。
                # 51行は「令和２年１２月１４日の委員会でも審査をいたしました議第１０８号」（ほかの会期の議案）の言及で、論点に入れない。
                # 58行：「について」は外した。59行：「２番目は、先ほど出ましたように、」は前置き、「というような形も含めて、経緯について」は言い終わり。
                # 60行：「そして、」「そして、今度は一番最後に出てくると思いますが、」は前置き、「それを含めて、」は切れ目、「というようなこと」は言い終わり。
                # 「これの根拠とか、関連性とか、内容」は、切ると何の根拠か分からないので1つにした。
                # 審査 124〜256行（126行から消防長の説明）
                "bill_numbers": ["議第85号"],
                "range": [124, 256],
                "honkaigi_line": 49,
                "source_lines": [58, 59, 60],
                "points": [
                    "今回の条例改正の、まず背景について、理由も含めて、どうしてこのような条例改正に至ったかという背景",
                    "経緯、どういう経緯があって、改正になったか",
                    "いろいろな事例があったら教えてください",
                    "主立って４つありますが、これの根拠とか、関連性とか、内容についても、それぞれ聞くべきではないか",
                    "条例改正の期日がそれぞれ異なっているけど、それはどうしてこういうことがあるんですか",
                    "今後の周知はどのようにされているんですか",
                ],
                "discussion": {"held": False, "line": 251},
                "result_lines": [255],
            },
        ],
    },
    # 福祉文教：論点整理は9月6日、審査は9月15日（委員長 沼津光夫、副委員長 水野千惠子。欠席なし）。審査の記録の順は 83、84、86〜88 一括。
    # 9月6日の3つは、意見が休憩中（27〜28・43〜44・53〜54行）で、委員長のまとめにも論点の項目が並ばない（29・45・55行）。論点は0で、
    # source_lines に委員長のまとめの言葉の行を持つ。40行（41行に続く）・50〜51行はほかの会期の議案・報告事項の言及（論点に入れない）。
    # 9月6日の所管事務・委員会運営（60〜150行。◆47）は入れない。
    # 9月15日の出席の欄：傍聴議員 中筬博之・上嶋希代子（14〜15行。切り分けの名簿は15行の上嶋を出席議員として持っている。話し手としては出てこない）。
    # 議案の外の所管事務（323〜486行。協議事項1の中の委員間討議 404〜417行、報告事項1の秘密会 432〜442行を含む）は入れない。
    # 議第83号は、討議をするかを起立で決めた（proposal）。採決も起立（168〜172行）。ほかは異議なし
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": {"date": "2023-09-06", "file": "2023-09-06_fukushi-bunkyou_ronten.txt"},
        "shinsa": {"date": "2023-09-15", "file": "2023-09-15_fukushi-bunkyou_shinsa.txt"},
        "bills": [
            {
                # 9月6日 22〜36行。本会議の質疑の言葉は24行（「生活困窮世帯はどのぐらいあるのか」「約１０名」）。まとめは29行
                # （「８７０名ほど外国人がみえるということで…皆さんの出された御意見を理事者側のほうへ確認する」。論点の項目は無い）。
                # 審査 52〜173行（54行から福祉部長の説明）。質疑 76〜113行。
                # 討議をするか（proposal）：申出の118行（坂下委員）から、起立の結果を告げた148行まで。123〜124行「委員間討議を行うことに異議ありますか」
                # （記録の字のまま）のあと、125〜136行で論点がこの議案にふさわしいかのやり取り、137〜139行 休憩、140〜141行「委員間討議を行うことを
                # するかしないかをまず決めたい」、142行 倉田委員、144行で委員長が坂下委員に求め、145行で小井戸委員が答え、146行「ただいま小井戸委員の
                # ほうからお話がありました論点の話で、委員間討議を行うことに賛成の委員の起立を求めます。」、147行〔賛成者起立〕、148行「起立多数です。
                # よって、委員間討議を行うこととします。」。◆13（118・120・125〜129・132・133・135・136・142・145）。
                # 委員間討議：149行「それでは、これより委員間討議を行います。」で始め、151〜163行 ◆11、164行で終了。
                # 採決は起立（166行で諮り、167〔「異議あり」〕、169行「起立によって採決をします。」、172行「起立多数です。…」）
                "bill_numbers": ["議第83号"],
                "range": [52, 173],
                "honkaigi_line": 24,
                "source_lines": [29],
                "points": [],
                "discussion": {
                    "held": True,
                    "quote_lines": [149],
                    "range": [149, 164],
                    "closing_line": 164,
                    "proposal": {"lines": [118, 148], "standing_lines": [146, 147, 148], "result": "held"},
                },
                "result_lines": [169, 172],
            },
            {
                # 9月6日 37〜47行。本会議の質疑の言葉は39行。まとめは45行（「以上のような審査方法で」。論点の項目は無い）。
                # 審査 174〜211行（210行「決しました　。」の空白は記録の字のまま）
                "bill_numbers": ["議第84号"],
                "range": [174, 211],
                "honkaigi_line": 39,
                "source_lines": [45],
                "points": [],
                "discussion": {"held": False, "line": 206},
                "result_lines": [210],
            },
            {
                # 一括審査（9月6日 48行・9月15日 216行で一括議題。採決も一括 312〜314行。312行「議第８６号から議第８８号の３件までについて」は記録の字のまま）。
                # 9月6日：本会議の質疑の言葉は50行。まとめは55行（「ただいまありました御意見を論点として」。論点の項目は無い）。58行「審査当日も一括議題として質疑」。
                # 49行「高山市荘川義務教育学校（仮称）等整備工事（電気）」（「市立」が無い）は記録の字のまま。
                # 審査 216〜315行（218行から教育委員会事務局長の説明）
                "bill_numbers": ["議第86号", "議第87号", "議第88号"],
                "range": [216, 315],
                "honkaigi_line": 50,
                "source_lines": [55],
                "points": [],
                "discussion": {"held": False, "line": 310},
                "result_lines": [314],
            },
        ],
    },
    # 産業建設：論点整理は9月6日（議第89〜93号）と9月13日（追加の議第103号。9月12日の本会議で付託）、審査は9月19日（委員長 渡辺甚一、
    # 副委員長 西本泰輝。欠席なし）。水門義昭（議長）は委員。審査の記録の順は 89〜91 一括、92、93、103（61行「レジュメの順」）。
    # 論点整理が2回あるのは、令和5年12月の福祉文教と同じ持ち方：委員会の ronten を9月6日にし、議第103号は議案の ronten で9月13日に替える。
    # 9月6日の議第89〜91号・議第92号・議第93号、9月13日の議第103号は、意見が休憩中で論点の項目が記録に無い（論点は0）。
    # 9月6日の議第93号の64〜91行（◆17。参考人としてスキー場の関係者に現地で話を聞くことを決めた。91行）は進め方の話で、論点ではない（下書きの doubts に）。
    # 9月13日は冒頭（21〜22行）で現地調査を決め、休憩（24〜26行）のあと審査方法を諮った（現地調査と参考人の話は記録に無い）。
    # 9月6日 94〜160行・9月13日 42〜64行（所管事務・委員会運営）は入れない。
    # 9月19日の出席の欄：傍聴議員 坂下美千代・榎隆司・山腰惠一・上嶋希代子（14〜17行。切り分けの名簿は15〜17行を出席議員として持っている。話し手としては出てこない）。
    # 副委員長の ○ の問い：議第89〜91号 103・105行。議案の外の所管事務（378〜710行。その中の委員間討議を含む）は入れない。
    # 議第103号は委員間討議（314〜344行）と、採決のあとの「委員会としての要望、意見」（after_vote）。ほかは異議なし
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2023-09-06", "file": "2023-09-06_sangyou-kensetsu_ronten.txt"},
        "shinsa": SK5_0919,
        "bills": [
            {
                # 一括審査（9月6日 21行・9月19日 62行で一括議題。採決も一括 115〜117行。115行「ただいま議案となっています」は記録の字のまま）。
                # 9月6日：本会議の質疑の言葉は23行。まとめは29行（「皆様方から御意見が出た部分を含めて」。論点の項目は無い）。24行は報告事項の言及。
                # 35行「その後、それぞれ採択」・36行「（建築）の請負契約の締結から」は記録の字のまま。
                # 審査 62〜118行（64行から農政部長の説明）。副委員長の ○ の問い 103・105行
                "bill_numbers": ["議第89号", "議第90号", "議第91号"],
                "range": [62, 118],
                "honkaigi_line": 23,
                "source_lines": [29],
                "points": [],
                "discussion": {"held": False, "line": 113},
                "result_lines": [117],
            },
            {
                # 9月6日 37〜51行。本会議の質疑の言葉は39行。まとめは45行（「ただいま意見のありましたとおり」。論点の項目は無い）。審査 123〜168行
                "bill_numbers": ["議第92号"],
                "range": [123, 168],
                "honkaigi_line": 39,
                "source_lines": [45],
                "points": [],
                "discussion": {"held": False, "line": 163},
                "result_lines": [167],
            },
            {
                # 9月6日 52〜93行。本会議の質疑の言葉は54行。まとめは60行（「現地を含めて視察をした後に、また審議していく」。論点の項目は無い）。
                # 64〜91行（参考人のやり取り。91行「参考人招致としては、スキー場の関係者に来ていただいて、現地でちょっと話を聞く」）は進め方で論点ではない。
                # 審査 169〜210行。170行「去る１３日に現地調査を行いましたので、それを踏まえて審査をお願いしたいと思います。」（9月13日の記録に議第93号の言葉は無い）
                "bill_numbers": ["議第93号"],
                "range": [169, 210],
                "honkaigi_line": 54,
                "source_lines": [60],
                "points": [],
                "discussion": {"held": False, "line": 205},
                "result_lines": [209],
            },
            {
                # 論点整理は9月13日 20〜41行（20行「議案第１０３号」は記録の字のまま）。本会議の質疑の言葉は32行。まとめは38行
                # （「しっかりした精査をする体制」「委員長、副委員長、事務局等にお任せ」。論点の項目は無い）。29行の「附帯決議」は定型の言葉。
                # 審査 215〜370行（216行「去る１３日に現地調査を行いましたので、それを踏まえて」）。質疑 241〜309行。
                # 委員間討議：申出は中筬委員（314行）、315行「ただいま中筬委員より委員間討議の要望が出ましたので」（「申出」でなく「要望」。記録の字のまま）、
                # 316行 松山委員が論点を足し、317〜318行で始め、319〜341行、344行で終わり。範囲は申出の314行から（令和6年9月の認第1号の1111行と同じ形）。
                # 討議の中の ○西本泰輝副委員長（333〜337行）も statements に入る。
                # 採決の前の委員長の言葉 349行（「まずはこの委員会としての意見をつけるというような話もありますけども、…採決した後にその話を進めたい」）。
                # 採決は異議なし（351〜353行）。採決のあと（after_vote）：354行で始め、355〜365行（◆中筬356・松山363・365、○西本副委員長358、委員長の言葉）、
                # 366〜368行で決めた（367〔「異議なし」〕を含む）。369行「理事者に申し上げます。…」は同じ日に理事者へ述べた言葉（conveyed_lines）。
                # 理事者は在席のまま（令和6年3月の議第39号は退席して協議）。翌日の言葉（next_day）は無い。「附帯決議」の字はこの範囲に無い。
                # 332行（討議の中、◆水門）の「参考人」の言葉は討議の発言の中のもの。相手方の氏名はどこにも写さない（319行などの氏の字も）
                "bill_numbers": ["議第103号"],
                "ronten": SK5_0913_RONTEN,
                "range": [215, 370],
                "honkaigi_line": 32,
                "source_lines": [38],
                "points": [],
                "discussion": {"held": True, "quote_lines": [315], "range": [314, 344], "closing_line": 344},
                "result_lines": [353],
                "after_vote": {
                    "shinsa": SK5_0919,
                    "announced_lines": [349],
                    "range": [354, 369],
                    "opening_line": 354,
                    "decided_lines": [366, 367, 368],
                    "irregular_lines": [],
                    "conveyed_lines": [369],
                },
            },
        ],
    },
    # 予算決算特別委員会（9月20・21・22日）。論点整理の回が無い（ronten は None）。委員は全議員（24人。欠席なし、傍聴議員の欄なし）。
    # 委員長は水門義昭（議長）、副委員長は榎隆司（互選で指名）。9月20日 138〜153行（互選。138・141行の見出しは「議長」）は範囲の外。
    # 認第1号（一般会計決算）は9月20・21日で、款ごとの区切り12（parts）。9月22日は記録の順に 認2・7・3・4・5・6・8・9、議94・95・96（どれも1件ずつ）。
    # 議案ごとの「以上で…審査を終了」の言葉が無いので、範囲の終わりは採決の結果の行。
    # 認第2号は委員間討議（申出 242行から）と起立採決。認第1号・認第5号は、討議をするかを起立で決めて、しなかった（proposal）。どちらも起立採決。
    # 議第95号は質疑0問。議第95・96号は申出を尋ねずに「委員間討議は省略」（985・1014行）。
    # 認第8号の説明の中の報第12号（680〜683行）は説明の発言の中（認第8号の explanation）
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": {"date": "2023-09-22", "file": "2023-09-22_yosan-kessan_shinsa.txt"},
        "bills": [
            # 認第1号（一般会計決算）。9月20日と21日の2日にまたがる。委員長が審査の方法を述べて（20日 156行）、款ごとに12の区切りにしている
            # （令和6年9月の認第1号と同じ持ち方。区切りの組み方は違う：令和5年は第８款消防費が総務費と一緒、区切り11は第１０款災害復旧費から第１２款予備費まで）。
            # range は説明を求める行から質疑を終結する行まで（区切り12は説明が無く、質疑を始める行から）。label は質疑を始める委員長の言葉（open_line）の中の字のまま
            # （区切り6の370行は「歳出の第１款議会費…」で、open の561行は「歳出の」が無い）。日をまたぐ区切りは無い。
            # 区切り2・4・11は質疑が無い（no_question_line）。
            # 会計管理者の歳入歳出全体の説明（20日 164〜172行）は、区切り1の説明（160行からの発言）の中にあるので、overview_explanation は持たない（None）。
            # 区切り5は、質疑を終結した（359行）あと、休憩（360〜362行）をはさんで、363〜369行：364行「発言の申出がありますので、これを許可します。」、
            # 365〜366行 ◎会計管理者（区切り2の説明の訂正。「９款環境性能割交付金」の案分の率）、367〜368行 ◎契約管財課長（区切り5の答弁の訂正。株式配当の額）、
            # 369行 委員長「議長のほうにまた発言の申込みをしておいてください、本来ならば。」。after_close（質疑を終えたあとの行の範囲）に 363〜369 を持ち、range もそこまで広げる
            # （令和7年9月の認第1号の区切り5と同じ）。367行は区切り5のもとのやり取りの late の答弁。365行は、区切り2に質疑が無く from_part も使えないので、
            # いまの欄で「区切り2の説明の訂正」と分かる置き場が無い（区切り5の late の答弁にして要約と irregular に書くしかない。下書きで決める）。
            # 区切りの中の訂正（20日 558・996行、21日 511〜512行）は、もとの説明・やり取りに付ける。
            # 討議をするか（proposal）：21日 1026行（申出を尋ねた言葉。1025行の発言の中）から1053行（「賛成が少数でありますので、この論点での委員間討議は
            # 却下をさせていただきますので、お願いいたします。」）まで。◆6（上嶋1027・1029・1033・1035、戸田1041、坂下1043）。起立は1050〜1051行、結果は1053行
            # （1052行「着席をお願いします。」は入れない）。討議はしなかったので、委員間討議の委員長の言葉の行（line）は None（言葉は proposal.standing にある）。
            # 採決は起立（1055行で諮り、1056〔「異議あり」〕、1057行「起立により採決します。」、1061行「起立多数であります。…」）。
            # 20日 1422〜1424行（残余は明日、散会）、21日 136行（開会）・1062〜1063行（散会）は区切りの外
            {
                "bill_numbers": ["認第1号"],
                "points": [],
                "ranges": [
                    {"shinsa": YK5_0920, "range": [154, 1421]},
                    {"shinsa": YK5_0921, "range": [137, 1061]},
                ],
                "method_line": {"shinsa": YK5_0920, "line": 156},
                "overview_explanation": None,
                "parts": [
                    {"no": 1, "label": "第１款市税", "shinsa": YK5_0920, "range": [159, 216], "open_line": 196, "close_line": 216},
                    {"no": 2, "label": "第２款地方譲与税から第１２款交通安全対策特別交付金まで", "shinsa": YK5_0920, "range": [217, 231], "open_line": 229, "close_line": 231, "no_question_line": 231},
                    {"no": 3, "label": "第１３款分担金及び負担金並びに第１４款使用料及び手数料", "shinsa": YK5_0920, "range": [236, 270], "open_line": 262, "close_line": 270},
                    {"no": 4, "label": "第１５款国庫支出金及び第１６款県支出金", "shinsa": YK5_0920, "range": [271, 307], "open_line": 305, "close_line": 307, "no_question_line": 307},
                    {"no": 5, "label": "第１７款財産収入から第２２款市債まで", "shinsa": YK5_0920, "range": [308, 369], "open_line": 332, "close_line": 359, "after_close": [363, 369]},
                    {"no": 6, "label": "第１款議会費、第２款総務費及び第８款消防費", "shinsa": YK5_0920, "range": [370, 1043], "open_line": 561, "close_line": 1043},
                    {"no": 7, "label": "第３款民生費及び第４款衛生費", "shinsa": YK5_0920, "range": [1048, 1421], "open_line": 1176, "close_line": 1421},
                    {"no": 8, "label": "第５款農林水産業費及び第６款商工費", "shinsa": YK5_0921, "range": [138, 601], "open_line": 229, "close_line": 601},
                    {"no": 9, "label": "第７款土木費", "shinsa": YK5_0921, "range": [606, 716], "open_line": 643, "close_line": 716},
                    {"no": 10, "label": "第９款教育費", "shinsa": YK5_0921, "range": [721, 917], "open_line": 761, "close_line": 917},
                    {"no": 11, "label": "第１０款災害復旧費から第１２款予備費まで", "shinsa": YK5_0921, "range": [922, 948], "open_line": 946, "close_line": 948, "no_question_line": 948},
                    {"no": 12, "label": "一般会計全般", "shinsa": YK5_0921, "range": [953, 1025], "open_line": 953, "close_line": 1025},
                ],
                "discussion": {
                    "held": False,
                    "shinsa": YK5_0921,
                    "line": None,
                    "proposal": {"lines": [1026, 1053], "standing_lines": [1050, 1051, 1053], "result": "not_held"},
                },
                "result_shinsa": YK5_0921,
                "result_lines": [1057, 1061],
            },
            {
                # 委員間討議：241行で申出を尋ね、242行 坂下委員の申出、243行 委員長が論点をしぼる（「決算のところでは現状のところですので」）、244行、
                # 245〜246行「委員間討議をこの点でしたいと思いますので…もし意見の中で必要ないという意見がありましたら、それもお聞きします」（異議・起立は無い）、
                # 247〜262行、263行「委員間討議を終了させていただきたいと思います。」。範囲は申出の242行から（◆10）。
                # 採決は起立（266行で諮り、267〔「異議あり」〕、268行「起立により採決します。」、272行「起立多数であります。…」）
                "bill_numbers": ["認第2号"],
                "range": [118, 272],
                "points": [],
                "discussion": {"held": True, "quote_lines": [246], "range": [242, 263], "closing_line": 263},
                "result_lines": [268, 272],
            },
            {"bill_numbers": ["認第7号"], "range": [273, 320], "points": [], "discussion": {"held": False, "line": 315}, "result_lines": [320]},
            # 365〜366行「他に御質疑はございませんか。／御質疑は尽きたようでありますので」の間に〔なし〕の行が無い（記録の字のまま）
            {"bill_numbers": ["認第3号"], "range": [325, 374], "points": [], "discussion": {"held": False, "line": 369}, "result_lines": [374]},
            {"bill_numbers": ["認第4号"], "range": [379, 441], "points": [], "discussion": {"held": False, "line": 436}, "result_lines": [441]},
            {
                # 討議をするか（proposal）：申出の573行（上嶋委員。「介護保険料の引下げ」）から586行（結果を告げた行）まで（2026-12-18、587行までから直した。587行は採決の側）。574〜577行 委員長が論点を確かめ、578行 上嶋委員、
                # 579行「この論点で委員間討議すべきだという方の採決を取りたい…起立をお願いいたします。」、580行 倉田委員（「いきなり採決に行く前に」）、
                # 581行 委員長、582行 小井戸委員、583行「委員間討議の論点として賛成だという方の御起立をお願いしたいと思います。」、584行〔賛成者起立〕、
                # 585〜587行「ありがとうございます。／少数ですので、委員間討議を省略させていただきます。／それでは、委員間討議を省略させていただきますので、
                # これより採決を行いたいと思います。」。◆4（上嶋573・578、倉田580、小井戸582）。起立は583〜584行、結果は586行。
                # 討議はしなかったので、委員間討議の委員長の言葉の行（line）は None（言葉は proposal.standing にある）。
                # 採決は起立（589行で諮り、590〔「異議あり」〕、591行「起立により採決いたします。」、595行「起立多数であります。…」）
                "bill_numbers": ["認第5号"],
                "range": [446, 595],
                "points": [],
                "discussion": {"held": False, "line": None, "proposal": {"lines": [573, 586], "standing_lines": [583, 584, 586], "result": "not_held"}},
                "result_lines": [591, 595],
            },
            # 636行「他に御質疑はございませんか」への答えが〔「異議なし」と呼ぶ者あり〕（記録の字のまま）
            {"bill_numbers": ["認第6号"], "range": [600, 645], "points": [], "discussion": {"held": False, "line": 640}, "result_lines": [645]},
            # 水道部長の説明の中に報第12号（債権の放棄）の説明（680〜683行。683行「４７６月分」は記録の字のまま）
            {"bill_numbers": ["認第8号"], "range": [650, 725], "points": [], "discussion": {"held": False, "line": 720}, "result_lines": [725]},
            {"bill_numbers": ["認第9号"], "range": [726, 796], "points": [], "discussion": {"held": False, "line": 791}, "result_lines": [796]},
            {"bill_numbers": ["議第94号"], "range": [801, 958], "points": [], "discussion": {"held": False, "line": 953}, "result_lines": [958]},
            # 質疑0問（982行で質疑を求め、983〔「なし」〕、984行で終結）。申出を尋ねずに「本件について、委員間討議は省略をさせていただきます。」（985行）。
            # 説明の第2表 継続費補正（970・976〜978行）は説明の中
            {"bill_numbers": ["議第95号"], "range": [963, 990], "points": [], "discussion": {"held": False, "line": 985}, "result_lines": [990], "no_question_line": 984},
            # 申出を尋ねずに「本件の委員間討議も省略させていただきます。」（1014行）
            {"bill_numbers": ["議第96号"], "range": [995, 1019], "points": [], "discussion": {"held": False, "line": 1014}, "result_lines": [1019]},
        ],
    },
}


# 令和5年第3回定例会（6月、reiwa5-06-teireikai）。2026-12-18。表と論点は Claude Code が記録から作った（指示書 令和5年 第10段階の C、
# 委員会の下調べ_令和5年6月.md）。範囲は「を議題とします」の行から「審査を終了します」の行まで。一括審査は無い（どれも1件ずつ）。
# 論点は委員長のまとめの文から、論点の事柄の部分を記録の字のまま「、」と「。」の切れ目で切り出す（令和5年9月と同じ切り方）。
# 論点整理の回で論点の中身が記録に無い議案（産業建設 議第58号）は、論点が0（points は空。source_lines は委員長のまとめの言葉の行）。
# 討議をするかを起立で決めた所（総務環境 議第55号。討議はしなかった）は、表の discussion.proposal。
# 委員長の問い（総務環境 議第55号の262行。副委員長が進行している間の、委員長の ○ の問い）は、表の chair_question_lines（下の check の「委員長の問い」）。
# 議案に入れない所：総務環境 6月15日の所管事務（360〜612行。その中の委員間討議も）、福祉文教 6月14日の108行から（委員会運営と「その他」）、
# 6月16日の198行から、産業建設 6月19日の133行から（秘密会 137〜143行を含む）、予算決算の互選（6月20日 83〜98行）、論点整理の回の委員会運営。
# 福祉文教の請願第1号（6月14日の参考人招致と2回目の論点整理、6月16日 108〜193行）は、新しい形と一緒に別に足す（福祉文教の bills の終わりに1件）
FB5_0606_RONTEN = {"date": "2023-06-06", "file": "2023-06-06_fukushi-bunkyou_ronten.txt"}
FB5_0616 = {"date": "2023-06-16", "file": "2023-06-16_fukushi-bunkyou_shinsa.txt"}
COMMITTEES_R5_0606 = {
    # 総務環境：論点整理は6月6日、審査は6月15日（委員長 車戸明良、副委員長 西田稔。欠席なし）。審査の記録の順は 54、55、57（54行「レジュメの順」）。
    # 6月15日の出席の欄：（議長）水門義昭・（副議長）榎隆司・福祉文教委員長 沼津光夫・産業建設委員長 渡辺甚一（14〜17行。委員ではない。発言なし）、
    # 傍聴議員 中村匠郎・山腰恵一・中筬博之・小井戸真人（18〜21行。発言なし）。
    # 6月6日は3つとも意見が休憩中（25〜26・43〜44・63〜64行）で、委員長のまとめに論点が並ぶ（28行、46〜48行、67〜70行）。
    # 議案の外の所管事務（6月15日 360〜612行。協議事項1の中の委員間討議 498〜511行を含む）は入れない。
    # 議第55号は、討議をするかを起立で決めて行わなかった（proposal）。採決も起立（283〜286行）。ほかは異議なし
    "soumu-kankyou": {
        "name": "総務環境委員会",
        "ronten": {"date": "2023-06-06", "file": "2023-06-06_soumu-kankyou_ronten.txt"},
        "shinsa": {"date": "2023-06-15", "file": "2023-06-15_soumu-kankyou_shinsa.txt"},
        "bills": [
            {
                # 6月6日 20〜37行。本会議の質疑の言葉は22行。まとめは28行（「背景、それから現状はどうだったのかということ、そして今、
                # 改正される中で、判断基準はどのように捉えているか、この３点が主立った点」）。「それから」「そして今、」は切れ目の言葉。
                # 審査 55〜123行（57行から総務部長の説明）。討議は申出なし・省略（116〜118行）
                "bill_numbers": ["議第54号"],
                "range": [55, 123],
                "honkaigi_line": 22,
                "source_lines": [28],
                "points": [
                    "背景",
                    "現状はどうだったのか",
                    "改正される中で、判断基準はどのように捉えているか",
                ],
                "discussion": {"held": False, "line": 118},
                "result_lines": [122],
            },
            {
                # 6月6日 38〜58行。本会議の質疑の言葉は40行。まとめは46〜48行（1 個人市民税、2 森林環境税、3 軽自動車税）。
                # 46行：「まず、１番の」は前置き、「を中心に論点を絞っていただいて審査する」は言い終わり。
                # 47行：「２番目については、資料の２番目、」は前置き。「ということ、そして、」「と、そして」は切れ目。
                # 「徴収方法のシステムなんかはしっかりできているのか」と「どういうふうにシステムで行うのか」は同じ事柄なので1つにした。
                # 「周知がされているか、特に…周知はできているか」は、「特に」で同じ周知の事柄を言い足しているので1つにした。
                # 48行：「次に、３番目の」は前置き、「ほかの面々についても、」「それから」「最後に、」は切れ目。
                # 「このこと自体の周知が…どのように周知をするか」は1つ（周知の事柄）。
                # 審査 128〜287行（130行から財務部長の説明）。質疑 163〜268行。
                # 委員長の問い 262行（261行 ○西田稔副委員長「委員長、交代します。」で副委員長が進行し、262行 ○車戸明良委員長が問い、
                # 263〜264行 ◎財務部長、265行 ○西田稔副委員長「委員長、交代します。」で委員長が進行に戻る）。261・265行は副委員長の進行の言葉で、
                # chair の形（委員長の ○ の行）では持てない（下書きの doubts に）。
                # 討議をするか（proposal）：申出の270行（◆上嶋委員。「討議を求める」言葉は無く、委員長が「上嶋委員の論点」として扱った）から、
                # 起立の結果を告げた279行まで。271〜272行 委員長、273行 ◆伊東委員、274行 委員長、275〜276行 ◆岩垣委員、
                # 277行「…委員間討議を行うことに賛成の委員の御起立をお願いします。」（「意義がある」は記録の字のまま）、278行〔賛成者起立〕、
                # 279行「賛成少数ですので、委員間討議は行わないというふうに決しました。」。起立の前に異議を尋ねる段は無い。
                # 討議はしなかったので、委員間討議の委員長の言葉の行（line）は None（言葉は proposal.standing にある）。
                # 採決は起立（281行で諮り、282〔「異議あり」と呼ぶ者あり〕、283行「起立によって採決をします。」、286行「起立多数です。…」）
                "bill_numbers": ["議第55号"],
                "range": [128, 287],
                "honkaigi_line": 40,
                "source_lines": [46, 47, 48],
                "points": [
                    "個人市民税の課税については、その背景",
                    "森林環境税の関係は、背景と目的",
                    "実質的１人当たり１,０００円というふうになっていますが、この実態はどのようなふうになるか",
                    "徴収方法のシステムなんかはしっかりできているのかということ、どういうふうにシステムで行うのか",
                    "周知がされているか、特に森林環境税に対しての活用方法とか住民理解などの税を取ることの反面、そういうことの周知はできているか",
                    "軽自動車税の関係は、キックボード等というふうに出てきますが、これの事業者と購入者の確認とかはしっかりできていて、どのようにして課税をするのか",
                    "ほかの車種とか、そういうものも対象になっていると想定しているのかどうか",
                    "ナンバープレートはどのように配付してどのような方法で行われるのか",
                    "このこと自体の周知が、市民は理解しているのかということで、周知方法をどうやってやるのか、それは事業者についてでも利用者についででもどのように周知をするか",
                ],
                "chair_question_lines": [262],
                "discussion": {"held": False, "line": None, "proposal": {"lines": [270, 279], "standing_lines": [277, 278, 279], "result": "not_held"}},
                "result_lines": [283, 286],
            },
            {
                # 6月6日 59〜77行。本会議の質疑の言葉は60行の終わりの部分（「本案は、…ものでありますが、本会議におけます質疑はありませんでした。」の1行）。
                # まとめは67〜70行。67行「まず最初に、」は前置き。68行は2つの文で、文ごとに分けた。69行「特に少し出ましたが、」は前置き。
                # 70行「そして、今出ましたこの案件についての」は前置き、「ということのこれらの点が…」は言い終わり。
                # 審査 292〜351行（294行から消防長の説明）。討議は申出を尋ね〔「なし」と呼ぶ者あり〕のあと「省略」の言葉なしに採決（345〜347行）
                "bill_numbers": ["議第57号"],
                "range": [292, 351],
                "honkaigi_line": 60,
                "source_lines": [67, 68, 69, 70],
                "points": [
                    "車種の機能とか、そういう部分について",
                    "納車期限が決まっているけれども、それは大丈夫なのか",
                    "もし納車が遅れた場合は、どのような対応になるのか",
                    "更新計画についてはどのような考えを持ってみえる、どういう状況なのか",
                    "旧車両の取扱いというものはどのようになされているのか",
                    "応札状況、そのような状況は、近年を含めてどのような状況で今推移しているか",
                ],
                "discussion": {"held": False, "lines": [345, 346]},
                "result_lines": [350],
            },
        ],
    },
    # 福祉文教：論点整理は6月6日（議第56号・請願第1号）と6月14日（請願第1号の2回目。参考人招致の回）、審査は6月16日
    # （委員長 沼津光夫、副委員長 水野千惠子。榎隆司（副議長）は委員。欠席なし）。審査の記録の順は 56、請願1（41行「レジュメの順」）。
    # 6月16日の出席の欄：傍聴議員 中筬博之・上嶋希代子（14〜15行。発言なし）。
    # 6月6日の58〜66行（委員会運営・視察の相談）、6月16日の198行から（所管事務・その他）は入れない。
    # 議第56号：採決は異議なし。請願第1号は、請願の審査の形（petition）で bills の終わりに足した（2026-12-18）
    "fukushi-bunkyou": {
        "name": "福祉文教委員会",
        "ronten": FB5_0606_RONTEN,
        "shinsa": FB5_0616,
        "bills": [
            {
                # 6月6日 20〜37行。本会議の質疑の言葉は22行。意見は休憩中（25〜26行）。まとめは28〜29行。
                # 28行：「１つは」は前置き、「ということ、それから、」は切れ目、「現状についても一緒に現地を見ながらちょっと検討したい」は
                # 1つ目と同じ現状の事柄の言い足しとみて、論点に分けなかった（迷った。下書きの doubts に）。「それから、今後の利用というような
                # お話もちょっとございましたので」から「今後の利用」。29行「今の施設廃止後の利用とか活用」。
                # 28行「次の論点整理として質問していただきたい」・29行「いろいろを質疑」は記録の字のまま。
                # 36行「現地調査のことでございますけれども、後でちょっとその日程については協議」（現地調査の記録は無い）。
                # 審査 42〜103行（44行から市民保健部長の説明）。討議は申出なし・省略（96〜98行）
                "bill_numbers": ["議第56号"],
                "range": [42, 103],
                "honkaigi_line": 22,
                "source_lines": [28, 29],
                "points": [
                    "現状についてを現地調査を含めて現地を確認していきたい",
                    "今後の利用",
                    "今の施設廃止後の利用とか活用",
                ],
                "discussion": {"held": False, "line": 98},
                "result_lines": [102],
            },
            {
                # 請願第1号（請願の審査の形。2026-12-18 追加。表の petition がある議案だけが shinsa.petition を持てる）。
                # 論点整理は6月6日 38〜57行（参考人招致を決めた回。◆0。休憩 41〜43行で意見は記録に無い）と、6月14日 93〜107行（2回目。ronten_more）。
                # 論点は0（論点の項目は記録に無い。令和5年9月と同じ持ち方）。6月6日の本会議の質疑の言葉は無い（39行は紹介議員の補足説明の言葉）。
                # 6月6日の sources は委員長の言葉 45・49・50・53・54・56行。47行は請願者の氏名が出るので持たない（表の hidden_names）。
                # 6月14日の sources は 94・97・101・102・105・106行（委員長の言葉）。98〜100行の委員の発言は petition.ronten_more_statements（要約）。
                # 6月14日 108行から（委員会運営と「その他」）は入れない（下書きの doubts）。
                # 審査は6月16日 108〜193行。理事者の説明・◎は無い。答えるのは紹介議員（坂下美千代委員。見出しは ◆）。
                # 質疑の終わり 157行は〔「なし」と呼ぶ者あり〕と委員長の見出しが1行（切り分けでは other の所。切り分けは変えず、表の close_line で指す）。
                # 委員間討議は、坂下委員の申出（159行）、異議を尋ねて決めた（164〜166行。起立ではない。proposal は使わない）。範囲 159〜187行。
                # 158行（申出を尋ねた言葉）は切り分けの other の所だが、行の字は委員長の言葉。
                # 採決は 190行（採択すべきものと決するに賛成の委員の起立）・191行〔賛成者起立〕・192行（起立が少数…不採択とすべきものと決しました）
                "bill_numbers": ["請願第1号"],
                "range": [108, 193],
                "honkaigi_line": None,
                "source_lines": [45, 49, 50, 53, 54, 56],
                "points": [],
                "ronten_more": [
                    {"date": "2023-06-14", "file": "2023-06-14_fukushi-bunkyou_sankounin.txt", "bill_numbers": ["請願第1号"],
                     "honkaigi_line": None, "source_lines": [94, 97, 101, 102, 105, 106], "point_nos": []},
                ],
                "discussion": {"held": True, "quote_lines": [158, 164, 166, 167], "range": [159, 187], "closing_line": 187},
                "result_lines": [190, 191, 192],
                "petition": {
                    # 紹介議員（この委員会の委員）。審査の日の ◆ のうち、この人の発言を答えとして数える
                    "introducers": ["坂下美千代"],
                    # 審査の日の始めの委員長の言葉（109〜110行。行の中の文ごと。109行の請願者の氏名を含む文は持たない）
                    "opening_lines": [109, 110],
                    "close_line": 157,
                    "result": "不採択",
                    # 参考人招致の回（6月14日 20〜89行）。22〜23行・86行は請願者の氏名が出るので持たない
                    "hearing": {
                        "shinsa": {"date": "2023-06-14", "file": "2023-06-14_fukushi-bunkyou_sankounin.txt"},
                        "range": [20, 89],
                        "witness_role": "参考人",
                        "opening_lines": [20, 21, 24, 25],
                        "explanation_lines": [26],
                        "closing_lines": [85, 89],
                    },
                    # 2回目の論点整理の回の委員の発言（6月14日 93〜107行の ◆。98〜100行）
                    "ronten_more_statements": {"shinsa": {"date": "2023-06-14", "file": "2023-06-14_fukushi-bunkyou_sankounin.txt"}, "range": [93, 107]},
                },
            },
        ],
        # 下書きに出さない氏名（請願者・医師・病院長。2026-12-18 追加）。氏名そのものは表に書かず、記録の行の中の字の位置
        # （file・line・at（行の頭から数えた字の位置、0から）・len）と、切り分けの roster の group で指す。check が実行時に記録から字を取り出し、
        # この委員会の下書きのどの欄（こちらが書く欄も、字のままの欄も）にも無いことを確かめる
        "hidden_names": {
            "roster": [{"file": "2023-06-14_fukushi-bunkyou_sankounin.txt", "group": "参考人", "who": "請願者"}],
            "spots": [
                {"file": "2023-06-06_fukushi-bunkyou_ronten.txt", "line": 47, "at": 30, "len": 3, "who": "請願者"},
                {"file": "2023-06-14_fukushi-bunkyou_sankounin.txt", "line": 22, "at": 11, "len": 3, "who": "請願者"},
                {"file": "2023-06-14_fukushi-bunkyou_sankounin.txt", "line": 55, "at": 52, "len": 2, "who": "請願者"},
                {"file": "2023-06-14_fukushi-bunkyou_sankounin.txt", "line": 29, "at": 114, "len": 2, "who": "医師"},
                {"file": "2023-06-14_fukushi-bunkyou_sankounin.txt", "line": 41, "at": 32, "len": 2, "who": "医師"},
                {"file": "2023-06-14_fukushi-bunkyou_sankounin.txt", "line": 75, "at": 59, "len": 2, "who": "医師"},
                {"file": "2023-06-16_fukushi-bunkyou_shinsa.txt", "line": 109, "at": 113, "len": 3, "who": "請願者"},
                {"file": "2023-06-16_fukushi-bunkyou_shinsa.txt", "line": 111, "at": 43, "len": 2, "who": "病院長"},
                {"file": "2023-06-16_fukushi-bunkyou_shinsa.txt", "line": 139, "at": 40, "len": 2, "who": "請願者"},
                {"file": "2023-06-16_fukushi-bunkyou_shinsa.txt", "line": 139, "at": 64, "len": 2, "who": "医師"},
                {"file": "2023-06-16_fukushi-bunkyou_shinsa.txt", "line": 150, "at": 69, "len": 2, "who": "請願者"},
            ],
        },
    },
    # 産業建設：論点整理は6月6日、審査は6月19日（委員長 渡辺甚一、副委員長 西本泰輝。水門義昭（議長）は委員。欠席なし）。
    # 6月19日の出席の欄：傍聴議員 坂下美千代・上嶋希代子（14〜15行。発言なし）。
    # 6月6日は議第58号の論点の中身が記録に無い（意見は休憩中 24〜25行。27〜32行は現地調査と地元の意見の聴取を決めた言葉）。論点は0。
    # 現地調査と地元の意見の聴取そのものは記録に無い（6月19日 42行「去る１４日に現地調査を行いましたので」）。
    # 6月6日 36〜41行（委員会運営）、6月19日 133行から（秘密会 137〜143行を含む報告事項・所管事務）は入れない。採決は異議なし
    "sangyou-kensetsu": {
        "name": "産業建設委員会",
        "ronten": {"date": "2023-06-06", "file": "2023-06-06_sangyou-kensetsu_ronten.txt"},
        "shinsa": {"date": "2023-06-19", "file": "2023-06-19_sangyou-kensetsu_shinsa.txt"},
        "bills": [
            {
                # 6月6日 20〜35行。本会議の質疑の言葉は21行の終わりの文（「本案は、…ものであり、本会議における質疑はありませんでした。」の1行）。
                # 委員長のまとめの言葉は27行（現地調査に行くことの決定）と30行（現地の人たちの意見の聴取）。論点の項目は無い。
                # 審査 41〜132行（42行「去る１４日に現地調査を行いましたので、それを踏まえて審査をお願いしたいと思います。」、44行から建設部長の説明）。
                # 討議は申出なし・省略（125〜127行）。129行「ただいま議案となっています」は記録の字のまま
                "bill_numbers": ["議第58号"],
                "range": [41, 132],
                "honkaigi_line": 21,
                "source_lines": [27, 30],
                "points": [],
                "discussion": {"held": False, "line": 127},
                "result_lines": [131],
            },
        ],
    },
    # 予算決算特別委員会（6月20日）。論点整理の回が無い（ronten は None）。委員は全議員（24人。欠席なし、傍聴議員の欄なし）。
    # 委員長は水門義昭（議長）、副委員長は榎隆司（互選で指名）。互選（83〜98行。83・86行の見出しは「議長」）は範囲の外。
    # 審査の記録の順は 59、80、60（どれも1件ずつ。審査の方法の区切りは無い）。採決はどれも異議なし。
    # 議第80号の238〜245行（◆倉田委員。不登校特例教室の問いに、委員長が「それは先ほどの議案のほうになりまして」（240行）と止め、
    # 243・245行で取り下げた）は unmatched。議第60号は質疑0問で、申出を尋ねずに「委員間討議は省略」（286行）
    "yosan-kessan": {
        "name": "予算決算特別委員会",
        "ronten": None,
        "shinsa": {"date": "2023-06-20", "file": "2023-06-20_yosan-kessan_shinsa.txt"},
        "bills": [
            # 178行「御質疑は尽きたようでありますので」の前に〔なし〕の行が無い（記録の字のまま）
            {"bill_numbers": ["議第59号"], "range": [99, 186], "points": [], "discussion": {"held": False, "line": 181}, "result_lines": [185]},
            {"bill_numbers": ["議第80号"], "range": [187, 256], "points": [], "discussion": {"held": False, "line": 251}, "result_lines": [255]},
            # 質疑0問（283行で質疑を求め、284〔「なし」〕、285行で終結）。申出を尋ねずに「本件についての委員間討議は省略させていただきます。」（286行）
            {"bill_numbers": ["議第60号"], "range": [261, 291], "points": [], "discussion": {"held": False, "line": 286}, "result_lines": [290], "no_question_line": 285},
        ],
    },
}


SESSIONS = {
    "reiwa8-03-teireikai": COMMITTEES_0303,
    "reiwa8-06-teireikai": COMMITTEES_0306,
    "reiwa8-09-teireikai": COMMITTEES_0309,
    "reiwa7-03-teireikai": COMMITTEES_R7_0303,
    "reiwa7-06-teireikai": COMMITTEES_R7_0606,
    "reiwa7-09-teireikai": COMMITTEES_R7_0909,
    "reiwa7-12-teireikai": COMMITTEES_R7_1212,
    "reiwa6-12-teireikai": COMMITTEES_R6_1212,
    "reiwa6-06-teireikai": COMMITTEES_R6_0606,
    "reiwa6-09-teireikai": COMMITTEES_R6_0909,
    "reiwa6-03-teireikai": COMMITTEES_R6_0303,
    "reiwa5-12-teireikai": COMMITTEES_R5_1212,
    "reiwa5-09-teireikai": COMMITTEES_R5_0909,
    "reiwa5-06-teireikai": COMMITTEES_R5_0606,
}

# 数字の直後の2文字には「。」も含める（「１件。」が「１件でございます」で通らないように）。
# 2文字に満たないうちに「。」が来たら、「。」までを取る（次の文の頭は見ない）
NUM_TOKEN = re.compile(r"(?:令和|平成|昭和)?[0-9０-９]+(?:[.,．，][0-9０-９]+)*(?:[^\s0-9０-９、。（）「」・,，]{2}|[^\s0-9０-９、。（）「」・,，]?。|[^\s0-9０-９、。（）「」・,，]?)")


def polite_aru_ok(tok: str, src: str) -> bool:
    """数字の直後の2文字の確かめで、要約が「６基あ（る）」、記録が「６基ございます」のように、
    数と単位は記録のままで、丁寧語の「ござい」を「あ」にしただけのときは通す（2026-12-18、令和5年9月の議第103号）。
    単位の字が無いとき（「６あ」）は通さない。"""
    if not tok.endswith("あ"):
        return False
    base = tok[:-1]
    return bool(re.search(r"[^0-9０-９.,．，]$", base)) and (base + "ござい") in src


QUOTE_REF = re.compile(r"「([^「」]+)」（(\d+(?:[・、]\d+)*)行）")
QUOTE_ANY = re.compile(r"「([^「」]+)」")
# untouched は「はい・いいえ」を求めた問いだけ（2026-12-06 決定。数字・時期・理由を尋ねた問いは入れない）
UNTOUCHED_KINDS = ("はい・いいえ",)
def is_question(s: dict | None) -> bool:
    """質疑として扱える発言：委員の ◆ と、副委員長の ○（産業建設3月の議第5号・議第12号に副委員長の質疑がある）。
    表の chair_question_lines の委員長の ○（check_draft が chair_question の印を付けたもの。2026-12-18、令和5年6月の議第55号の262行）も"""
    return bool(s) and (s["marker"] == "◆" or (s["marker"] == "○" and s["role"] == "副委員長") or s.get("chair_question") is True)


HONORIFIC = r"(委員長|副委員長|委員|議員|議長|さん|君|氏)"
# 氏と役職のあいだに入りうる字（名簿の役職が「局長」「事務局長」のとき、「（氏）議会事務局長」「（氏）教育委員会事務局長」と書かれる。2026-12-17）
OFFICE_PREFIX = r"(?:議会|教育委員会|監査委員|選挙管理委員会|農業委員会)?(?:事務)?"
# 注記の欄で、理事者・事務局の「氏＋役職」に当てる、名簿に無くても使われる役職の言い方
OFFICIAL_TITLES = ("市長", "副市長", "教育長", "事務局長", "局長", "次長", "部長", "課長", "職員", "書記", "消防長", "会計管理者")


# 氏に見えるが人を指さない言い方（市の名前、金森氏＝高山の城主の家）。注記の確かめで当てない
NOT_PERSON = ("高山市", "金森氏")
_MEMBER_SURNAMES: set[str] | None = None


def all_member_surnames() -> set[str]:
    """委員会の記録の、どれかの回の出席議員の氏（ほかの委員会の議員を「さん」で呼んだ所を、理事者と取り違えないため）。"""
    global _MEMBER_SURNAMES
    if _MEMBER_SURNAMES is None:
        _MEMBER_SURNAMES = set()
        for f in SPLIT_DIR.glob("*.speeches.json"):
            for p in json.loads(f.read_text(encoding="utf-8")).get("roster", []):
                if p["group"] == "出席議員":
                    _MEMBER_SURNAMES.add(p["name"].split("　")[0] if "　" in p["name"] else p["name"][:2])
    return _MEMBER_SURNAMES


def official_patterns(*splits: dict) -> tuple[dict[str, str], dict[str, str], set[str], set[str]]:
    """理事者・事務局（議員でない人）の 氏名→役職、氏→役職、議員の氏、理事者・事務局の役職。"""
    names: dict[str, str] = {}
    surnames: dict[str, str] = {}
    member_surnames: set[str] = set(all_member_surnames())
    roles: set[str] = set(OFFICIAL_TITLES)
    for sp in splits:
        for p in sp["roster"]:
            plain = p["name"].replace("　", "")
            sur = p["name"].split("　")[0] if "　" in p["name"] else plain[:2]
            if p["group"] == "出席議員":
                member_surnames.add(sur)
                continue
            names.setdefault(plain, p["role"])
            surnames.setdefault(sur, p["role"])
            roles.add(p["role"])
        for s in speeches(sp):
            if s["marker"] == "◎":
                sur = s["heading"][: len(s["heading"]) - len(s["role"])]
                if sur:
                    surnames.setdefault(sur, s["role"])
    return names, surnames, member_surnames, roles


def official_name_hits(text: str, *splits: dict) -> list[str]:
    """注記の文の中の、理事者・事務局の氏名と「氏＋役職」。氏名そのものは返さず、名簿の役職で返す。
    議員の氏と同じ氏は、役職が続くときだけ当てる（「さん」「君」「氏」では当てない）。"""
    names, surnames, member_surnames, roles = official_patterns(*splits)
    role_alt = "|".join(sorted((re.escape(r) for r in roles), key=len, reverse=True))
    out = []
    for nm, role in sorted(names.items()):
        if nm in text:
            out.append(f"理事者・事務局の氏名（{role}）が入っています")
    said: list[str] = []
    # 人を指さない言い方の字の中（「金森氏」の「森氏」など）は当てない
    skip = {i for w in NOT_PERSON for x in re.finditer(re.escape(w), text) for i in range(x.start(), x.end())}
    longer = surnames.keys() | member_surnames
    for sur in sorted(surnames):
        tail = role_alt if sur in member_surnames else role_alt + "|さん|君|氏"
        for m in re.finditer(re.escape(sur) + OFFICE_PREFIX + "(" + tail + ")", text):
            if m.start() in skip:
                continue
            # もっと長い氏の終わりの字（「伊東さん」の「東さん」、「小林」の「林」）なら、長い氏のほうで決める
            e = m.start() + len(sur)
            if any(len(x) > len(sur) and e - len(x) >= 0 and text[e - len(x):e] == x for x in longer):
                continue
            # 役職は、氏のあとに書かれた字で知らせる（同じ所に当たった氏が2つあっても1つに）
            msg = f"「氏＋役職」の形の名前（（氏）{m.group(0)[len(sur):]}）が入っている可能性"
            if msg not in said:
                said.append(msg)
    return out + said


def note_fields(d: dict) -> list[tuple[str, str]]:
    """下書きの注記の欄（画面に出さない）：doubts・point_clue・about_bills の clue・irregular の what・unmatched の reason・_note。"""
    out: list[tuple[str, str]] = []
    if isinstance(d.get("_note"), str):
        out.append(("_note", d["_note"]))
    for i, t in enumerate(d.get("doubts") or []):
        if isinstance(t, str):
            out.append((f"doubts[{i}]", t))
    for i, x in enumerate(d.get("irregular") or []):
        if isinstance(x, dict) and isinstance(x.get("what"), str):
            out.append((f"irregular[{i}].what", x["what"]))
    sh = d.get("shinsa") if isinstance(d.get("shinsa"), dict) else {}
    for i, e in enumerate(sh.get("exchanges") or []):
        if isinstance(e, dict) and isinstance(e.get("point_clue"), str):
            out.append((f"exchanges[{i}].point_clue", e["point_clue"]))
        ab = e.get("about_bills") if isinstance(e, dict) else None
        if isinstance(ab, dict) and isinstance(ab.get("clue"), str):
            out.append((f"exchanges[{i}].about_bills.clue", ab["clue"]))
    for i, u in enumerate(sh.get("unmatched") or []):
        if isinstance(u, dict) and isinstance(u.get("reason"), str):
            out.append((f"unmatched[{i}].reason", u["reason"]))
    # 請願の審査の形の参考人招致の回の unmatched の reason（2026-12-18 追加）
    pt = sh.get("petition") if isinstance(sh.get("petition"), dict) else {}
    hr = pt.get("hearing") if isinstance(pt.get("hearing"), dict) else {}
    for i, u in enumerate(hr.get("unmatched") or [] if isinstance(hr.get("unmatched"), list) else []):
        if isinstance(u, dict) and isinstance(u.get("reason"), str):
            out.append((f"petition.hearing.unmatched[{i}].reason", u["reason"]))
    return out


def group_key(bill_numbers: list[str]) -> str:
    return "・".join(bill_numbers)


# 下書きのファイル名（2026-12-18 追加。令和5年12月の指定管理者の一括審査（27件）で、「・」でつなぐとパスが260字を超えるため）。
# この表の会期（前からの会期）は、これまでどおり番号を「・」でつなぐ（ファイル名を変えない）。
# ほかの会期（令和5年12月から）は、番号が続いていて3件以上のまとまりだけ「議第136号〜議第162号」（始めと終わり）にする。
# 続いていないまとまり、2件のまとまり、1件の議案は「・」でつなぐ（1件はその番号）。
# まとまりの番号は、下書きの中身（bill_numbers）が正。名前から番号を読む所（show・check-bill の議案の指し方）は、どちらの形も受ける
JOINED_NAME_SESSIONS = frozenset({
    "reiwa8-03-teireikai", "reiwa8-06-teireikai", "reiwa8-09-teireikai",
    "reiwa7-03-teireikai", "reiwa7-06-teireikai", "reiwa7-09-teireikai", "reiwa7-12-teireikai",
    "reiwa6-03-teireikai", "reiwa6-06-teireikai", "reiwa6-09-teireikai", "reiwa6-12-teireikai",
})
BILL_NO = re.compile(r"^(\D+)(\d+)号$")


def range_key(bill_numbers: list[str]) -> str | None:
    """番号が続いていて3件以上のまとまりなら「議第136号〜議第162号」。そうでなければ None。"""
    if len(bill_numbers) < 3:
        return None
    ms = [BILL_NO.match(b) for b in bill_numbers]
    if not all(ms) or len({m.group(1) for m in ms}) != 1:
        return None
    ns = [int(m.group(2)) for m in ms]
    if ns != list(range(ns[0], ns[0] + len(ns))):
        return None
    return f"{bill_numbers[0]}〜{bill_numbers[-1]}"


def file_key(bill_numbers: list[str], session: str) -> str:
    """下書きのファイル名（.json を除く）・区切りのフォルダ名。前からの会期は「・」でつなぐ形のまま。"""
    if session not in JOINED_NAME_SESSIONS:
        rk = range_key(bill_numbers)
        if rk is not None:
            return rk
    return group_key(bill_numbers)


def session_of(c: dict) -> str:
    return next(s for s, cs in SESSIONS.items() if any(v is c for v in cs.values()))


def find_bill(bill: str, session: str | None = None) -> tuple[str, dict, dict]:
    """議案番号（または「・」でつないだまとまり）から、委員会のフォルダ名・委員会・まとまりを引く。
    会期を指さないときは、全部の会期から探す（2つ以上の会期に当たれば止まる）。"""
    if session is not None and session not in SESSIONS:
        sys.exit(f"会期 {session} の表がありません（{', '.join(SESSIONS)}）")
    hits = []
    for sname, committees in SESSIONS.items():
        if session is not None and sname != session:
            continue
        for cdir, c in committees.items():
            for b in c["bills"]:
                # 「・」でつないだ形・「〜」の形（file_key）のどちらでも、まとまりの1つの番号でも引ける
                if bill in (group_key(b["bill_numbers"]), range_key(b["bill_numbers"])) or bill in b["bill_numbers"]:
                    hits.append((cdir, c, b))
    if not hits:
        sys.exit(f"議案が表にありません: {bill}")
    if len(hits) > 1:
        sys.exit(f"議案 {bill} が2つ以上の会期にあります。--session で会期を指してください")
    return hits[0]


def load_lines(name: str) -> list[str]:
    return (SRC_DIR / name).read_bytes().decode("utf-8").split("\r\n")


def load_split(name: str) -> dict:
    return json.loads((SPLIT_DIR / name.replace(".txt", ".speeches.json")).read_text(encoding="utf-8"))


def speeches(split: dict) -> list[dict]:
    return [s for s in split["segments"] if s["kind"] == "speech"]


def line_body(line: str) -> str:
    """行の頭の「記号＋見出し＋全角の空白」と、頭と終わりの全角の空白を除く。"""
    m = re.match(r"^[○◆◎][^　]+　", line)
    if m:
        line = line[m.end():]
    return line.strip("　")


def speech_body(s: dict) -> str:
    """発言の全文から、頭の「記号＋見出し＋全角の空白」を除き、行を続けたもの（行頭の全角の空白も除く）。"""
    return "".join(line_body(l) for l in s["text"].split("\r\n"))


def count_sentences(text: str) -> int:
    if re.fullmatch(r"「[^「」]+」", text):
        return 1
    outside = QUOTE_ANY.sub("", text)
    return outside.count("。")


def ends_ok(text: str) -> bool:
    return text.endswith("。") or re.fullmatch(r"「[^「」]+」", text) is not None


def name_patterns(*splits: dict) -> tuple[set[str], set[str], set[str]]:
    """氏名・氏・役職の集まり。"""
    names, surnames, roles = set(), set(), set()
    for sp in splits:
        for p in sp["roster"]:
            plain = p["name"].replace("　", "")
            names.add(plain)
            roles.add(p["role"])
            if "　" in p["name"]:
                surnames.add(p["name"].split("　")[0])
            else:
                surnames.add(plain[:2])
        for s in speeches(sp):
            if s["marker"] == "◎":
                surnames.add(s["heading"][: len(s["heading"]) - len(s["role"])])
    return names, surnames, roles


def cmd_show(bill: str, session: str | None = None, part_no: int | None = None) -> None:
    _, c, b = find_bill(bill, session)
    print(f"# {file_key(b['bill_numbers'], session_of(c))}（{c['name']}）")
    if "parts" in b:
        show_parts(b, part_no)
        return
    if part_no is not None:
        sys.exit(f"{bill} は区切り（parts）を持たない議案です")
    rnt = b.get("ronten", c["ronten"])
    if rnt is None:
        print("## 論点整理：この委員会には論点整理の回（の記録）が無い（ronten は null）")
    else:
        r_lines = load_lines(rnt["file"])
        print(f"## 論点整理 {rnt['date']} {rnt['file']}")
        if b["honkaigi_line"] is None:
            print("[本会議の質疑の言葉：記録に無い（honkaigi_shitsugi は null）]")
        else:
            print(f"[{b['honkaigi_line']}] {r_lines[b['honkaigi_line'] - 1]}")
        for ln in b["source_lines"]:
            print(f"[{ln}] {r_lines[ln - 1]}")
        more_nos = {no for m in b.get("ronten_more", []) for no in m["point_nos"]}
        for i, p in enumerate(b["points"], 1):
            if i not in more_nos:
                print(f"  論点{i}: {p}")
        for m in b.get("ronten_more", []):
            m_lines = load_lines(m["file"])
            print(f"## 論点整理（もう1つの回。{'・'.join(m['bill_numbers'])}" + (f"。{m['committee']}" if "committee" in m else "") + f"）{m['date']} {m['file']}")
            if m["honkaigi_line"] is None:
                print("[本会議の質疑の言葉：記録に無い（honkaigi_shitsugi は null）]")
            else:
                print(f"[{m['honkaigi_line']}] {m_lines[m['honkaigi_line'] - 1]}")
            for ln in m["source_lines"]:
                print(f"[{ln}] {m_lines[ln - 1]}")
            for no in m["point_nos"]:
                print(f"  論点{no}: {b['points'][no - 1]}")
        if not b["points"]:
            print("  論点: なし")
    rg = b.get("rengou")
    if rg:
        # 連合審査会（2026-12-16 追加。令和6年12月の議第100号）：説明と質疑は連合審査会の記録
        ra, rz = rg["range"]
        r_lines2 = load_lines(rg["shinsa"]["file"])
        print(f"\n## 連合審査会（{rg['name']}） {rg['shinsa']['date']} {rg['shinsa']['file']} 範囲 {ra}〜{rz}")
        print(f"[{rg['opening_line']}] {r_lines2[rg['opening_line'] - 1]}")
        for s in speeches(load_split(rg["shinsa"]["file"])):
            if ra <= s["start_line"] <= rz:
                print(f"\n[{s['start_line']}-{s['end_line']}] {s['marker']} {s['heading']}（{s['role']}）")
                print(s["text"].replace("\r\n", "\n"))
    a, z = b["range"]
    dis = b["discussion"]
    shn = b.get("shinsa", c["shinsa"])
    print(f"\n## 議案審査 {shn['date']} {shn['file']} 範囲 {a}〜{z}" + (f" / 委員間討議 {dis['range'][0]}〜{dis['range'][1]}" if dis["held"] else "")
          + (f" / 討議をするかを決めた所 {dis['proposal']['lines'][0]}〜{dis['proposal']['lines'][1]}（起立 {dis['proposal']['standing_lines']}、{dis['proposal']['result']}）" if "proposal" in dis else ""))
    print(f"[{a}] {load_lines(shn['file'])[a - 1]}")
    for s in speeches(load_split(shn["file"])):
        if a <= s["start_line"] <= z:
            print(f"\n[{s['start_line']}-{s['end_line']}] {s['marker']} {s['heading']}（{s['role']}）")
            print(s["text"].replace("\r\n", "\n"))
    pt = b.get("petition")
    if pt:
        # 請願の審査の形（2026-12-18 追加）：参考人招致の回と、2回目の論点整理の回の範囲の発言
        print(f"\n## 請願の審査の形: 紹介議員 {pt['introducers']} / 始めの言葉 {pt['opening_lines']}行 / 質疑の終わり {pt['close_line']}行 / 結果 {pt['result']}")
        for title, sh_, (ha, hz) in (("参考人招致の回", pt["hearing"]["shinsa"], pt["hearing"]["range"]),
                                     ("2回目の論点整理の回", pt["ronten_more_statements"]["shinsa"], pt["ronten_more_statements"]["range"])):
            print(f"\n## {title} {sh_['date']} {sh_['file']} 範囲 {ha}〜{hz}")
            for s in speeches(load_split(sh_["file"])):
                if ha <= s["start_line"] <= hz:
                    print(f"\n[{s['start_line']}-{s['end_line']}] {s['marker']} {s['heading']}（{s['role']}）")
                    print(s["text"].replace("\r\n", "\n"))


def show_parts(b: dict, part_no: int | None) -> None:
    """区切りを持つ議案（3月の議第28号）。--part が無ければ表の中身、あれば区切りの範囲の発言を出す。"""
    if part_no is None:
        for r in b["ranges"]:
            print(f"範囲 {r['shinsa']['date']} {r['range'][0]}〜{r['range'][1]}")
        for k in ("method_line",):
            v = b[k]
            print(f"審査の方法 {v['shinsa']['date']} [{v['line']}] {load_lines(v['shinsa']['file'])[v['line'] - 1]}")
        v = b["overview_explanation"]
        if v is None:
            print("予算全体の説明：持たない（区切り1の説明の中にある。令和7年9月の認第1号）")
        else:
            print(f"予算全体の説明 {v['shinsa']['date']} {v['lines']}")
        for pt in b["parts"]:
            ls = load_lines(pt["shinsa"]["file"])
            print(f"\n区切り{pt['no']}「{pt['label']}」 {pt['shinsa']['date']} {pt['range'][0]}〜{pt['range'][1]}")
            print(f"  [{pt['open_line']}] {ls[pt['open_line'] - 1]}")
            print(f"  [{pt['close_line']}] {ls[pt['close_line'] - 1]}")
            if "after_close" in pt:
                print(f"  質疑を終えたあとの行の範囲 {pt['after_close'][0]}〜{pt['after_close'][1]}")
        print("\n（区切りの発言は show <議案番号> --part <no>）")
        return
    pt = next((x for x in b["parts"] if x["no"] == part_no), None)
    if pt is None:
        sys.exit(f"区切り {part_no} が表にありません")
    a, z = pt["range"]
    shn = pt["shinsa"]
    print(f"## 区切り{pt['no']}「{pt['label']}」 {shn['date']} {shn['file']} 範囲 {a}〜{z} / 質疑を始める行 {pt['open_line']} / 終える行 {pt['close_line']}")
    print(f"[{a}] {load_lines(shn['file'])[a - 1]}")
    for s in speeches(load_split(shn["file"])):
        if a <= s["start_line"] <= z:
            print(f"\n[{s['start_line']}-{s['end_line']}] {s['marker']} {s['heading']}（{s['role']}）")
            print(s["text"].replace("\r\n", "\n"))


def part_end(part: dict) -> int:
    """区切りの、やり取り・late の答弁を置いてよい行の上の端（その行は含まない）。ふつうは質疑を終える行（close_line）。
    after_close（質疑を終えたあとの行の範囲。2026-12-13 追加。令和7年9月の認第1号の区切り5の389〜392行）があれば、その終わりの次の行"""
    if "after_close" in part:
        return part["after_close"][1] + 1
    return part["close_line"]


def check_quotes(where: str, text: str | None, lines: list[str], errs: list[str], need: bool = True) -> None:
    if text is None:
        return
    refs = QUOTE_REF.findall(text)
    if need and not refs:
        errs.append(f"{where}: 「…」（○行）の形が見当たりません: {text}")
    for q, nums in refs:
        ns = [int(n) for n in re.split(r"[・、]", nums)]
        if not any(1 <= n <= len(lines) and q in lines[n - 1] for n in ns):
            errs.append(f"{where}: 「{q}」が {nums} 行にありません")


def check_line_texts(where: str, items, want_lines: list[int], lines: list[str], errs: list[str]) -> None:
    """[{line, text}] の行が want_lines と同じで、text がその行と一字も同じ。"""
    if not isinstance(items, list):
        errs.append(f"{where} は配列")
        return
    got = [v.get("line") for v in items]
    if got != want_lines:
        errs.append(f"{where} の行は {want_lines}（今 {got}）")
        return
    for v in items:
        if v.get("text") != line_body(lines[v["line"] - 1]):
            errs.append(f"{where}: text が {v['line']} 行と一字も同じではありません")


def check_honkaigi(rt: dict, want_line: int | None, lines: list[str], errs: list[str]) -> None:
    """ronten.honkaigi_shitsugi。表の行が None なら null。そうでなければ行が表と同じで、text がその行の全文か、行の中の1文
    （行の頭か「。」のすぐあとから始まり「。」で終わる。2026-12-11 追加。令和7年3月の福祉文教）。"""
    v = rt.get("honkaigi_shitsugi")
    if want_line is None:
        if "honkaigi_shitsugi" not in rt or v is not None:
            errs.append("ronten.honkaigi_shitsugi は null（本会議の質疑の言葉が記録に無い議案）")
        return
    if not isinstance(v, dict) or v.get("line") != want_line:
        errs.append(f"ronten.honkaigi_shitsugi の行は [{want_line}]（今 {[v.get('line')] if isinstance(v, dict) else v}）")
        return
    body = line_body(lines[want_line - 1])
    txt = v.get("text") or ""
    if txt == body:
        return
    i = body.find(txt) if txt else -1
    if i < 0 or body.count(txt) != 1 or not txt.endswith("。") or not (i == 0 or body[i - 1] == "。"):
        errs.append(f"ronten.honkaigi_shitsugi: text が {want_line} 行の全文でも、その行の中の1文でもありません")


def first_question_line(sp: dict, dis_q: list[int], default: int) -> int:
    """範囲の最初の質疑（◆・副委員長の ○。委員間討議の所は除く）の行。無ければ default。"""
    qs = [ln for ln, s in sp.items() if is_question(s) and ln not in dis_q]
    return min(qs) if qs else default


def check_explanation_list(where: str, exs, sp: dict, first_q: int, all_a: list[int], used_a: list[int], errs: list[str]) -> list[int]:
    """説明の {lines, role} の配列（説明した人ごと、記録の順）。2026-12-16 追加（区切りでない下書きの、説明した人が2人以上の
    議案と、連合審査会の説明）。lines は範囲の中の ◎ の開始行で、最初の質疑の行より前。role が見出しの役職。
    最初の説明は範囲の最初の ◎。使った行を used_a に足し、行を返す。"""
    if not isinstance(exs, list):
        errs.append(f"{where} は {{lines, role}} の配列")
        return []
    ex_lines: list[int] = []
    for i, ex in enumerate(exs, 1):
        if not isinstance(ex, dict) or set(ex) != {"lines", "role"} or not ex.get("lines"):
            errs.append(f"{where} {i}: lines（空でない）と role だけを持つ")
            continue
        roles_ = set()
        for ln in ex["lines"]:
            s = sp.get(ln)
            if not s or s["marker"] != "◎":
                errs.append(f"{where} {i}: {ln} は範囲の中の ◎ の開始行ではありません")
                continue
            if ln >= first_q:
                errs.append(f"{where} {i}: {ln} 行は最初の質疑の行（{first_q}）より後。説明に入れてよいのは前の ◎ だけ")
            roles_.add(s["role"])
            used_a.append(ln)
            ex_lines.append(ln)
        if roles_ and roles_ != {ex.get("role")}:
            errs.append(f"{where} {i}: role「{ex.get('role')}」が見出しの役職 {sorted(roles_)} と違います")
    if ex_lines != sorted(ex_lines):
        errs.append(f"{where} は記録の順に")
    if all_a and ex_lines and ex_lines[0] != all_a[0]:
        errs.append(f"{where} の最初は範囲の最初の ◎（{all_a[0]} 行）")
    return ex_lines


def is_part_path(path: Path) -> bool:
    """区切りの下書き（drafts/<会期>/<委員会>/<議案番号>/partNN.json）か。置き場所の深さで決める。"""
    p = path.resolve()
    try:
        rel = p.relative_to(DRAFTS_ROOT.resolve())
    except ValueError:
        return p.parent.name.startswith("議第")
    return len(rel.parts) == 4


def draft_paths(session: str) -> list[Path]:
    """merge で集める1つの下書き。区切りの下書き（議案のフォルダの中の partNN.json）は、ここでは集めない
    （part_folders で見つけ、assemble_parts で1つの議案に組み立てる）。"""
    return [p for p in sorted((DRAFTS_ROOT / session).rglob("*.json")) if not is_part_path(p)]


def part_folders(session: str) -> list[Path]:
    """区切りを持つ議案のフォルダ（part00.json があるもの）。"""
    return sorted(p.parent for p in (DRAFTS_ROOT / session).rglob("part00.json") if is_part_path(p))


def assemble_parts(folder: Path) -> dict:
    """区切りの下書き（part00〜partNN）を、まとめたファイルの1つの議案に組み立てる。
    これまでの形（shinsa に exchanges・discussion・results）は変えず、overall と shinsa.parts・shinsa.dates を足す。
    やり取りは区切りの下書きのまま一字も変えず（no は区切りの中の番号）、頭に part（区切りの no）と
    seq（議案を通した番号）を足して、区切りの順（記録の順）に1列に並べる。
    やり取りの中の late・chair（position を含む）・untouched はそのまま運ばれる。区切りの no_question は、
    持つ区切り（質疑が無い区切り）だけ、区切りの中に同じ名前で運ぶ。"""
    p0 = json.loads((folder / "part00.json").read_text(encoding="utf-8"))
    parts, exchanges = [], []
    seq = 0
    for x in p0["overall"]["parts"]:
        d = json.loads((folder / f"part{x['no']:02d}.json").read_text(encoding="utf-8"))
        sh = d["shinsa"]
        first = seq + 1
        for e in sh["exchanges"]:
            seq += 1
            exchanges.append({"part": x["no"], "seq": seq, **e})
        part = {
            "no": d["part"]["no"],
            "label": d["part"]["label"],
            "date": sh["date"],
            "file": sh["file"],
            "range": sh["range"],
            "open": sh["open"],
            "close": sh["close"],
        }
        # 質疑が無い区切り（表の no_question_line）だけ、no_question を区切りの中にそのまま運ぶ
        if "no_question" in sh:
            part["no_question"] = sh["no_question"]
        part.update(
            {
                "explanation": sh["explanation"],
                "seq_range": [first, seq],
                "unmatched": sh["unmatched"],
                "doubts": d["doubts"],
                "irregular": d["irregular"],
            }
        )
        parts.append(part)
    return {
        "session": p0["session"],
        "bill_numbers": p0["bill_numbers"],
        "committee": p0["committee"],
        "ronten": None,
        "overall": {"method": p0["overall"]["method"], "overview_explanation": p0["overall"]["overview_explanation"]},
        "shinsa": {
            "dates": sorted({p["date"] for p in parts}),
            "date": p0["shinsa"]["date"],
            "file": p0["shinsa"]["file"],
            "parts": parts,
            "exchanges": exchanges,
            "discussion": p0["shinsa"]["discussion"],
            "results": p0["shinsa"]["results"],
            # 採決のあとの委員長の言葉（全体のファイルにある議案だけ。令和6年9月の認第1号）
            **({"chair_after": p0["shinsa"]["chair_after"]} if "chair_after" in p0["shinsa"] else {}),
            # 採決のあとの協議（全体のファイルにある議案だけ。令和6年3月の議第39号。2026-12-17 追加）。中身はそのまま
            **({"after_vote": p0["shinsa"]["after_vote"]} if "after_vote" in p0["shinsa"] else {}),
        },
        "doubts": p0["doubts"],
        "irregular": p0["irregular"],
    }


def check_after_vote(tav: dict, av, c: dict, result_shinsa: dict, result_lines: list[int], irregular, errs: list[str], check_numbers, check_names,
                     disc: dict | None = None, sh: dict | None = None) -> list[tuple[int, str]]:
    """採決のあとの協議（shinsa.after_vote。2026-12-17 追加。令和6年3月の予算決算 議第39号の全体のファイル）。
    表の議案の after_vote（shinsa・range・opening_line・decided_lines・irregular_lines・next_day）と照らす。
    下書きの形：{date, file, range, opening: {line, text}, statements: [{no, lines, speaker, summary} か {chair: true, line, text}],
    decided: [{line, text}], next_day: {date, file, words: [{line, role, text}]}}
    表に announced_lines があれば、下書きは announced（[{line, text}]。採決の前の委員長の言葉）も持つ（2026-12-17 追加）。
    disc は表の委員間討議（closing_line を見る）、sh は下書きの shinsa（討議・採決の結果などと二重でないかを見る）。
    2026-12-18 に広げた（令和5年9月の産業建設 議第103号。区切りでない議案の下書き）：表に next_day が無ければ下書きも next_day を持たない。
    表に conveyed_lines（同じ日に委員長が理事者に述べた言葉）があれば、下書きは conveyed（{date, file, words: [{line, text}]}）を持つ。
    statements の委員の発言に、副委員長の ○ も入れる（範囲の ◆・◎・副委員長の ○ がちょうど1回ずつ）。
    statements の委員・議会事務局長の発言に使った行と記号（[(行, 記号)]）を返す（区切りでない議案は、議案の範囲の数えに足す）"""
    W = "shinsa.after_vote"
    used_marks: list[tuple[int, str]] = []
    sh_ = tav["shinsa"]
    lines = load_lines(sh_["file"])
    split = load_split(sh_["file"])
    a, z = tav["range"]
    # 表そのものの確かめ：協議は採決の結果より後（同じ日の記録）、翌日の行はその日の最初の議案の範囲より前
    if sh_ != result_shinsa or a <= max(result_lines):
        errs.append(f"表の after_vote の範囲 {a}〜{z} が、採決の結果（{result_shinsa['date']} {max(result_lines)} 行）より後の同じ日の記録ではありません")
    # 翌日の言葉（next_day）は、表にあるときだけ（2026-12-18。令和5年9月の議第103号は無い）
    nd = tav.get("next_day")
    if nd is not None:
        first_next = [x["range"][0] for x in c["bills"] if "range" in x and x.get("shinsa", c["shinsa"]) == nd["shinsa"]]
        if first_next and max(nd["lines"]) >= min(first_next):
            errs.append(f"表の after_vote の翌日の行 {nd['lines']} が、その日の最初の議案の範囲（{min(first_next)} 行〜）より前ではありません")
    # 同じ日に委員長が理事者に述べた言葉（表の conveyed_lines。2026-12-18 追加。令和5年9月の議第103号の369行）：協議の範囲の中で、
    # 決まったこと（decided_lines）より後の、委員長の発言の中の行
    cvl = tav.get("conveyed_lines")
    if cvl is not None:
        if not isinstance(cvl, list) or not cvl or cvl != sorted(set(cvl)):
            errs.append(f"表の after_vote の conveyed_lines {cvl} は、記録の順の行の配列（重なり無し）")
            cvl = []
        for ln in cvl:
            s = next((x for x in speeches(split) if x["start_line"] <= ln <= x["end_line"]), None)
            if not (a <= ln <= z) or ln <= max(tav["decided_lines"]) or not s or s["marker"] != "○" or s["role"] != "委員長":
                errs.append(f"表の after_vote の conveyed_lines の {ln} 行は、協議の範囲 {a}〜{z} の中の、決まったこと（{max(tav['decided_lines'])} 行）より後の委員長の発言の中の行ではありません")
    # 採決の前の委員長の言葉（表の announced_lines。2026-12-17 追加。3月21日 1552〜1553行）：委員間討議の終わり（表の closing_line）より後、
    # 採決の結果の行（表の result_lines）より前の、同じ日の委員長の発言の中の行
    ann = tav.get("announced_lines")
    if ann is not None:
        closing = (disc or {}).get("closing_line")
        if not isinstance(ann, list) or not ann or ann != sorted(set(ann)):
            errs.append(f"表の after_vote の announced_lines {ann} は、記録の順の行の配列（重なり無し）")
        elif closing is None or (disc or {}).get("shinsa", result_shinsa) != result_shinsa:
            errs.append("表の after_vote の announced_lines は、委員間討議（closing_line）がある議案で、討議と採決の結果が同じ日の記録のときだけ持てる")
        else:
            r_split = load_split(result_shinsa["file"])
            for ln in ann:
                if not (closing < ln < min(result_lines)):
                    errs.append(f"表の after_vote の announced_lines の {ln} 行が、委員間討議の終わり（{closing} 行）より後、採決の結果の行（{result_lines}）より前ではありません")
                    continue
                s = next((x for x in speeches(r_split) if x["start_line"] <= ln <= x["end_line"]), None)
                if not s or s["marker"] != "○" or s["role"] != "委員長":
                    errs.append(f"表の after_vote の announced_lines の {ln} 行は、委員長の発言の中の行ではありません")
    keys = {"date", "file", "range", "opening", "statements", "decided"} | ({"next_day"} if nd is not None else set()) | ({"announced"} if ann is not None else set()) | ({"conveyed"} if cvl is not None else set())
    if not isinstance(av, dict):
        errs.append(f"表では採決のあとの協議がある議案なので、{W}（{'・'.join(k for k in ('date', 'file', 'range', 'opening', 'statements', 'decided', 'next_day', 'announced', 'conveyed') if k in keys)}）を入れる")
        return used_marks
    if set(av) != keys:
        errs.append(f"{W} が持つのは {'・'.join(sorted(keys))} だけ（今 {sorted(av)}）")
    if ann is None and "announced" in av:
        errs.append(f"{W}.announced は、表に採決の前の委員長の言葉（announced_lines）がある議案だけが持つ")
    if ann is not None and "announced" in av:
        an = av.get("announced")
        check_line_texts(f"{W}.announced", an, ann, load_lines(result_shinsa["file"]), errs)
        for v in an if isinstance(an, list) else []:
            if not isinstance(v, dict) or set(v) != {"line", "text"}:
                errs.append(f"{W}.announced {v.get('line') if isinstance(v, dict) else v}行: 持つのは line・text だけ")
        # 二重にしない：委員間討議（quotes・closing・委員長の言葉）・採決の結果・chair_after と、協議の opening・decided・委員長の言葉
        other: dict[int, str] = {}
        dsh = sh or {}
        ds = dsh.get("discussion") if isinstance(dsh.get("discussion"), dict) else {}
        for k in ("quotes", "statements"):
            for v in ds.get(k) or []:
                if isinstance(v, dict) and isinstance(v.get("line"), int):
                    other.setdefault(v["line"], f"discussion.{k}")
        if isinstance(ds.get("closing"), dict) and isinstance(ds["closing"].get("line"), int):
            other.setdefault(ds["closing"]["line"], "discussion.closing")
        for k in ("results", "chair_after"):
            for v in dsh.get(k) or []:
                if isinstance(v, dict) and isinstance(v.get("line"), int):
                    other.setdefault(v["line"], k)
        if isinstance(av.get("opening"), dict) and isinstance(av["opening"].get("line"), int):
            other.setdefault(av["opening"]["line"], "after_vote.opening")
        for v in ((av.get("conveyed") or {}).get("words") or []) if isinstance(av.get("conveyed"), dict) else []:
            if isinstance(v, dict) and isinstance(v.get("line"), int):
                other.setdefault(v["line"], "after_vote.conveyed")
        for k in ("decided", "statements"):
            for v in av.get(k) or []:
                if isinstance(v, dict) and isinstance(v.get("line"), int):
                    other.setdefault(v["line"], f"after_vote.{k}")
        for v in an if isinstance(an, list) else []:
            if isinstance(v, dict) and v.get("line") in other:
                errs.append(f"{W}.announced {v['line']}行: {other[v['line']]} と同じ行です（二重に入れない）")
    for k, want in (("date", sh_["date"]), ("file", sh_["file"]), ("range", tav["range"])):
        if av.get(k) != want:
            errs.append(f"{W}.{k} は {want}（今 {av.get(k)!r}）")
    op = av.get("opening")
    if not isinstance(op, dict) or set(op) != {"line", "text"}:
        errs.append(f"{W}.opening は {{line, text}}")
    else:
        check_line_texts(f"{W}.opening", [op], [tav["opening_line"]], lines, errs)
    check_line_texts(f"{W}.decided", av.get("decided"), tav["decided_lines"], lines, errs)
    for v in av.get("decided") or []:
        if isinstance(v, dict) and set(v) != {"line", "text"}:
            errs.append(f"{W}.decided {v.get('line')}行: 持つのは line・text だけ")
    # 協議の発言
    sp = {s["start_line"]: s for s in speeches(split) if a <= s["start_line"] <= z}
    # 委員の ◆・議会事務局長などの ◎ と、副委員長の ○（2026-12-18 追加。令和5年9月の議第103号の358行）
    want_q = sorted(ln for ln, s in sp.items() if s["marker"] in ("◆", "◎") or is_question(s))
    sts = av.get("statements")
    if not isinstance(sts, list):
        errs.append(f"{W}.statements は配列")
        sts = []
    chair_sts = [x for x in sts if isinstance(x, dict) and x.get("chair") is True]
    member_sts = [x for x in sts if not (isinstance(x, dict) and x.get("chair") is True)]
    if [x.get("no") if isinstance(x, dict) else None for x in member_sts] != list(range(1, len(member_sts) + 1)):
        errs.append(f"{W}.statements の委員・議会事務局長の発言の no は 1 から順に")
    taken = {tav["opening_line"], *tav["decided_lines"], *(cvl or [])}
    used_chair: list[int] = []
    for cs in chair_sts:
        ln = cs.get("line")
        w = f"{W} 委員長の言葉 {ln}行"
        if set(cs) - {"chair", "line", "text"}:
            errs.append(f"{w}: 持ってよい項目は chair・line・text だけ（今 {sorted(cs)}）")
        if not isinstance(ln, int) or not (a <= ln <= z):
            errs.append(f"{w}: 行が協議の範囲 {a}〜{z} の中にありません")
            continue
        s = next((x for x in speeches(split) if x["start_line"] <= ln <= x["end_line"]), None)
        if not s or s["marker"] != "○" or s["role"] != "委員長":
            errs.append(f"{w}: 委員長の発言の中の行ではありません")
        txt = cs.get("text")
        if not txt or txt not in line_body(lines[ln - 1]):
            errs.append(f"{w}: text がその行にそのままありません（要約しない）")
        if ln in taken:
            errs.append(f"{w}: opening・decided" + ("・conveyed" if cvl else "") + " の行と同じ行です（二重に入れない）")
        if ln in used_chair:
            errs.append(f"{w}: 同じ行が2回使われています")
        used_chair.append(ln)
    used: list[int] = []
    for st in member_sts:
        if not isinstance(st, dict):
            errs.append(f"{W}.statements: dict にする")
            continue
        w = f"{W} 発言{st.get('no')}"
        if set(st) - {"no", "lines", "speaker", "summary"}:
            errs.append(f"{w}: 持ってよい項目は no・lines・speaker・summary だけ（今 {sorted(st)}）")
        src, who, marks = "", set(), set()
        for ln in st.get("lines") or []:
            s = sp.get(ln)
            if not s or not (s["marker"] in ("◆", "◎") or is_question(s)):
                errs.append(f"{w}: lines {ln} は協議の範囲の中の ◆・◎ の開始行ではありません（副委員長の ○ も可）")
                continue
            marks.add(s["marker"])
            # 委員（副委員長の ○ も）は氏名、委員でも理事者でもない議会事務局長（◎）は役職だけ
            who.add(s["role"] if s["marker"] == "◎" else s["speaker"])
            src += speech_body(s)
            used.append(ln)
            used_marks.append((ln, s["marker"]))
        if not st.get("lines"):
            errs.append(f"{w}: lines がありません")
        if who and who != {st.get("speaker")}:
            errs.append(f"{w}: speaker「{st.get('speaker')}」が見出し（委員は氏名、◎ は役職）{sorted(who)} と違います")
        summ = st.get("summary") or ""
        n = count_sentences(summ)
        mx = 4 if "◎" in marks else 3
        if not (1 <= n <= mx) or not ends_ok(summ):
            errs.append(f"{w}: 要約は1〜{mx}文（今 {n} 文）で「。」で終わる")
        check_numbers(w, summ, src)
        check_names(w, summ)
        # 議会事務局長は役職だけ：協議の範囲の ◎ の見出しの氏（見出しから役職を除いたもの）が要約に無いこと
        # （名簿の役職は「局長」などで、check_names の「氏＋役職」の形では当たらないことがあるため）
        for s in sp.values():
            if s["marker"] == "◎":
                sur = s["heading"][: len(s["heading"]) - len(s["role"])]
                if sur and sur in summ:
                    errs.append(f"{w}: ◎ の話し手の氏「{sur}」が入っています（役職だけにする）")
    order = [(x.get("line") if x in chair_sts else min(x.get("lines") or [0])) if isinstance(x, dict) else None for x in sts]
    if any(not isinstance(v, int) for v in order) or order != sorted(order):
        errs.append(f"{W}.statements は、委員長の言葉も含めて記録の順に")
    dup = sorted({ln for ln in used if used.count(ln) > 1})
    if dup:
        errs.append(f"{W}: 同じ ◆・◎ が2回使われています: {dup}")
    miss = sorted(set(want_q) - set(used))
    if miss:
        errs.append(f"{W}: statements に入っていない ◆・◎" + ("・副委員長の ○" if any(sp[x]["marker"] == "○" for x in miss) else "") + f": {miss}")
    # 不規則発言（〔発言する者あり〕など）は statements に入れず、irregular に行だけ
    irr_lines = {ln for i in irregular or [] if isinstance(i, dict) for ln in (i.get("lines") or [])}
    for ln in tav["irregular_lines"]:
        if ln not in irr_lines:
            errs.append(f"{W}: {ln} 行（不規則発言）が irregular にありません")
    # 翌日の言葉（委員長と市長。記録の字のまま。cut_ok_lines の行は、文の切れ目で止めて引いてよい）
    # 22日 90行（委員長の言葉）も、頭の市長への呼びかけを含めて行の字のまま（記録の字のままの欄なので、氏名の確かめはかけない）
    # 同じ日に委員長が理事者に述べた言葉（conveyed。2026-12-18 追加。記録の字のまま。氏名の確かめはかけない）
    if cvl is not None:
        cv = av.get("conveyed")
        if not isinstance(cv, dict) or set(cv) != {"date", "file", "words"}:
            errs.append(f"{W}.conveyed は {{date, file, words}}")
        elif cv.get("date") != sh_["date"] or cv.get("file") != sh_["file"]:
            errs.append(f"{W}.conveyed の date・file は {sh_['date']}・{sh_['file']}（協議と同じ日の記録）")
        else:
            check_line_texts(f"{W}.conveyed.words", cv.get("words"), cvl, lines, errs)
            for v in cv.get("words") if isinstance(cv.get("words"), list) else []:
                if not isinstance(v, dict) or set(v) != {"line", "text"}:
                    errs.append(f"{W}.conveyed.words {v.get('line') if isinstance(v, dict) else v}行: 持つのは line・text だけ")
    elif "conveyed" in av:
        errs.append(f"{W}.conveyed は、表に同じ日の理事者への言葉（conveyed_lines）がある議案だけが持つ")
    if nd is None:
        if "next_day" in av:
            errs.append(f"{W}.next_day は、表に翌日の言葉（next_day）がある議案だけが持つ")
        return used_marks
    nx = av.get("next_day")
    if not isinstance(nx, dict) or set(nx) != {"date", "file", "words"}:
        errs.append(f"{W}.next_day は {{date, file, words}}")
        return used_marks
    if nx.get("date") != nd["shinsa"]["date"] or nx.get("file") != nd["shinsa"]["file"]:
        errs.append(f"{W}.next_day の date・file は {nd['shinsa']['date']}・{nd['shinsa']['file']}")
        return used_marks
    n_lines = load_lines(nd["shinsa"]["file"])
    n_split = load_split(nd["shinsa"]["file"])
    words = nx.get("words")
    if not isinstance(words, list) or [v.get("line") if isinstance(v, dict) else None for v in words] != nd["lines"]:
        errs.append(f"{W}.next_day.words の行は {nd['lines']}")
        return used_marks
    for v in words:
        ln = v["line"]
        w = f"{W}.next_day {ln}行"
        if set(v) != {"line", "role", "text"}:
            errs.append(f"{w}: 持つのは line・role・text だけ")
        s = next((x for x in speeches(n_split) if x["start_line"] <= ln <= x["end_line"]), None)
        if not s or s["role"] != v.get("role"):
            errs.append(f"{w}: role「{v.get('role')}」がその行を含む発言の見出しの役職（{s['role'] if s else None}）と違います")
        body = line_body(n_lines[ln - 1])
        txt = v.get("text") or ""
        if txt == body:
            continue
        if ln in nd.get("cut_ok_lines", []) and txt and body.startswith(txt) and txt.endswith("。"):
            continue
        errs.append(f"{w}: text がその行と一字も同じではありません" + ("（文の切れ目で止めるなら、行の頭から「。」まで）" if ln in nd.get("cut_ok_lines", []) else ""))
    return used_marks


ABOUT_BILLS_KEYS = {"bills", "clue"}


def check_about_bills(w: str, e: dict, b: dict, sp: dict, s_lines: list[str], errs: list[str]) -> None:
    """やり取りの about_bills（{bills, clue}）。表のまとまりに about_bills_allowed があるときだけ持てる。
    bills はまとまりの bill_numbers の中の番号（重なりなし、まとまりの順）。空の配列なら clue は null（どの議案とも決めない問い）。
    bills があれば clue は「…」（○行）の形で、「」の中がその行にそのままあり、行はこのやり取りの問いか答弁の発言の中。
    項目が無い・null も「付けない」と読む。"""
    v = e["about_bills"]
    if not b.get("about_bills_allowed"):
        errs.append(f"{w}: about_bills は、表で about_bills_allowed のまとまり（指定管理者の一括審査）だけが持つ")
        return
    if v is None:
        return
    if not isinstance(v, dict) or set(v) != ABOUT_BILLS_KEYS:
        errs.append(f"{w}: about_bills は {{bills, clue}}（今 {v!r}）")
        return
    bills, clue = v["bills"], v["clue"]
    if not isinstance(bills, list) or not all(isinstance(x, str) for x in bills):
        errs.append(f"{w}: about_bills.bills は議案番号の配列")
        return
    if not bills:
        if clue is not None:
            errs.append(f"{w}: about_bills.bills が空なら clue は null")
        return
    out = [x for x in bills if x not in b["bill_numbers"]]
    if out:
        errs.append(f"{w}: about_bills.bills {out} がこのまとまりの議案（bill_numbers）にありません")
        return
    if len(set(bills)) != len(bills):
        errs.append(f"{w}: about_bills.bills に同じ番号が2つあります")
    if bills != [x for x in b["bill_numbers"] if x in bills]:
        errs.append(f"{w}: about_bills.bills はまとまりの順に（{[x for x in b['bill_numbers'] if x in bills]}）")
    if not isinstance(clue, str) or not clue:
        errs.append(f"{w}: about_bills.bills があるのに clue がありません")
        return
    check_quotes(w + " about_bills.clue", clue, s_lines, errs)
    spans = []
    for ln in list(e.get("question_lines") or []) + [x for a_ in e.get("answers") or [] if isinstance(a_, dict) and not a_.get("source_file") for x in a_.get("lines") or []]:
        s = sp.get(ln)
        if s:
            spans.append((s["start_line"], s["end_line"]))
    for _q, nums in QUOTE_REF.findall(clue):
        for n in (int(x) for x in re.split(r"[・、]", nums)):
            if not any(a_ <= n <= z_ for a_, z_ in spans):
                errs.append(f"{w}: about_bills.clue の {n} 行が、このやり取りの問いか答弁の発言の中にありません")


def discussion_start(tdis: dict, result_lines: list[int]) -> int:
    """全体のファイル（part00）の範囲の始め：委員間討議の範囲の始め（討議があれば）、討議をするかを決めた所（proposal）の始め、
    委員間討議の委員長の言葉の行のうち、いちばん前（2026-12-18。令和5年9月の認第1号は討議をしなかった。それまでは討議の範囲の始め）"""
    xs = []
    if tdis["held"]:
        xs.append(tdis["range"][0])
    if "proposal" in tdis:
        xs.append(tdis["proposal"]["lines"][0])
    xs += [x for x in [tdis.get("line")] + list(tdis.get("lines") or []) if isinstance(x, int)]
    return min(xs or [min(result_lines)])


PROPOSAL_RESULTS = {"held": True, "not_held": False}


def check_proposal_table(tdis: dict, b: dict, a: int, z: int, errs: list[str]) -> tuple[int, int] | None:
    """表の discussion.proposal（討議をするかを決めた所。2026-12-18 追加。令和5年9月の福祉文教 議第83号、予算決算 認第1号・認第5号）。
    {lines: [始め, 終わり], standing_lines: [起立を求めた行, 〔賛成者起立〕の行, 結果を告げた行], result: "held"|"not_held"}。
    範囲は議案の範囲の中で、委員間討議の範囲・委員長の言葉の行・採決の結果の行・採決のあとの協議と重ならない。result は held と同じ向き"""
    tp = tdis["proposal"]
    if not isinstance(tp, dict) or set(tp) != {"lines", "standing_lines", "result"}:
        errs.append(f"表の discussion.proposal は {{lines, standing_lines, result}}（今 {tp!r}）")
        return None
    pa, pz = tp["lines"]
    if not (a <= pa <= pz <= z):
        errs.append(f"表の discussion.proposal の範囲 {pa}〜{pz} が議案の範囲 {a}〜{z} の中にありません")
    if tp["result"] not in PROPOSAL_RESULTS or PROPOSAL_RESULTS[tp["result"]] is not tdis["held"]:
        errs.append(f"表の discussion.proposal.result「{tp['result']}」が discussion.held（{tdis['held']}）と食い違います（held なら \"held\"、そうでなければ \"not_held\"）")
    st = tp["standing_lines"]
    if not isinstance(st, list) or not st or st != sorted(set(st)) or not all(pa <= x <= pz for x in st):
        errs.append(f"表の discussion.proposal.standing_lines {st} は、範囲 {pa}〜{pz} の中の行を記録の順に（重なり無し）")
    other = []
    if tdis["held"]:
        other.append(("委員間討議の範囲", tdis["range"][0], tdis["range"][1]))
    for x in [tdis.get("line")] + list(tdis.get("lines") or []) + list(tdis.get("quote_lines") or []) + [tdis.get("closing_line")]:
        if isinstance(x, int):
            other.append(("委員間討議の委員長の言葉の行", x, x))
    for x in b.get("result_lines") or []:
        other.append(("採決の結果の行", x, x))
    av = b.get("after_vote")
    if av:
        other.append(("採決のあとの協議の範囲", av["range"][0], av["range"][1]))
        for x in av.get("announced_lines") or []:
            other.append(("採決の前の委員長の言葉の行", x, x))
    for what, x0, x1 in other:
        if not (x1 < pa or pz < x0):
            errs.append(f"表の discussion.proposal の範囲 {pa}〜{pz} が{what}（{x0}〜{x1}）と重なっています")
    return pa, pz


def check_proposal(dp, tdis: dict, held, d_sp: dict, d_split: dict, d_lines: list[str], errs: list[str], check_numbers, check_names) -> list[int]:
    """下書きの shinsa.discussion.proposal（討議をするかを決めた所。2026-12-18 追加）。
    {lines, statements, standing: [{line, text}], result}。lines・standing の行・result が表と同じ（result は discussion.held とも食い違わない）。
    statements は委員間討議の statements と同じ形（委員・副委員長の ○ は {no, lines, speaker, summary}、委員長の言葉は {chair: true, line, text}）で、
    範囲の ◆・副委員長の ○ がちょうど1回ずつ、委員長の言葉も含めて記録の順。standing の行は statements の委員長の言葉に二重に入れない。
    使った ◆・○ の行を返す（議案の範囲の数えに足す）"""
    W = "shinsa.discussion.proposal"
    tp = tdis["proposal"]
    pa, pz = tp["lines"]
    if not isinstance(dp, dict):
        errs.append(f"表では討議をするかを決めた所がある議案なので、{W}（lines・statements・standing・result）を入れる")
        return []
    if set(dp) != {"lines", "statements", "standing", "result"}:
        errs.append(f"{W} が持つのは lines・statements・standing・result だけ（今 {sorted(dp)}）")
    if dp.get("lines") != tp["lines"]:
        errs.append(f"{W}.lines は {tp['lines']}（今 {dp.get('lines')!r}）")
    if dp.get("result") != tp["result"]:
        errs.append(f"{W}.result は表の「{tp['result']}」（今 {dp.get('result')!r}）")
    elif PROPOSAL_RESULTS.get(dp.get("result")) is not held:
        errs.append(f"{W}.result「{dp.get('result')}」が shinsa.discussion.held（{held!r}）と食い違います")
    std = dp.get("standing")
    check_line_texts(f"{W}.standing", std, tp["standing_lines"], d_lines, errs)
    for v in std if isinstance(std, list) else []:
        if not isinstance(v, dict) or set(v) != {"line", "text"}:
            errs.append(f"{W}.standing {v.get('line') if isinstance(v, dict) else v}行: 持つのは line・text だけ")
    sts = dp.get("statements")
    if not isinstance(sts, list):
        errs.append(f"{W}.statements は配列")
        sts = []
    chair_sts = [x for x in sts if isinstance(x, dict) and x.get("chair") is True]
    member_sts = [x for x in sts if not (isinstance(x, dict) and x.get("chair") is True)]
    if [x.get("no") if isinstance(x, dict) else None for x in member_sts] != list(range(1, len(member_sts) + 1)):
        errs.append(f"{W}.statements の委員の発言の no は 1 から順に")
    taken = set(tp["standing_lines"])
    used_chair: list[int] = []
    for cs in chair_sts:
        ln = cs.get("line")
        w = f"{W} 委員長の言葉 {ln}行"
        if set(cs) - {"chair", "line", "text"}:
            errs.append(f"{w}: 持ってよい項目は chair・line・text だけ（今 {sorted(cs)}）")
        if not isinstance(ln, int) or not (pa <= ln <= pz):
            errs.append(f"{w}: 行が討議をするかを決めた所の範囲 {pa}〜{pz} の中にありません")
            continue
        s = next((x for x in speeches(d_split) if x["start_line"] <= ln <= x["end_line"]), None)
        if not s or s["marker"] != "○" or s["role"] != "委員長":
            errs.append(f"{w}: 委員長の発言の中の行ではありません")
        txt = cs.get("text")
        if not txt or txt not in line_body(d_lines[ln - 1]):
            errs.append(f"{w}: text がその行にそのままありません（要約しない）")
        if ln in taken:
            errs.append(f"{w}: standing の行と同じ行です（二重に入れない）")
        if ln in used_chair:
            errs.append(f"{w}: 同じ行が2回使われています")
        used_chair.append(ln)
    want = sorted(ln for ln, s in d_sp.items() if pa <= ln <= pz and is_question(s))
    used: list[int] = []
    for st in member_sts:
        if not isinstance(st, dict):
            errs.append(f"{W}.statements: dict にする")
            continue
        w = f"{W} 発言{st.get('no')}"
        if set(st) - {"no", "lines", "speaker", "summary"}:
            errs.append(f"{w}: 持ってよい項目は no・lines・speaker・summary だけ（今 {sorted(st)}）")
        src, who = "", set()
        for ln in st.get("lines") or []:
            s = d_sp.get(ln)
            if not is_question(s) or not (pa <= ln <= pz):
                errs.append(f"{w}: lines {ln} は討議をするかを決めた所の ◆（または副委員長の ○）の開始行ではありません")
                continue
            who.add(s["speaker"])
            src += speech_body(s)
            used.append(ln)
        if not st.get("lines"):
            errs.append(f"{w}: lines がありません")
        if who and who != {st.get("speaker")}:
            errs.append(f"{w}: speaker「{st.get('speaker')}」が見出しの氏名 {sorted(who)} と違います")
        summ = st.get("summary") or ""
        n = count_sentences(summ)
        if not (1 <= n <= 3) or not ends_ok(summ):
            errs.append(f"{w}: 要約は1〜3文（今 {n} 文）で「。」で終わる")
        check_numbers(w, summ, src)
        check_names(w, summ)
    order = [(x.get("line") if x in chair_sts else min(x.get("lines") or [0])) if isinstance(x, dict) else None for x in sts]
    if any(not isinstance(v, int) for v in order) or order != sorted(order):
        errs.append(f"{W}.statements は、委員長の言葉も含めて記録の順に")
    dup = sorted({ln for ln in used if used.count(ln) > 1})
    if dup:
        errs.append(f"{W}: 同じ ◆ が2回使われています: {dup}")
    miss = sorted(set(want) - set(used))
    if miss:
        errs.append(f"{W}: statements に入っていない ◆（副委員長の ○ を含む）: {miss}")
    return used


# ===== 請願の審査の形（shinsa.petition。2026-12-18 追加。令和5年6月の福祉文教 請願第1号） =====
# 採決の結果の印（表の petition.result・下書きの shinsa.petition.result）。これまでの議案（原案可決・認定など）は印を持たない
PETITION_RESULTS = ("採択", "不採択")
# 下書きの話し手の書き方
GREETING_MAX = 20  # 挨拶の欄（hearing.greetings）に入れてよい発言の字数の上限（見出しを除く本文）
WITNESS_SPEAKER = "請願者（参考人）"
NAME_CHARS = re.compile(r"[\u4e00-\u9fff々ヶ]{2,4}")


def introducer_role(speaker: str) -> str:
    """紹介議員の答えの話し手の書き方（「紹介議員（坂下美千代委員）」）。"""
    return f"紹介議員（{speaker}委員）"


# 公開用の写し（記録の原文の氏名を「●」に置きかえたもの。public_redact.py）の中で流したとき、hidden_names の確かめを飛ばした
# 委員会の名前（2026-12-18）。照合の道具は、ここが空でなければ「飛ばした」と1行出す
HIDDEN_REDACTED: set[str] = set()
REDACTED_NAME = re.compile(r"[●　]+")


def hidden_names(c: dict) -> tuple[dict[str, set[str]], list[str]]:
    """委員会の表の hidden_names（下書きに出さない氏名）を、記録から取り出す。氏名そのものは表に無い。
    返すのは {who: 字の集まり} と、表の誤り（記録の字の位置がずれているなど）。誤りの文に氏名は入れない。
    取り出した字がどれも「●」だけのときは、公開用の写し（置きかえ済み）とみて、確かめを飛ばす（空を返し、HIDDEN_REDACTED に入れる）。
    一部だけ「●」のときは誤り"""
    hn = c.get("hidden_names")
    out: dict[str, set[str]] = collections.defaultdict(set)
    errs: list[str] = []
    redacted = 0
    if not hn:
        return {}, []
    for r in hn.get("roster") or []:
        ps = [p for p in load_split(r["file"])["roster"] if p["group"] == r["group"]]
        if not ps:
            errs.append(f"表の hidden_names.roster: {r['file']} の roster に group「{r['group']}」がありません")
        for p in ps:
            if REDACTED_NAME.fullmatch(p["name"]):
                redacted += 1
                continue
            out[r["who"]].add(p["name"].replace("　", ""))
            if "　" in p["name"]:
                out[r["who"]].add(p["name"].split("　")[0])
    for sp_ in hn.get("spots") or []:
        ls = load_lines(sp_["file"])
        ln, at, n = sp_["line"], sp_["at"], sp_["len"]
        w = sp_.get("who")
        if not (1 <= ln <= len(ls)) or at < 0 or at + n > len(ls[ln - 1]):
            errs.append(f"表の hidden_names.spots: {sp_['file']} {ln}行 {at}字目から {n}字が行の外です")
            continue
        s = ls[ln - 1][at:at + n]
        if REDACTED_NAME.fullmatch(s):
            redacted += 1
            continue
        if not NAME_CHARS.fullmatch(s):
            errs.append(f"表の hidden_names.spots: {sp_['file']} {ln}行 {at}字目から {n}字が名前の字（漢字2〜4字）ではありません（記録の字の位置がずれた可能性）")
            continue
        out[w].add(s)
    # 同じ人（who）の字は、いちばん短いもの（氏）から始まる
    for w, ss in out.items():
        short = min(ss, key=len)
        if any(not x.startswith(short[:2]) for x in ss):
            errs.append(f"表の hidden_names: 「{w}」の字が、記録の場所によって違います（位置のずれの可能性）")
    if redacted:
        if out:
            errs.append(f"表の hidden_names: 記録の一部だけが「●」に置きかえてあります（{redacted} か所）")
            return dict(out), errs
        HIDDEN_REDACTED.add(c.get("name", "?"))
        return {}, errs
    return dict(out), errs


def hidden_redacted_note() -> str:
    """公開用の写しの中で流して、hidden_names の確かめを飛ばしたときの1行（飛ばしていなければ空）。"""
    if not HIDDEN_REDACTED:
        return ""
    return f"出さない氏名：公開用の写し（記録の氏名は「●」に置きかえ済み）なので、確かめを飛ばした（{'・'.join(sorted(HIDDEN_REDACTED))}）"


def hidden_name_hits(d, hidden: dict[str, set[str]], path: str = "") -> list[str]:
    """下書きのすべての欄（文字・キー）から、出さない氏名を探す。返すのは「欄: 誰の氏名」（氏名そのものは返さない）。"""
    hits: list[str] = []
    if isinstance(d, dict):
        for k, v in d.items():
            hits += hidden_name_hits(k, hidden, f"{path}.{k}(キー)" if path else f"{k}(キー)")
            hits += hidden_name_hits(v, hidden, f"{path}.{k}" if path else str(k))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            hits += hidden_name_hits(v, hidden, f"{path}[{i}]")
    elif isinstance(d, str):
        for who, ss in sorted(hidden.items()):
            if any(s in d for s in ss):
                hits.append(f"{path}: {who}の氏名（または氏）が入っています")
    return hits


def is_sentence_of(txt, body: str) -> bool:
    """txt が body の中の1つ以上の文（行の頭か「。」のすぐあとから始まり「。」で終わる）か。"""
    if not isinstance(txt, str) or not txt.endswith("。"):
        return False
    i = body.find(txt)
    while i >= 0:
        if i == 0 or body[i - 1] == "。":
            return True
        i = body.find(txt, i + 1)
    return False


def check_petition(tp: dict, b: dict, dp, sh: dict, s_split: dict, s_lines: list[str], errs: list[str], check_numbers, check_names) -> dict:
    """下書きの shinsa.petition（請願の審査の形）。表の petition がある議案だけ（check_draft から呼ぶ）。
    返すのは数の一覧（check の出力用）"""
    W = "shinsa.petition"
    info: dict = {}
    keys = {"introducers", "opening", "close", "result", "hearing", "ronten_more_statements"}
    if not isinstance(dp, dict):
        errs.append(f"表では請願の審査の議案なので、{W}（{'・'.join(sorted(keys))}）を入れる")
        return info
    if set(dp) != keys:
        errs.append(f"{W} が持つのは {'・'.join(sorted(keys))}（今 {sorted(dp)}）")
    if dp.get("introducers") != tp["introducers"]:
        errs.append(f"{W}.introducers は表の {tp['introducers']}（今 {dp.get('introducers')!r}）")
    # 結果の印
    res = dp.get("result")
    if res not in PETITION_RESULTS or res != tp["result"]:
        errs.append(f"{W}.result は表の「{tp['result']}」（{'・'.join(PETITION_RESULTS)} のどれか。今 {res!r}）")
    last = (sh.get("results") or [{}])[-1] if isinstance(sh.get("results"), list) and sh.get("results") else {}
    lt = last.get("text") if isinstance(last, dict) else None
    if isinstance(lt, str) and res in PETITION_RESULTS:
        ok = ("不採択" in lt) if res == "不採択" else ("採択" in lt and "不採択" not in lt)
        if not ok:
            errs.append(f"{W}.result「{res}」が、採決の結果の行（{last.get('line')}行）の字と合いません")
    # 審査の日の始めの委員長の言葉（行の中の文）
    op = dp.get("opening")
    if not isinstance(op, list) or not op:
        errs.append(f"{W}.opening は {{line, text}} の配列（表の opening_lines {tp['opening_lines']} の行の中の文）")
        op = []
    seen = []
    for v in op:
        if not isinstance(v, dict) or set(v) != {"line", "text"}:
            errs.append(f"{W}.opening: {{line, text}} だけを持つ（今 {v!r}）")
            continue
        ln = v["line"]
        if ln not in tp["opening_lines"]:
            errs.append(f"{W}.opening: {ln} 行は表の opening_lines {tp['opening_lines']} にありません")
            continue
        if not is_sentence_of(v["text"], line_body(s_lines[ln - 1])):
            errs.append(f"{W}.opening {ln}行: text がその行の中の文（行の頭か「。」のすぐあとから「。」まで）ではありません")
        if (ln, v["text"]) in seen:
            errs.append(f"{W}.opening {ln}行: 同じ文が2回あります")
        elif seen and (ln < seen[-1][0] or (ln == seen[-1][0] and line_body(s_lines[ln - 1]).find(v["text"]) < line_body(s_lines[ln - 1]).find(seen[-1][1]))):
            errs.append(f"{W}.opening は記録の順に")
        seen.append((ln, v["text"]))
    if {x for x, _ in seen} != set(tp["opening_lines"]) and op:
        errs.append(f"{W}.opening は表の opening_lines {tp['opening_lines']} のどの行からも1文以上")
    # 質疑の終わりの委員長の言葉（〔「なし」と呼ぶ者あり〕と委員長の見出しが1行の所も受ける）
    cl = dp.get("close")
    chair_heads = {s["heading"] for s in speeches(s_split) if s["marker"] == "○" and s["role"] == "委員長"}
    if not isinstance(cl, dict) or set(cl) != {"line", "text"} or cl.get("line") != tp["close_line"]:
        errs.append(f"{W}.close は {{line, text}}（line は表の close_line {tp['close_line']}）")
    else:
        raw = s_lines[cl["line"] - 1]
        t = cl.get("text")
        if not (isinstance(t, str) and t and (t == line_body(raw) or any(raw.endswith("○" + h + "　" + t) for h in chair_heads))):
            errs.append(f"{W}.close: text が {cl['line']} 行の委員長の言葉（行の字のまま、または行の中の「○委員長の見出し　」のあとの字）と一字も同じではありません")
        q_last = max([x for e in sh.get("exchanges") or [] for x in (e.get("question_lines") or []) + [y for an in e.get("answers") or [] for y in an.get("lines") or []]] + [x for u in sh.get("unmatched") or [] for x in u.get("lines") or []] or [0])
        if not (q_last < cl["line"] < b["discussion"].get("range", [10**9])[0]):
            errs.append(f"{W}.close: {cl['line']} 行は、最後のやり取り（{q_last} 行）より後で、委員間討議の範囲より前にする")
    # 参考人招致の回
    th = tp["hearing"]
    hd = dp.get("hearing")
    hkeys = {"date", "file", "range", "opening", "explanation", "exchanges", "unmatched", "greetings", "closing"}
    if not isinstance(hd, dict):
        errs.append(f"{W}.hearing（{'・'.join(sorted(hkeys))}）を入れる")
        hd = {}
    elif set(hd) != hkeys:
        errs.append(f"{W}.hearing が持つのは {'・'.join(sorted(hkeys))}（今 {sorted(hd)}）")
    for k, want in (("date", th["shinsa"]["date"]), ("file", th["shinsa"]["file"]), ("range", th["range"])):
        if hd and hd.get(k) != want:
            errs.append(f"{W}.hearing.{k} は {want}（今 {hd.get(k)!r}）")
    h_lines = load_lines(th["shinsa"]["file"])
    h_split = load_split(th["shinsa"]["file"])
    ha, hz = th["range"]
    hsp = {s["start_line"]: s for s in speeches(h_split) if ha <= s["start_line"] <= hz}
    check_line_texts(f"{W}.hearing.opening", hd.get("opening"), th["opening_lines"], h_lines, errs)
    check_line_texts(f"{W}.hearing.closing", hd.get("closing"), th["closing_lines"], h_lines, errs)
    for k in ("opening", "closing"):
        for v in hd.get(k) or []:
            if isinstance(v, dict) and set(v) != {"line", "text"}:
                errs.append(f"{W}.hearing.{k} {v.get('line')}行: 持つのは line・text だけ")
    intro = set(tp["introducers"])
    witness = th["witness_role"]
    used: list[int] = []

    def who_of(s: dict) -> str | None:
        """答える人の書き方：請願者（参考人）か紹介議員。どちらでもなければ None"""
        if s["marker"] == "◎" and s["role"] == witness:
            return WITNESS_SPEAKER
        if s["marker"] == "◆" and s["speaker"] in intro:
            return introducer_role(s["speaker"])
        return None

    ex = hd.get("explanation")
    if not isinstance(ex, dict) or set(ex) != {"lines", "speaker", "summary"}:
        errs.append(f"{W}.hearing.explanation は {{lines, speaker, summary}}")
    else:
        if ex["lines"] != th["explanation_lines"]:
            errs.append(f"{W}.hearing.explanation.lines は表の {th['explanation_lines']}（今 {ex['lines']!r}）")
        src = ""
        for ln in ex["lines"] if isinstance(ex["lines"], list) else []:
            s = hsp.get(ln)
            if not s or s["marker"] != "◎" or s["role"] != witness:
                errs.append(f"{W}.hearing.explanation: {ln} 行は範囲の中の ◎（{witness}）の開始行ではありません")
                continue
            src += speech_body(s)
            used.append(ln)
        if ex["speaker"] != WITNESS_SPEAKER:
            errs.append(f"{W}.hearing.explanation.speaker は「{WITNESS_SPEAKER}」")
        summ = ex["summary"] or ""
        n = count_sentences(summ)
        info["説明の要約の文"] = n
        if not (1 <= n <= 8) or not ends_ok(summ):
            errs.append(f"{W}.hearing.explanation: 要約は1〜8文（今 {n} 文）で「。」で終わる")
        check_numbers(f"{W}.hearing.explanation", summ, src)
        check_names(f"{W}.hearing.explanation", summ)
    hex_ = hd.get("exchanges")
    if not isinstance(hex_, list):
        errs.append(f"{W}.hearing.exchanges は配列")
        hex_ = []
    if [e.get("no") if isinstance(e, dict) else None for e in hex_] != list(range(1, len(hex_) + 1)):
        errs.append(f"{W}.hearing.exchanges の no は 1 から順に")
    n_intro = 0
    order: list[int] = []
    for e in hex_:
        if not isinstance(e, dict):
            continue
        w = f"{W}.hearing やり取り{e.get('no')}"
        if set(e) != {"no", "questioner", "question_lines", "question_summary", "answers"}:
            errs.append(f"{w}: 持つのは no・questioner・question_lines・question_summary・answers（今 {sorted(e)}）")
        q_src, q_who = "", set()
        for ln in e.get("question_lines") or []:
            s = hsp.get(ln)
            if not s or s["marker"] != "◆":
                errs.append(f"{w}: question_lines {ln} は範囲の中の ◆ の開始行ではありません")
                continue
            q_who.add(s["speaker"])
            q_src += speech_body(s)
            used.append(ln)
            order.append(ln)
        if not e.get("question_lines"):
            errs.append(f"{w}: question_lines がありません")
        if q_who and q_who != {e.get("questioner")}:
            errs.append(f"{w}: questioner「{e.get('questioner')}」が見出しの氏名 {sorted(q_who)} と違います")
        qs = e.get("question_summary") or ""
        n = count_sentences(qs)
        if not (1 <= n <= 2) or not ends_ok(qs):
            errs.append(f"{w}: 問いの要約は1〜2文（今 {n} 文）で「。」で終わる")
        check_numbers(w + " 問い", qs, q_src)
        check_names(w + " 問い", qs)
        if not e.get("answers"):
            errs.append(f"{w}: answers がありません")
        for ai, an in enumerate(e.get("answers") or [], 1):
            wa = f"{w} 答え{ai}"
            if not isinstance(an, dict) or set(an) != {"lines", "role", "summary"} or not an.get("lines"):
                errs.append(f"{wa}: lines（空でない）・role・summary だけを持つ")
                continue
            a_src, a_who = "", set()
            for ln in an["lines"]:
                s = hsp.get(ln)
                who = who_of(s) if s else None
                if who is None:
                    errs.append(f"{wa}: {ln} 行は範囲の中の、請願者（◎ {witness}）か紹介議員（◆ {sorted(intro)}）の発言の開始行ではありません")
                    continue
                if min(e.get("question_lines") or [0]) > ln:
                    errs.append(f"{wa}: {ln} 行は問いより前です")
                a_who.add(who)
                a_src += speech_body(s)
                used.append(ln)
                order.append(ln)
                if who != WITNESS_SPEAKER:
                    n_intro += 1
            if a_who and a_who != {an.get("role")}:
                errs.append(f"{wa}: role「{an.get('role')}」が {sorted(a_who)} と違います")
            summ = an.get("summary") or ""
            n = count_sentences(summ)
            if not (1 <= n <= 4) or not ends_ok(summ):
                errs.append(f"{wa}: 答えの要約は1〜4文（今 {n} 文）で「。」で終わる")
            check_numbers(wa, summ, a_src)
            check_names(wa, summ)
    if order != sorted(order):
        errs.append(f"{W}.hearing.exchanges は記録の順に")
    hum = hd.get("unmatched")
    if not isinstance(hum, list):
        errs.append(f"{W}.hearing.unmatched は配列（無ければ空）")
        hum = []
    for u in hum:
        if not isinstance(u, dict) or set(u) != {"lines", "speaker", "reason"} or not u.get("lines") or not u.get("reason"):
            errs.append(f"{W}.hearing.unmatched: lines（空でない）・speaker・reason だけを持つ（今 {u!r}）")
            continue
        for ln in u["lines"]:
            s = hsp.get(ln)
            if not s or s["marker"] not in ("◆", "◎"):
                errs.append(f"{W}.hearing.unmatched {ln}: 範囲の中の ◆・◎ の開始行ではありません")
                continue
            want = WITNESS_SPEAKER if s["marker"] == "◎" and s["role"] == witness else (s["speaker"] if s["marker"] == "◆" else None)
            if want is None or u["speaker"] != want:
                errs.append(f"{W}.hearing.unmatched {ln}: speaker は「{want}」（今 {u['speaker']!r}）")
            used.append(ln)
    hgr = hd.get("greetings")
    if not isinstance(hgr, list):
        errs.append(f"{W}.hearing.greetings は配列（無ければ空）")
        hgr = []
    for g in hgr:
        if not isinstance(g, dict) or set(g) != {"lines", "speaker"} or not g.get("lines"):
            errs.append(f"{W}.hearing.greetings: lines（空でない）・speaker だけを持つ（今 {g!r}）")
            continue
        for ln in g["lines"]:
            s = hsp.get(ln)
            if not s or s["marker"] not in ("◆", "◎"):
                errs.append(f"{W}.hearing.greetings {ln}: 範囲の中の ◆・◎ の開始行ではありません")
                continue
            want = WITNESS_SPEAKER if s["marker"] == "◎" and s["role"] == witness else (s["speaker"] if s["marker"] == "◆" else None)
            if want is None or g["speaker"] != want:
                errs.append(f"{W}.hearing.greetings {ln}: speaker は「{want}」（今 {g['speaker']!r}）")
            body = speech_body(s)
            if len(body) > GREETING_MAX or "ありがとう" not in body:
                errs.append(f"{W}.hearing.greetings {ln}: 挨拶だけの発言（{GREETING_MAX} 字以下で「ありがとう」を含む）ではありません（{len(body)} 字）")
            used.append(ln)
    want_all = sorted(ln for ln, s in hsp.items() if s["marker"] in ("◆", "◎"))
    dup = sorted({x for x in used if used.count(x) > 1})
    if dup:
        errs.append(f"{W}.hearing: 同じ発言が2回使われています: {dup}")
    miss = sorted(set(want_all) - set(used))
    if miss:
        errs.append(f"{W}.hearing: どこにも入っていない ◆・◎: {miss}")
    info["参考人招致"] = f"範囲 {ha}〜{hz} / ◆ {sum(1 for s in hsp.values() if s['marker'] == '◆')} ◎ {sum(1 for s in hsp.values() if s['marker'] == '◎')} / やり取り {len(hex_)}（紹介議員の答え {n_intro}） / unmatched {len(hum)} / 挨拶 {len(hgr)}"
    # 2回目の論点整理の回の委員の発言
    tr = tp["ronten_more_statements"]
    if not any(m["date"] == tr["shinsa"]["date"] and m["file"] == tr["shinsa"]["file"] for m in b.get("ronten_more") or []):
        errs.append("表の petition.ronten_more_statements の日は、表の ronten_more の回のどれか")
    r_split = load_split(tr["shinsa"]["file"])
    ra, rz = tr["range"]
    rsp = {s["start_line"]: s for s in speeches(r_split) if ra <= s["start_line"] <= rz}
    rs = dp.get("ronten_more_statements")
    if not isinstance(rs, list):
        errs.append(f"{W}.ronten_more_statements は {{no, lines, speaker, summary}} の配列")
        rs = []
    if [x.get("no") if isinstance(x, dict) else None for x in rs] != list(range(1, len(rs) + 1)):
        errs.append(f"{W}.ronten_more_statements の no は 1 から順に")
    r_used: list[int] = []
    for st in rs:
        if not isinstance(st, dict) or set(st) != {"no", "lines", "speaker", "summary"}:
            errs.append(f"{W}.ronten_more_statements: no・lines・speaker・summary だけを持つ")
            continue
        w = f"{W}.ronten_more_statements 発言{st['no']}"
        src, who = "", set()
        for ln in st["lines"] or []:
            s = rsp.get(ln)
            if not is_question(s):
                errs.append(f"{w}: {ln} 行は範囲 {ra}〜{rz} の ◆ の開始行ではありません")
                continue
            who.add(s["speaker"])
            src += speech_body(s)
            r_used.append(ln)
        if who and who != {st["speaker"]}:
            errs.append(f"{w}: speaker「{st['speaker']}」が見出しの氏名 {sorted(who)} と違います")
        summ = st["summary"] or ""
        n = count_sentences(summ)
        if not (1 <= n <= 3) or not ends_ok(summ):
            errs.append(f"{w}: 要約は1〜3文（今 {n} 文）で「。」で終わる")
        check_numbers(w, summ, src)
        check_names(w, summ)
    want_r = sorted(ln for ln, s in rsp.items() if is_question(s))
    if r_used != want_r:
        errs.append(f"{W}.ronten_more_statements: 範囲の ◆ {want_r} が記録の順にちょうど1回ずつ入っていません（今 {r_used}）")
    info["2回目の論点整理の委員の発言"] = len(rs)
    return info


def check_draft(path: Path, quiet: bool = False) -> list[str]:
    errs: list[str] = []
    d = json.loads(path.read_text(encoding="utf-8"))
    bns = d.get("bill_numbers")
    if "bill_number" in d:
        errs.append("bill_number ではなく bill_numbers（配列）にする")
    if not isinstance(bns, list) or not bns:
        return errs + [f"bill_numbers が空か配列ではありません: {bns}"]
    # 区切りの下書き（議第28号/partNN.json）は、委員会のフォルダの下の議案のフォルダにある
    is_part = is_part_path(path)
    base = path.resolve().parent.parent if is_part else path.resolve().parent
    cdir = base.name
    session = base.parent.name
    if session not in SESSIONS:
        return errs + [f"置き場所の会期のフォルダ {session} が表にありません（{', '.join(SESSIONS)}）"]
    COMMITTEES = SESSIONS[session]
    if cdir not in COMMITTEES:
        return errs + [f"置き場所のフォルダ {cdir} が表の委員会にありません"]
    c = COMMITTEES[cdir]
    b = next((x for x in c["bills"] if x["bill_numbers"] == bns), None)
    if b is None:
        return errs + [f"bill_numbers {bns} が {c['name']} の表にありません"]
    # ファイル名・区切りのフォルダ名（前からの会期は「・」でつなぐ。令和5年12月からは続き番号の3件以上を「〜」で。file_key）
    key = file_key(bns, session)
    if is_part != ("parts" in b):
        if is_part:
            return errs + [f"{key} は表で区切り（parts）を持たない議案なので、{key}.json に1つの下書きにする"]
        return errs + [f"{key} は区切りごとの下書きにする（{key}/partNN.json）"]
    part = None
    # 全体のファイル（議第28号/part00.json）：委員間討議と採決（と、overall の審査の方法・予算全体の説明・区切りの一覧）
    overall = is_part and path.name == "part00.json"
    whole = None
    if overall:
        whole = b
        if path.parent.name != key:
            errs.append(f"全体のファイルの置き場所のフォルダ {path.parent.name} は {key}")
        if "part" in d:
            errs.append("全体のファイル（part00.json）は part を持たない（区切りの一覧は overall.parts）")
        tdis0 = whole["discussion"]
        if whole.get("result_shinsa") != tdis0["shinsa"]:
            sys.exit("表の議第28号の result_shinsa と discussion.shinsa が違う日です（全体のファイルは1日の記録を指す）")
        b = {
            "bill_numbers": whole["bill_numbers"],
            "points": [],
            "range": [discussion_start(tdis0, whole["result_lines"]), max(whole["result_lines"])],
            "shinsa": tdis0["shinsa"],
            "discussion": tdis0,
            "result_lines": whole["result_lines"],
            **({"chair_after_lines": whole["chair_after_lines"]} if "chair_after_lines" in whole else {}),
            **({"after_vote": whole["after_vote"]} if "after_vote" in whole else {}),
        }
    elif is_part:
        dp = d.get("part")
        if not isinstance(dp, dict) or not isinstance(dp.get("no"), int):
            return errs + ["part は {no, label}（no は数）"]
        part = next((x for x in b["parts"] if x["no"] == dp["no"]), None)
        if part is None:
            return errs + [f"part.no {dp['no']} が表の区切りにありません"]
        if path.name != f"part{part['no']:02d}.json":
            errs.append(f"ファイル名 {path.name} は part{part['no']:02d}.json")
        if path.parent.name != key:
            errs.append(f"区切りの下書きの置き場所のフォルダ {path.parent.name} は {key}")
        if dp.get("label") != part["label"]:
            errs.append(f"part.label は表の「{part['label']}」（今「{dp.get('label')}」）")
        if set(dp) != {"no", "label"}:
            errs.append(f"part が持ってよいのは no・label だけ（今 {sorted(dp)}）")
        all_parts = b["parts"]
        b = {
            "bill_numbers": b["bill_numbers"],
            "points": [],
            "range": part["range"],
            "shinsa": part["shinsa"],
            "discussion": {"held": False, "line": None},
            "result_lines": [],
        }
    else:
        if path.stem != key:
            errs.append(f"ファイル名 {path.name} は {key}.json")
        if path.resolve().parent != (DRAFTS_ROOT / session / cdir).resolve():
            errs.append(f"置き場所が {DRAFTS_ROOT.relative_to(REPO_ROOT) / session / cdir} ではありません")
        if "part" in d:
            errs.append("区切りの下書きでないので、part は持たない")
    if d.get("session") != session or d.get("committee") != c["name"]:
        errs.append("session か committee が違います")

    # 議案の ronten（令和7年6月の議第70号。論点整理の日が委員会のものと違う）があれば、委員会の ronten を替える
    RONTEN, SHINSA = b.get("ronten", c["ronten"]), b.get("shinsa", c["shinsa"])
    # 一括審査で論点整理の回が2つあるとき（令和7年6月の議第63・68・69号）の、もう1つの回
    MORE = b.get("ronten_more", [])
    # 論点ごとの委員会（ronten_more に committee がある議案だけ）：その回の論点はその委員会、ほかは委員会の名前
    PCOMM = {no: m["committee"] for m in MORE if "committee" in m for no in m["point_nos"]}
    s_lines = load_lines(SHINSA["file"])
    s_split = load_split(SHINSA["file"])
    # 連合審査会（2026-12-16 追加。令和6年12月の議第100号）：説明・やり取り・unmatched は連合審査会の記録の行。
    # 委員間討議・採決などは、これまでどおり委員会の審査の日の記録
    RG = b.get("rengou")
    rg_extra = [load_split(RG["shinsa"]["file"])] if RG else []
    if RONTEN is not None:
        r_lines = load_lines(RONTEN["file"])
        r_split = load_split(RONTEN["file"])
        pat_splits = [r_split, *[load_split(m["file"]) for m in MORE], s_split, *rg_extra]
    else:
        pat_splits = [s_split, *rg_extra]
    # 請願の審査の形（表の petition。2026-12-18 追加）。参考人招致の回の記録の名簿も、氏名の確かめに使う
    PET = b.get("petition") if part is None and not overall else None
    PET_INTRO = set(PET["introducers"]) if PET else set()
    if PET:
        pat_splits.append(load_split(PET["hearing"]["shinsa"]["file"]))
    names, surnames, roles = name_patterns(*pat_splits)
    role_alt = "|".join(sorted((re.escape(r) for r in roles), key=len, reverse=True))

    def check_names(where: str, text: str) -> None:
        for nm in names:
            if nm in text:
                errs.append(f"{where}: 氏名「{nm}」が入っています")
        for sur in surnames:
            # OFFICE_PREFIX：名簿の役職が「局長」などのとき、「（氏）議会事務局長」「（氏）教育委員会事務局長」にも当てる（2026-12-17）
            if re.search(re.escape(sur) + OFFICE_PREFIX + "(" + role_alt + "|" + HONORIFIC + ")", text):
                errs.append(f"{where}: 「{sur}＋役職」の形の名前が入っている可能性")

    def check_numbers(where: str, text: str, src: str) -> None:
        for tok in NUM_TOKEN.findall(text):
            if tok not in src and not polite_aru_ok(tok, src):
                errs.append(f"{where}: 数字「{tok}」が原文にありません")
        for q in QUOTE_ANY.findall(text):
            if q not in src:
                errs.append(f"{where}: 「{q}」が原文にありません")

    # 論点整理。表で論点整理の回が無い委員会（予算決算特別委員会と、記録が手元に無い令和7年3月の自総）だけ、ronten は null で、論点を持たない
    pts: list = []
    if RONTEN is None:
        if "ronten" not in d or d["ronten"] is not None:
            errs.append(f"{c['name']}には論点整理の回（の記録）が無いので、ronten は null にする")
    elif d.get("ronten") is None:
        errs.append(f"{c['name']}は論点整理の回がある委員会なので、ronten を null にできません")
    else:
        rt = d.get("ronten") or {}
        if rt.get("date") != RONTEN["date"] or rt.get("file") != RONTEN["file"]:
            errs.append("ronten の date か file が違います")
        if "source" in rt:
            errs.append("ronten.source ではなく ronten.sources（配列）にする")
        check_honkaigi(rt, b["honkaigi_line"], r_lines, errs)
        check_line_texts("ronten.sources", rt.get("sources"), b["source_lines"], r_lines, errs)
        src_texts = [v.get("text") or "" for v in rt.get("sources") or [] if isinstance(v, dict)]
        # もう1つの回（ronten.more）。表に ronten_more が無い議案は、項目を持たない
        more_src: dict[int, list[str]] = {}
        if not MORE:
            if "more" in rt:
                errs.append("ronten.more は、表で論点整理の回が2つある一括審査（ronten_more）だけが持つ")
        else:
            dm = rt.get("more")
            if not isinstance(dm, list) or len(dm) != len(MORE):
                errs.append(f"ronten.more は表の ronten_more と同じ数（{len(MORE)}）の配列")
                dm = []
            for i, (m, tm) in enumerate(zip(dm, MORE), 1):
                if not isinstance(m, dict):
                    errs.append(f"ronten.more {i}: dict にする")
                    continue
                for k in ("date", "file", "bill_numbers", "point_nos") + (("committee",) if "committee" in tm else ()):
                    if m.get(k) != tm[k]:
                        errs.append(f"ronten.more {i}: {k} は {tm[k]}")
                extra = set(m) - {"date", "file", "bill_numbers", "honkaigi_shitsugi", "sources", "point_nos"}
                if "committee" in tm:
                    extra -= {"committee"}
                elif "committee" in m:
                    errs.append(f"ronten.more {i}: committee は、表で別の委員会の論点整理の回（ronten_more の committee。連合審査会の議案）だけが持つ")
                    extra -= {"committee"}
                if extra:
                    errs.append(f"ronten.more {i}: 持ってよいのは date・file・bill_numbers・honkaigi_shitsugi・sources・point_nos だけ（今 {sorted(extra)}）")
                m_lines = load_lines(tm["file"])
                check_honkaigi(m, tm["honkaigi_line"], m_lines, errs)
                check_line_texts(f"ronten.more {i}.sources", m.get("sources"), tm["source_lines"], m_lines, errs)
                for no in tm["point_nos"]:
                    more_src[no] = [v.get("text") or "" for v in m.get("sources") or [] if isinstance(v, dict)]
        pts = rt.get("points")
        if not isinstance(pts, list):
            errs.append("ronten.points は配列（論点が出なかった議案は空）")
            pts = []
        if [p.get("no") for p in pts] != list(range(1, len(b["points"]) + 1)):
            errs.append("ronten.points の no は 1 から順に、表の数だけ")
        for p, want in zip(pts, b["points"]):
            if p.get("text") != want:
                errs.append(f"論点{p.get('no')}: text が表の文字と違います")
            if not any(p.get("text") and p.get("text") in t for t in more_src.get(p.get("no"), src_texts)):
                errs.append(f"論点{p.get('no')}: text が sources のどの行にもありません" + ("（ronten.more の回の sources）" if p.get("no") in more_src else ""))
            if p.get("missing") is not None and not isinstance(p.get("missing"), str):
                errs.append(f"論点{p.get('no')}: missing は null か文字")
            # 論点ごとの委員会（2026-12-16 追加。表の ronten_more に committee がある議案だけ。令和6年12月の議第100号）
            if PCOMM:
                if p.get("committee") != PCOMM.get(p.get("no"), c["name"]):
                    errs.append(f"論点{p.get('no')}: committee は「{PCOMM.get(p.get('no'), c['name'])}」（今 {p.get('committee')!r}）")
            elif "committee" in p:
                errs.append(f"論点{p.get('no')}: committee は、表で別の委員会の論点整理の回（ronten_more の committee）がある議案だけが持つ")

    # 議案審査
    sh = d.get("shinsa") or {}
    asked_points = {p for e in (sh.get("exchanges") or []) for p in (e.get("points") or [])}
    if sh.get("date") != SHINSA["date"] or sh.get("file") != SHINSA["file"]:
        errs.append("shinsa の date か file が違います")
    if overall:
        if "range" in sh:
            errs.append("全体のファイルの shinsa は range を持たない")
    elif sh.get("range") != b["range"]:
        errs.append(f"shinsa.range は {b['range']}")
    a, z = b["range"]
    sp = {s["start_line"]: s for s in speeches(s_split) if a <= s["start_line"] <= z}
    # 委員長の問い（表の chair_question_lines。2026-12-18 追加。令和5年6月の総務環境 議第55号の262行：副委員長が進行している間に、
    # 委員長が ○ の見出しのまま問いをした）：その行の委員長の ○ に chair_question の印を付けて、質疑として扱う（is_question）。
    # 表に無い議案は何も変わらない。印の行は、やり取りの問いか unmatched にちょうど1回入る（下で確かめる）
    CQ = list(b.get("chair_question_lines") or []) if part is None and not overall else []
    for ln in CQ:
        s = sp.get(ln)
        if not s or s["marker"] != "○" or s["role"] != "委員長":
            errs.append(f"表の chair_question_lines の {ln} 行は、議案の範囲の中の委員長の ○ の開始行ではありません")
    sp = {ln: ({**s, "chair_question": True} if ln in CQ else s) for ln, s in sp.items()}
    all_q = sorted(ln for ln, s in sp.items() if s["marker"] == "◆")
    all_a = sorted(ln for ln, s in sp.items() if s["marker"] == "◎")
    tdis = b["discussion"]
    # 委員間討議の所の発言：◆ と、副委員長の ○（2026-12-11 追加。令和7年3月の福祉文教 議第14号の409行）
    dis_q = sorted(ln for ln, s in sp.items() if is_question(s) and tdis["held"] and tdis["range"][0] <= ln <= tdis["range"][1])
    used_q: list[int] = []
    used_a: list[int] = []
    # 委員会の審査の日の記録（委員間討議・採決・採決のあと）。連合審査会が無い議案は、下の質疑の側と同じもの
    d_sp, d_lines, d_split, d_all_q, d_all_a, d_used_q, d_used_a = sp, s_lines, s_split, all_q, all_a, used_q, used_a
    q_split, q_dis = s_split, dis_q
    if RG:
        # 質疑の側（説明・やり取り・unmatched・論点の related）は連合審査会の記録と範囲に替える
        s_lines = load_lines(RG["shinsa"]["file"])
        q_split = load_split(RG["shinsa"]["file"])
        a, z = RG["range"]
        sp = {s["start_line"]: s for s in speeches(q_split) if a <= s["start_line"] <= z}
        all_q = sorted(ln for ln, s in sp.items() if s["marker"] == "◆")
        all_a = sorted(ln for ln, s in sp.items() if s["marker"] == "◎")
        q_dis = []
        used_q = []
        used_a = []

    if overall:
        for k in ("explanation", "exchanges", "unmatched", "no_question"):
            if k in sh:
                errs.append(f"全体のファイルの shinsa は {k} を持たない（区切りの下書きに入れる。予算全体の説明は overall.overview_explanation）")
        # chair_after（採決のあとの委員長の言葉。2026-12-16 追加）は、表の議案に chair_after_lines がある議案だけ（下で確かめる）
        # after_vote（採決のあとの協議。2026-12-17 追加）は、表の議案に after_vote がある議案だけ（下で確かめる）
        extra = set(sh) - {"date", "file", "discussion", "results", "chair_after", "after_vote"}
        if extra:
            errs.append(f"全体のファイルの shinsa が持ってよいのは date・file・discussion・results（と chair_after・after_vote）だけ（今 {sorted(extra)}）")
        prev_end = a
    elif RG:
        # 連合審査会の議案（2026-12-16 追加）：委員会の審査の日は説明を省いた（skipped_explanation）ので explanation は null。
        # 説明は rengou.explanation（連合審査会の記録の行。下で確かめる）
        if sh.get("explanation") is not None:
            errs.append("連合審査会の議案の shinsa.explanation は null（説明は shinsa.rengou.explanation）")
        rg = sh.get("rengou")
        prev_end = a
        if not isinstance(rg, dict):
            errs.append("表では連合審査会の議案なので、shinsa.rengou を入れる")
        else:
            extra = set(rg) - {"name", "date", "file", "range", "opening", "closing", "explanation"}
            if extra:
                errs.append(f"shinsa.rengou が持ってよいのは name・date・file・range・opening・closing・explanation だけ（今 {sorted(extra)}）")
            for k, want in (("name", RG["name"]), ("date", RG["shinsa"]["date"]), ("file", RG["shinsa"]["file"]), ("range", RG["range"])):
                if rg.get(k) != want:
                    errs.append(f"shinsa.rengou.{k} は {want}（今 {rg.get(k)!r}）")
            for k, want in (("opening", RG["opening_line"]), ("closing", RG["closing_line"])):
                v = rg.get(k)
                check_line_texts(f"shinsa.rengou.{k}", [v] if isinstance(v, dict) else v, [want], s_lines, errs)
            if rg.get("explanation") != RG["explanation"]:
                errs.append(f"shinsa.rengou.explanation は表と同じ {RG['explanation']}（今 {rg.get('explanation')!r}）")
            ex_lines = check_explanation_list("shinsa.rengou.explanation", rg.get("explanation"), sp, first_question_line(sp, q_dis, z), all_a, used_a, errs)
            prev_end = max(ex_lines or [a])
    elif part is None and isinstance(sh.get("explanation"), list):
        # 説明した人が2人以上の議案（2026-12-16 追加。令和6年12月の一括審査 議第107〜113号・議第114〜120号）：
        # 区切りの下書きと同じ {lines, role} の配列（説明した人ごと、記録の順、質疑を始める行より前の ◎ だけ）
        ex_lines = check_explanation_list("explanation", sh["explanation"], sp, first_question_line(sp, dis_q, b.get("no_question_line") or z + 1), all_a, used_a, errs)
        prev_end = max(ex_lines or [a])
    elif part is None:
        ex0 = sh.get("explanation") or {}
        for ln in ex0.get("lines", []):
            s = sp.get(ln)
            if not s or s["marker"] != "◎":
                errs.append(f"explanation: {ln} は範囲の中の ◎ の開始行ではありません")
                continue
            if s["role"] != ex0.get("role"):
                errs.append(f"explanation: role「{ex0.get('role')}」が見出しの役職「{s['role']}」と違います")
            used_a.append(ln)
        if all_a and ex0.get("lines", [None])[0] != all_a[0]:
            errs.append(f"explanation は範囲の最初の ◎（{all_a[0]} 行）")
        prev_end = max(ex0.get("lines") or [a])
    else:
        # 区切りの下書き：explanation は説明した人ごとの {lines, role} を記録の順に（9つ目の区切りは説明が無く空）。
        # 入れてよいのは質疑を始める行より前の ◎ だけ。answers は後の ◎ だけ（下で確かめる）
        open_ln = part["open_line"]
        exs = sh.get("explanation")
        if not isinstance(exs, list):
            errs.append("区切りの下書きの explanation は {lines, role} の配列（説明が無ければ空）")
            exs = []
        ex_lines: list[int] = []
        for i, ex in enumerate(exs, 1):
            if not isinstance(ex, dict) or set(ex) != {"lines", "role"} or not ex.get("lines"):
                errs.append(f"explanation {i}: lines（空でない）と role だけを持つ")
                continue
            roles_ = set()
            for ln in ex["lines"]:
                s = sp.get(ln)
                if not s or s["marker"] != "◎":
                    errs.append(f"explanation {i}: {ln} は区切りの範囲の中の ◎ の開始行ではありません")
                    continue
                if ln >= open_ln:
                    errs.append(f"explanation {i}: {ln} 行は質疑を始める行（{open_ln}）より後。説明に入れてよいのは前の ◎ だけ")
                roles_.add(s["role"])
                used_a.append(ln)
                ex_lines.append(ln)
            if roles_ and roles_ != {ex.get("role")}:
                errs.append(f"explanation {i}: role「{ex.get('role')}」が見出しの役職 {sorted(roles_)} と違います")
        if ex_lines != sorted(ex_lines):
            errs.append("explanation は記録の順に")
        # 委員長の言葉（質疑を始める・終える）
        for k, want in (("open", part["open_line"]), ("close", part["close_line"])):
            v = sh.get(k)
            check_line_texts(f"shinsa.{k}", [v] if isinstance(v, dict) else v, [want], s_lines, errs)
        if part["label"] not in ((sh.get("open") or {}).get("text") or ""):
            errs.append(f"part.label「{part['label']}」が open.text にそのままありません")
        for k in ("discussion", "results"):
            if k in sh:
                errs.append(f"区切りの下書きは shinsa.{k} を持たない（全体のファイルに入れる）")
        # 質疑が無い区切り（2026-12-11 追加。令和7年3月の議第40号の区切り7。表の no_question_line）：
        # exchanges・unmatched は空、shinsa.no_question に質疑を終える委員長の言葉（{line, text}）、範囲に ◆ が無いこと。
        # no_question_line が無い区切りは no_question を持たない
        if "no_question_line" in part:
            nq = sh.get("no_question")
            if not isinstance(nq, dict):
                errs.append("表では質疑が無い区切りなので、shinsa.no_question（質疑を終える委員長の言葉の {line, text}）を入れる")
            else:
                check_line_texts("shinsa.no_question", [nq], [part["no_question_line"]], s_lines, errs)
            if sh.get("exchanges"):
                errs.append("表では質疑が無い区切りですが、exchanges があります（空の配列にする）")
            if sh.get("unmatched"):
                errs.append("表では質疑が無い区切りですが、unmatched があります（空の配列にする）")
            if all_q:
                errs.append(f"表では質疑が無い区切りですが、範囲に ◆ があります: {all_q}")
        elif "no_question" in sh:
            errs.append("区切りの下書きの shinsa.no_question は、表で質疑が無い区切り（no_question_line）だけが持つ")
        prev_end = open_ln

    point_nos = set(range(1, len(b["points"]) + 1))
    exchanges = sh.get("exchanges") or []
    if [e.get("no") for e in exchanges] != list(range(1, len(exchanges) + 1)):
        errs.append("exchanges の no は 1 から順に")
    used_chair: list[int] = []
    late_answers: list[tuple[str, list[int], int]] = []
    used_other: list[tuple[str, int]] = []
    # 答弁のあとの委員長の言葉（chair の position: "after"）の上の端：次のやり取りの最初の問いの行。
    # 区切りの最後のやり取りなら質疑を終える行、区切りでなければ範囲の終わり
    # 区切りに after_close（質疑を終えたあとの行の範囲。2026-12-13 追加。令和7年9月の認第1号の区切り5）があれば、その終わりの次の行
    end_limit = part_end(part) if part is not None else z
    next_first_q = [min(e2.get("question_lines") or [end_limit]) for e2 in exchanges[1:]] + [end_limit]
    for ei, e in enumerate(exchanges):
        w = f"やり取り{e.get('no')}"
        q_src = ""
        q_speakers = set()
        for ln in e.get("question_lines") or []:
            s = sp.get(ln)
            if not is_question(s):
                errs.append(f"{w}: question_lines {ln} は範囲の中の ◆（または副委員長の ○）の開始行ではありません")
                continue
            if ln in q_dis:
                errs.append(f"{w}: {ln} 行は委員間討議の所の ◆。statements に入れる")
            q_speakers.add(s["speaker"])
            q_src += speech_body(s)
            used_q.append(ln)
        if not e.get("question_lines"):
            errs.append(f"{w}: question_lines がありません")
        if q_speakers and q_speakers != {e.get("questioner")}:
            errs.append(f"{w}: questioner「{e.get('questioner')}」が見出しの氏名 {sorted(q_speakers)} と違います")
        # 問いをした委員の委員会（2026-12-16 追加。連合審査会の議案だけ。表の member_committees で決まる）
        if RG:
            want_c = next((k for k, v in RG["member_committees"].items() if e.get("questioner") in v), None)
            if want_c is None:
                errs.append(f"{w}: questioner「{e.get('questioner')}」が表の委員の委員会の分け（member_committees）にありません")
            elif e.get("questioner_committee") != want_c:
                errs.append(f"{w}: questioner_committee は「{want_c}」（今 {e.get('questioner_committee')!r}）")
        elif "questioner_committee" in e:
            errs.append(f"{w}: questioner_committee は、表で連合審査会の議案だけが持つ")
        qs, qq = e.get("question_summary"), e.get("question_quote")
        if (qs is None) == (qq is None):
            errs.append(f"{w}: question_summary と question_quote は、どちらか一方だけ")
        if qs is not None:
            n = count_sentences(qs)
            if not (1 <= n <= 2) or not ends_ok(qs):
                errs.append(f"{w}: 問いの要約は1〜2文（今 {n} 文）で「。」で終わる")
            check_numbers(w + " 問い", qs, q_src)
            check_names(w + " 問い", qs)
        if qq is not None:
            if qq != q_src:
                errs.append(f"{w}: question_quote が発言の全文（見出しと行頭の空白を除いたもの）と同じではありません")
            if not any(set(i.get("lines", [])) & set(e.get("question_lines", [])) for i in d.get("irregular", [])):
                errs.append(f"{w}: question_quote を使うときは irregular に記録する")
        ps = e.get("points")
        if RONTEN is None and ps:
            errs.append(f"{w}: 論点整理の回（の記録）が無い委員会なので、points は空（今 {ps}）")
        elif not isinstance(ps, list) or not set(ps) <= point_nos:
            errs.append(f"{w}: points {ps} がこの議案の論点にありません")
        if ps:
            if not e.get("point_clue"):
                errs.append(f"{w}: points があるのに point_clue がありません")
            check_quotes(w + " point_clue", e.get("point_clue"), s_lines, errs)
        elif e.get("point_clue") is not None:
            errs.append(f"{w}: points が空なら point_clue は null")
        # どの議案のことか（about_bills。2026-12-18 追加。令和5年12月の指定管理者の一括審査（福祉文教 議第116〜135号・
        # 産業建設 議第136〜162号）だけ。表のまとまりに about_bills_allowed があるもの）
        if "about_bills" in e:
            check_about_bills(w, e, b, sp, s_lines, errs)
        if not e.get("answers"):
            errs.append(f"{w}: answers がありません")
        for ai, an in enumerate(e.get("answers") or []):
            wa = f"{w} 答弁{ai + 1}"
            # もとのやり取りから離れた所で出た、前の答弁の訂正や補足（late。2026-12-11 追加。令和7年3月の予算決算 議第41号の235行、議第40号の574行）。
            # 行の位置は、すべてのやり取りを見てから下で確かめる。項目が無ければ false
            if "late" in an and an["late"] is not True:
                errs.append(f"{wa}: late は true だけ（無ければ false と読む。今 {an['late']!r}）")
            # 別の日の記録の答弁（source_date・source_file。2026-12-13 追加。令和7年12月の総務環境 議第111号：12月17日の委員会での答弁の訂正）。
            # late であること、表の議案の late_sources にある日・ファイル・行であること。行の位置（次のやり取りより後など）は、別の日なので見ない
            o_sp = None
            if "source_date" in an or "source_file" in an:
                srcs = b.get("late_sources") or []
                ls = next((x for x in srcs if x["shinsa"]["date"] == an.get("source_date") and x["shinsa"]["file"] == an.get("source_file")), None)
                if ls is None:
                    errs.append(f"{wa}: source_date・source_file（{an.get('source_date')}・{an.get('source_file')}）が表の late_sources にありません")
                elif an.get("late") is not True:
                    errs.append(f"{wa}: 別の日の記録の答弁（source_date）は late にする")
                else:
                    o_sp = {x["start_line"]: x for x in speeches(load_split(ls["shinsa"]["file"]))}
                    for ln in an.get("lines") or []:
                        if ln not in ls["lines"]:
                            errs.append(f"{wa}: {ln} 行は表の late_sources の行 {ls['lines']} にありません")
                        used_other.append((ls["shinsa"]["file"], ln))
                if o_sp is None:
                    continue
            elif "from_part" in an:
                # あとの区切りの質疑の中で答えた答弁（from_part。2026-12-16 追加。令和6年9月の認第1号：区切り12の問いへの、
                # 9月20日 1107〜1108行の答え（区切り13の質疑の中））。late であること、同じ議案の、この区切りより後の区切りで、
                # 同じ日の記録の、その区切りの質疑を始める行より後・質疑を終える行より前の ◎ であること
                fp = an.get("from_part")
                lp = next((x for x in all_parts if x["no"] == fp), None) if part is not None and isinstance(fp, int) and not isinstance(fp, bool) else None
                if part is None:
                    errs.append(f"{wa}: from_part は区切りの下書きの答弁だけが持つ")
                elif lp is None or fp <= part["no"]:
                    errs.append(f"{wa}: from_part（{fp!r}）が、この議案の、この区切りより後の区切りの番号ではありません")
                elif an.get("late") is not True:
                    errs.append(f"{wa}: あとの区切りの答弁（from_part）は late にする")
                elif lp["shinsa"] != part["shinsa"]:
                    errs.append(f"{wa}: from_part の区切り{fp}は、この区切りと別の日の記録です")
                else:
                    o_sp = {x["start_line"]: x for x in speeches(s_split) if lp["range"][0] <= x["start_line"] <= lp["range"][1]}
                    for ln in an.get("lines") or []:
                        if not (lp["open_line"] < ln < part_end(lp)):
                            errs.append(f"{wa}: {ln} 行は、区切り{fp}の質疑を始める行（{lp['open_line']}）より後で、質疑を終える行（{part_end(lp)}）より前ではありません")
                    if not an.get("lines"):
                        errs.append(f"{wa}: late の答弁に lines がありません")
                if o_sp is None:
                    continue
            elif an.get("late") is True:
                late_answers.append((wa, list(an.get("lines") or []), ei))
            a_src = ""
            a_roles = set()
            for ln in an.get("lines") or []:
                s = sp.get(ln) if o_sp is None else o_sp.get(ln)
                # 紹介議員の答え（表の petition.introducers の委員の ◆。2026-12-18 追加。請願の審査の議案だけ）
                by_intro = o_sp is None and bool(s) and s["marker"] == "◆" and s["speaker"] in PET_INTRO and ln not in q_dis
                if not s or (s["marker"] != "◎" and not by_intro):
                    errs.append(f"{wa}: lines {ln} は範囲の中の ◎ の開始行ではありません" + ("（紹介議員の ◆ も可）" if PET_INTRO else ""))
                    continue
                if part is not None and ln <= part["open_line"]:
                    errs.append(f"{wa}: {ln} 行は質疑を始める行（{part['open_line']}）より前。answers に入れてよいのは後の ◎ だけ")
                a_roles.add(introducer_role(s["speaker"]) if by_intro else s["role"])
                a_src += speech_body(s)
                if o_sp is None:
                    (used_q if by_intro else used_a).append(ln)
            if len(a_roles) > 1:
                errs.append(f"{wa}: 1つの answers に複数の役職 {a_roles}。人ごとに分ける")
            if a_roles and a_roles != {an.get("role")}:
                errs.append(f"{wa}: role「{an.get('role')}」が見出しの役職 {sorted(a_roles)} と違います")
            summ = an.get("summary") or ""
            # 同じ日の記録で、議案の範囲の外にある答弁の訂正（2026-12-17 追加。令和6年3月の産業建設 議第6号：議第18号の審査のあとの
            # 421行）は、表の late_sources に審査の日と同じ日・ファイルで持つ。要約の頭の日付は要らない
            same_day = an.get("source_date") == SHINSA["date"] and an.get("source_file") == SHINSA["file"]
            if o_sp is not None and "from_part" not in an and not same_day:
                # 別の日の記録の答弁は、要約を「１２月１７日の委員会で、」のようにその日で始める。この日の数字だけは原文に無くてよい
                _, mo, dy = (an.get("source_date") or "--").split("-")
                head = f"{int(mo)}月{int(dy)}日の委員会で、".translate(str.maketrans("0123456789", "０１２３４５６７８９"))
                if not summ.startswith(head):
                    errs.append(f"{wa}: 別の日の記録の答弁の要約は「{head}」で始める")
                a_src += head
            n = count_sentences(summ)
            if not (1 <= n <= 4) or not ends_ok(summ):
                errs.append(f"{wa}: 答弁の要約は1〜4文（今 {n} 文）で「。」で終わる")
            check_numbers(wa, summ, a_src)
            check_names(wa, summ)
        ut = e.get("untouched")
        if ut is not None:
            for ui, u in enumerate(ut if isinstance(ut, list) else [ut]):
                wu = f"{w} untouched{ui + 1}"
                if u.get("kind") not in UNTOUCHED_KINDS:
                    errs.append(f"{wu}: kind は {UNTOUCHED_KINDS} のどれか")
                check_quotes(wu + " asked", u.get("asked"), s_lines, errs)
                if not u.get("answered"):
                    errs.append(f"{wu}: answered は必ず入れる（null・空は不可）")
                check_quotes(wu + " answered", u.get("answered"), s_lines, errs)
                lt = u.get("later")
                if lt is not None:
                    m = re.search(r"(\d+)行", lt)
                    if not m or int(m.group(1)) not in all_a:
                        errs.append(f"{wu}: later の行が範囲の中の ◎ の開始行ではありません: {lt}")
        # 質疑の途中の委員長の言葉（9月から）。無い下書き（3月・6月）は空と読む
        ch = e.get("chair", [])
        if not isinstance(ch, list):
            errs.append(f"{w}: chair は配列（無ければ空）")
            ch = []
        q_last = max(e.get("question_lines") or [0])
        a_last = max([x for an in e.get("answers") or [] if an.get("late") is not True for x in an.get("lines") or []] or [0])
        after_lines: list[int] = []
        for c_ in ch:
            ln = c_.get("line") if isinstance(c_, dict) else None
            s = sp.get(ln)
            if not s or s["marker"] != "○" or s["role"] != "委員長":
                errs.append(f"{w} chair: {ln} は範囲の中の委員長の ○ の開始行ではありません")
                continue
            if s.get("chair_question"):
                errs.append(f"{w} chair: {ln} 行は表の委員長の問い（chair_question_lines）。chair でなく問いに入れる")
            if c_.get("text") != speech_body(s):
                errs.append(f"{w} chair: text が {ln} 行の委員長の発言の本文と一字も同じではありません")
            extra = set(c_) - {"line", "text", "position"}
            if extra:
                errs.append(f"{w} chair: 持ってよい項目は line・text・position だけ（今 {sorted(extra)}）")
            pos = c_.get("position")
            if "position" in c_ and pos not in ("after", "between", "before_answer", "before_late"):
                errs.append(f"{w} chair: position は \"after\"（答弁のあとの言葉）か \"between\"（2つの答弁のあいだの言葉）か \"before_answer\"（問いのあと・答弁の前の言葉）だけ。無ければ問いの前・途中の言葉（今 {pos!r}）")
            elif pos == "before_late":
                # late の答弁のすぐ前の言葉（2026-12-16 追加。令和6年9月の福祉文教 議第81号の121〜122行：委員長が自分で確かめ、
                # 123行でこども未来部長が答えた所。123行はやり取り1の late の答弁）：このやり取りの late の答弁（同じ日の記録の。
                # source_date・from_part の無いもの）の最初の行の、すぐ前の発言で、late でない答弁の最後の行より後
                sps_ = sorted(sp)
                nxt_sp = next((x for x in sps_ if x > ln), None)
                lates_ = [min(an["lines"]) for an in e.get("answers") or [] if an.get("late") is True and an.get("lines") and "source_date" not in an and "from_part" not in an]
                if not (nxt_sp in lates_ and a_last < ln):
                    errs.append(f"{w} chair: {ln} 行（before_late）は、このやり取りの late の答弁のすぐ前の発言ではないか、late でない答弁（{a_last} 行まで）より前です")
            elif pos == "before_answer":
                # 問いのあと・答弁の前の言葉（2026-12-13 追加。令和7年9月の認第1号 9月19日の1109行）：
                # このやり取りの最後の問いの行より後で、最初の答弁の行より前（late の答弁は数えない）
                a_lines = [x for an in e.get("answers") or [] if an.get("late") is not True for x in an.get("lines") or []]
                a_first = min(a_lines or [0])
                if not (a_lines and q_last < ln < a_first):
                    errs.append(f"{w} chair: {ln} 行（before_answer）は、このやり取りの最後の問い（{q_last} 行）と最初の答弁（{a_first} 行）のあいだにありません")
            elif pos == "between":
                # 2つの答弁のあいだの言葉（2026-12-13 追加。令和7年9月の認第1号 9月18日の826・849・1307行）：
                # このやり取りの最初の答弁の行より後で、最後の答弁の行より前（late の答弁は数えない）
                a_lines = [x for an in e.get("answers") or [] if an.get("late") is not True for x in an.get("lines") or []]
                a_first = min(a_lines or [0])
                if not (a_lines and a_first < ln < a_last):
                    errs.append(f"{w} chair: {ln} 行（between）は、このやり取りの最初の答弁（{a_first} 行）と最後の答弁（{a_last} 行）のあいだにありません")
            elif pos == "after":
                # 答弁のあとの言葉（2026-12-06 追加。3月の予算決算 議第28号の812行）：
                # このやり取りの最後の答弁の行より後で、次のやり取りの最初の問いの行（最後のやり取りなら質疑を終える行）より前
                nxt = next_first_q[ei]
                if not (a_last < ln < nxt):
                    errs.append(f"{w} chair: {ln} 行（after）は、このやり取りの最後の答弁（{a_last} 行）と次のやり取りの最初の問い・質疑を終える行（{nxt} 行）のあいだにありません")
                after_lines.append(ln)
            elif not (prev_end < ln < q_last):
                errs.append(f"{w} chair: {ln} 行は、前のやり取り（{prev_end} 行まで）とこのやり取りの最後の問い（{q_last} 行）のあいだにありません")
            if ln in used_chair:
                errs.append(f"{w} chair: {ln} 行が2回使われています")
            used_chair.append(ln)
        prev_end = max([prev_end] + list(e.get("question_lines") or []) + [x for an in e.get("answers") or [] if an.get("late") is not True for x in an.get("lines") or []] + after_lines)

    # late でない答弁は、次のやり取りの最初の行（問いと、late でない答弁）より前（2026-12-11 追加。
    # 第18段階で、これまでの下書きに当たる所が無いことを見てから足した）。後ろにあるなら late にする
    def first_line(e2: dict) -> int | None:
        xs = list(e2.get("question_lines") or []) + [x for an in e2.get("answers") or [] if an.get("late") is not True for x in an.get("lines") or []]
        return min(xs) if xs else None

    for ei, e in enumerate(exchanges[:-1]):
        nxt = first_line(exchanges[ei + 1])
        if nxt is None:
            continue
        for ai, an in enumerate(e.get("answers") or []):
            if an.get("late") is True:
                continue
            for ln in an.get("lines") or []:
                if ln > nxt:
                    errs.append(f"やり取り{e.get('no')} 答弁{ai + 1}: {ln} 行は、次のやり取りの最初の行（{nxt} 行）より後。もとのやり取りから離れた所の答弁なら late にする")

    # late の答弁（もとのやり取りから離れた所で出た、前の答弁の訂正や補足。2026-12-11 に意味を広げた：
    # 質疑を終えたあとに限らない。令和7年3月の予算決算 議第40号の区切り2の574行は質疑の途中）：
    # 範囲の中の ◎ の開始行で、もとのやり取りの次のやり取りの最初の行より後（もとのやり取りが最後なら、
    # その最後の行（late でない問いと答弁）より後）、区切りなら質疑を終える行、区切りでなければ
    # 委員間討議（の委員長の言葉）と採決の結果の行より前
    if late_answers:
        if part is not None:
            stop = part_end(part)
        elif RG:
            stop = RG["closing_line"]
        else:
            stop = min([x for x in ([tdis.get("line")] + list(tdis.get("lines") or []) + list(tdis.get("quote_lines") or []) + list(b.get("result_lines") or [])
                                    + ([tdis["proposal"]["lines"][0]] if "proposal" in tdis else [])) if x] or [z + 1])
        for wa, lns, ei in late_answers:
            if ei + 1 < len(exchanges):
                e2 = exchanges[ei + 1]
                lo = min(list(e2.get("question_lines") or []) + [x for an in e2.get("answers") or [] if an.get("late") is not True for x in an.get("lines") or []] or [0])
                lo_what = "もとのやり取りの次のやり取りの最初の行"
            else:
                e1 = exchanges[ei]
                lo = max(list(e1.get("question_lines") or []) + [x for an in e1.get("answers") or [] if an.get("late") is not True for x in an.get("lines") or []] or [0])
                lo_what = "もとのやり取り（最後のやり取り）の最後の行"
            # after_close（2026-12-13 追加）の中の late は、次のやり取りが同じ after_close の中で始まっても、
            # もとのやり取りの最後の行より後ならよい（令和7年9月の認第1号の区切り5：389行の late、390行からの最後のやり取り）
            ac = part.get("after_close") if part is not None else None
            if ac and lns and all(isinstance(x, int) and ac[0] <= x <= ac[1] for x in lns):
                e1 = exchanges[ei]
                lo = max(list(e1.get("question_lines") or []) + [x for an in e1.get("answers") or [] if an.get("late") is not True for x in an.get("lines") or []] or [0])
                lo_what = "もとのやり取りの最後の行"
            if not lns:
                errs.append(f"{wa}: late の答弁に lines がありません")
            # 採決を諮ったあとに質疑に戻った所（表の reopen_range。2026-12-17 追加。令和6年3月の予算決算 議第47号の925〜935行）の
            # late の答弁は、委員間討議と採決の行より後でもよい（もとのやり取りより後であることは見る）
            rr = b.get("reopen_range") if part is None else None
            for ln in lns:
                if rr and isinstance(ln, int) and rr[0] <= ln <= rr[1]:
                    if not lo < ln:
                        errs.append(f"{wa}: late の {ln} 行は、{lo_what}（{lo} 行）より後ではありません")
                    continue
                if not (lo < ln < stop):
                    errs.append(f"{wa}: late の {ln} 行は、{lo_what}（{lo} 行）より後で、{'質疑を終える行' if part is not None else '委員間討議と採決の行'}（{stop} 行）より前ではありません")

    for u in sh.get("unmatched") or []:
        if not u.get("reason"):
            errs.append(f"unmatched {u.get('lines')}: reason が必要")
        for ln in u.get("lines", []):
            s = sp.get(ln)
            if not is_question(s):
                errs.append(f"unmatched {ln}: 範囲の中の ◆（または副委員長の ○）の開始行ではありません")
            else:
                if ln in q_dis:
                    errs.append(f"unmatched {ln}: 委員間討議の所の ◆。statements に入れる")
                used_q.append(ln)

    # 区切りの、質疑を終える行より後の行（2026-12-13 追加）：after_close の中だけ。after_close が無い区切りは、後の行を使えない
    if part is not None:
        cl = part["close_line"]
        ac = part.get("after_close")
        late_lns = []
        for e in sh.get("exchanges") or []:
            late_lns += list(e.get("question_lines") or [])
            for an in e.get("answers") or []:
                # あとの区切りの答弁（from_part）の行は、その区切りの中で上で確かめた
                if "from_part" not in an:
                    late_lns += list(an.get("lines") or [])
        for u in sh.get("unmatched") or []:
            late_lns += list(u.get("lines") or [])
        for ln in late_lns:
            if isinstance(ln, int) and ln > cl and not (ac and ac[0] <= ln <= ac[1]):
                errs.append(f"{ln} 行は質疑を終える行（{cl} 行）より後" + (f"で、質疑を終えたあとの行の範囲 {ac[0]}〜{ac[1]} の外" if ac else "（この区切りは after_close を持たない）"))

    # 論点に関わる発言（質疑が0の論点だけ）
    all_sp = speeches(q_split)
    for p in pts:
        w = f"論点{p.get('no')} related"
        rel = p.get("related")
        if not isinstance(rel, list):
            errs.append(f"{w}: related は配列（無ければ空）")
            continue
        if rel and p.get("no") in asked_points:
            errs.append(f"{w}: 質疑がある論点の related は空にする")
        for r in rel:
            ln = r.get("line")
            if not isinstance(ln, int) or not (a <= ln <= z):
                errs.append(f"{w}: line {ln} が範囲の中にありません")
                continue
            if not r.get("quote") or r["quote"] not in s_lines[ln - 1]:
                errs.append(f"{w}: 「{r.get('quote')}」が {ln} 行にありません")
            s = next((x for x in all_sp if x["start_line"] <= ln <= x["end_line"]), None)
            if not s:
                errs.append(f"{w}: {ln} 行は発言の中ではありません")
                continue
            want = s["role"] if s["marker"] == "◎" else s["speaker"]
            if r.get("speaker") != want:
                errs.append(f"{w}: speaker「{r.get('speaker')}」が {ln} 行の発言の見出し（{want}）と違います")

    # 委員間討議
    # 区切りの下書きは委員間討議・採決の結果・no_question を持たない（上で確かめた）
    if part is None and ("discussion" not in sh or not isinstance(sh.get("discussion"), dict)):
        errs.append("shinsa.discussion がありません")
    dis = sh.get("discussion") or {}
    statements = dis.get("statements")
    if part is not None:
        pass
    elif dis.get("held") is not tdis["held"]:
        errs.append(f"shinsa.discussion.held は {tdis['held']}")
    elif tdis["held"]:
        check_line_texts("shinsa.discussion.quotes", dis.get("quotes"), tdis["quote_lines"], d_lines, errs)
        cl = dis.get("closing")
        check_line_texts("shinsa.discussion.closing", [cl] if isinstance(cl, dict) else cl, [tdis["closing_line"]], d_lines, errs)
        if not isinstance(statements, list):
            errs.append("shinsa.discussion.statements は配列")
            statements = []
        # 委員長の言葉（{"chair": true, "line", "text"}。2026-12-06 追加。3月の予算決算 議第29・33号）と委員の発言を分ける。
        # no は委員の発言だけに 1 から順に付ける（委員長の言葉は no を持たない）
        chair_sts = [x for x in statements if isinstance(x, dict) and x.get("chair") is True]
        member_sts = [x for x in statements if not (isinstance(x, dict) and x.get("chair") is True)]
        if [x.get("no") for x in member_sts] != list(range(1, len(member_sts) + 1)):
            errs.append("shinsa.discussion.statements の委員の発言の no は 1 から順に")
        dz0, dz1 = tdis["range"]
        for cs in chair_sts:
            ln = cs.get("line")
            w = f"委員間討議の委員長の言葉 {ln}行"
            extra = set(cs) - {"chair", "line", "text"}
            if extra:
                errs.append(f"{w}: 持ってよい項目は chair・line・text だけ（今 {sorted(extra)}）")
            if not isinstance(ln, int) or not (dz0 <= ln <= dz1):
                errs.append(f"{w}: 行が委員間討議の範囲 {dz0}〜{dz1} の中にありません")
                continue
            s = next((x for x in speeches(d_split) if x["start_line"] <= ln <= x["end_line"]), None)
            if not s or s["marker"] != "○" or s["role"] != "委員長":
                errs.append(f"{w}: 委員長の発言の中の行ではありません")
            txt = cs.get("text")
            if not txt or txt not in line_body(d_lines[ln - 1]):
                errs.append(f"{w}: text がその行にそのままありません")
        # 記録の順（委員の発言は最初の行、委員長の言葉は line で並べる）
        order_lines = [(x.get("line") if x in chair_sts else min(x.get("lines") or [0])) for x in statements]
        if any(not isinstance(v, int) for v in order_lines) or order_lines != sorted(order_lines):
            errs.append("shinsa.discussion.statements は、委員長の言葉も含めて記録の順に")
        statements = member_sts
        for st in statements:
            w = f"委員間討議の発言{st.get('no')}"
            st_src = ""
            st_speakers = set()
            for ln in st.get("lines") or []:
                s = d_sp.get(ln)
                if not is_question(s) or ln not in dis_q:
                    errs.append(f"{w}: lines {ln} は委員間討議の所の ◆（または副委員長の ○）の開始行ではありません")
                    continue
                st_speakers.add(s["speaker"])
                st_src += speech_body(s)
                d_used_q.append(ln)
            if not st.get("lines"):
                errs.append(f"{w}: lines がありません")
            if st_speakers and st_speakers != {st.get("speaker")}:
                errs.append(f"{w}: speaker「{st.get('speaker')}」が見出しの氏名 {sorted(st_speakers)} と違います")
            summ = st.get("summary") or ""
            n = count_sentences(summ)
            if not (1 <= n <= 3) or not ends_ok(summ):
                errs.append(f"{w}: 要約は1〜3文（今 {n} 文）で「。」で終わる")
            check_numbers(w, summ, st_src)
            check_names(w, summ)
        # 討議の所の ◆ は statements にだけ、記録の順に
        st_lines = [ln for st in statements for ln in (st.get("lines") or [])]
        if st_lines != sorted(st_lines):
            errs.append("shinsa.discussion.statements は記録の順に")
        if sorted(st_lines) != dis_q:
            errs.append(f"委員間討議の所の ◆ {dis_q} が statements にちょうど1回ずつ入っていません（今 {st_lines}）")
    else:
        # 表の line が None の議案（委員間討議について委員長の言葉が無い。3月の議第30号）は quotes が空
        # 表の lines（「省略」の言葉が無く、申出を尋ねた行と「なし」の行。令和5年12月の3件）は、その行の順に
        want_q = list(tdis["lines"]) if tdis.get("lines") else ([] if tdis.get("line") is None else [tdis["line"]])
        check_line_texts("shinsa.discussion.quotes", dis.get("quotes"), want_q, d_lines, errs)
        if statements != []:
            errs.append("委員間討議が無い議案の statements は空")
        if dis.get("closing") is not None:
            errs.append("委員間討議が無い議案の closing は null")

    # 討議をするかを決めた所（shinsa.discussion.proposal。2026-12-18 追加。令和5年9月の福祉文教 議第83号、予算決算 認第1号・認第5号）。
    # 表の discussion に proposal がある議案（区切りの議案は全体のファイル）だけが持つ。範囲の ◆（と副委員長の ○）は proposal.statements に入る
    if part is None and isinstance(dis, dict):
        if "proposal" in tdis:
            if check_proposal_table(tdis, b, a if not RG else b["range"][0], z if not RG else b["range"][1], errs) is not None:
                d_used_q.extend(check_proposal(dis.get("proposal"), tdis, dis.get("held"), d_sp, d_split, d_lines, errs, check_numbers, check_names))
        elif "proposal" in dis:
            errs.append("shinsa.discussion.proposal は、表で討議をするかを決めた所（discussion.proposal）がある議案だけが持つ")

    # 質疑が0問の議案（no_question）。3月の下書きには項目が無い（無いときは null と同じ）
    nq = sh.get("no_question")
    # 説明を省いた言葉・質疑が無かった言葉（2026-12-16 追加。表の skipped_explanation_line・no_question_words_line。連合審査会の議案）。
    # 委員会の審査の日の記録の行と一字も同じ。表に無い議案は持たない（null は可）
    for k, tk in (("skipped_explanation", "skipped_explanation_line"), ("no_question_words", "no_question_words_line")):
        if part is None and not overall and tk in b:
            v = sh.get(k)
            if not isinstance(v, dict):
                errs.append(f"shinsa.{k} は {{line, text}}（表の {tk} の {b[tk]} 行）")
            else:
                check_line_texts(f"shinsa.{k}", [v], [b[tk]], d_lines, errs)
        elif sh.get(k) is not None:
            errs.append(f"shinsa.{k} は、表に {tk} がある議案だけが持つ")
    if "rengou" in sh and not RG:
        errs.append("shinsa.rengou は、表で連合審査会の議案（rengou）だけが持つ")
    if overall:
        pass
    elif RG:
        # 連合審査会の議案：質疑は連合審査会のやり取り。no_question は null（質疑が無かった言葉は no_question_words）。
        # 委員会の審査の日の範囲に、委員間討議の外の質疑（◆・副委員長の ○）が無いこと
        if nq is not None:
            errs.append("連合審査会の議案の shinsa.no_question は null（委員会の審査の日の、質疑が無かった言葉は no_question_words）")
        if not exchanges:
            errs.append("連合審査会の議案の exchanges が空です（連合審査会のやり取りを入れる）")
        outside = sorted(ln for ln, s in d_sp.items() if is_question(s) and ln not in dis_q)
        if outside:
            errs.append(f"委員会の審査の日の範囲に、委員間討議の外の質疑があります: {outside}")
    elif part is not None:
        if not exchanges and "no_question_line" not in part:
            errs.append("区切りの下書きの exchanges が空です")
    elif not exchanges:
        if "no_question_line" not in b:
            errs.append("exchanges が空ですが、表にこの議案の no_question_line がありません")
        elif not isinstance(nq, dict):
            errs.append("exchanges が空なら shinsa.no_question（質疑を終わる委員長の言葉の行と文）を入れる")
        else:
            check_line_texts("shinsa.no_question", [nq], [b["no_question_line"]], s_lines, errs)
        if all_q:
            errs.append(f"exchanges が空ですが、範囲に ◆ があります: {all_q}")
        if any(is_question(s) for s in sp.values()):
            errs.append("exchanges が空ですが、範囲に質疑として扱える発言があります")
    else:
        if nq is not None:
            errs.append("exchanges があるのに shinsa.no_question が入っています（質疑がある議案は null）")
        if "no_question_line" in b:
            errs.append("表では質疑が0問の議案ですが、exchanges があります")

    # 採決の結果
    if "result" in sh:
        errs.append("shinsa.result ではなく shinsa.results（配列）にする")
    if part is None:
        check_line_texts("shinsa.results", sh.get("results"), b["result_lines"], d_lines, errs)
        # 議案の結果でない採決（2026-12-16 追加。表の result_not_bill。令和6年12月の議第100号の継続審査の採決）：
        # その行の結果は bill_result: false と kind（表と同じ）を持つ。ほかの結果は持たない
        rnb = b.get("result_not_bill") or {}
        for v in sh.get("results") or []:
            if not isinstance(v, dict):
                continue
            if v.get("line") in rnb:
                if v.get("bill_result") is not False or v.get("kind") != rnb[v["line"]]:
                    errs.append(f"shinsa.results {v.get('line')}行: 議案の結果でない採決なので、bill_result: false と kind「{rnb[v['line']]}」を持つ")
                extra = set(v) - {"line", "text", "bill_result", "kind"}
            else:
                if "bill_result" in v or "kind" in v:
                    errs.append(f"shinsa.results {v.get('line')}行: bill_result・kind は、表で議案の結果でない採決（result_not_bill）の行だけが持つ")
                extra = set()
            if extra:
                errs.append(f"shinsa.results {v.get('line')}行: 持ってよいのは line・text・bill_result・kind だけ（今 {sorted(extra)}）")

    # 請願の審査の形（shinsa.petition。2026-12-18 追加。令和5年6月の福祉文教 請願第1号）：表の petition がある議案だけが持つ
    pet_info: dict = {}
    if PET:
        pet_info = check_petition(PET, b, sh.get("petition"), sh, s_split, s_lines, errs, check_numbers, check_names)
    elif "petition" in sh:
        errs.append("shinsa.petition は、表で請願の審査の形（petition）がある議案だけが持つ")

    # 採決のあとの委員長の言葉（shinsa.chair_after、[{line, text}]。2026-12-16 追加。令和6年9月の議第97・98号の205・206行、
    # 議第91号の928行、認第1号の1134行（全体のファイル）：委員長が理事者に申し添えた言葉）。表の chair_after_lines と同じ行で、
    # text はその行と一字も同じ。行は採決の結果の行より後で、委員長の発言の中。進行だけの言葉（「審査を終了します」）は入れない。
    # 区切りの下書きは持たない。表に無い議案は項目を持たない（前の会期の下書きは変えない）
    want_ca = b.get("chair_after_lines") if part is None else None
    if want_ca is None:
        if "chair_after" in sh:
            errs.append("shinsa.chair_after は、表で採決のあとの委員長の言葉（chair_after_lines）がある議案だけが持つ")
    else:
        check_line_texts("shinsa.chair_after", sh.get("chair_after"), want_ca, d_lines, errs)
        last_res = max(b["result_lines"])
        for ln in want_ca:
            sg = next((x for x in speeches(d_split) if x["start_line"] <= ln <= x["end_line"]), None)
            if ln <= last_res or not sg or sg["marker"] != "○" or not sg["role"].endswith("委員長") or sg["role"].endswith("副委員長"):
                errs.append(f"表の chair_after_lines の {ln} 行は、採決の結果（{last_res} 行）より後の、委員長の発言の中の行ではありません")
        for v in sh.get("chair_after") or []:
            if isinstance(v, dict) and set(v) != {"line", "text"}:
                errs.append(f"shinsa.chair_after {v.get('line')}行: 持つのは line・text だけ")

    # 採決のあとの協議（shinsa.after_vote。2026-12-17 追加。令和6年3月の予算決算 議第39号の全体のファイル）。表に after_vote がある
    # 議案の全体のファイルだけが持つ。ほかの下書き（前の会期のものも）は項目を持たない
    # 2026-12-18 に、区切りでない議案の下書きにも広げた（令和5年9月の産業建設 議第103号。協議の範囲が議案の範囲の中にあるので、
    # statements に使った ◆・◎・副委員長の ○ を議案の範囲の数えに足す）
    tav = b.get("after_vote") if part is None else None
    if tav is None:
        if "after_vote" in sh:
            errs.append("shinsa.after_vote は、表で採決のあとの協議（after_vote）がある議案（区切りの議案は全体のファイル part00）だけが持つ")
    elif overall:
        check_after_vote(tav, sh.get("after_vote"), c, whole["result_shinsa"], b["result_lines"], d.get("irregular"), errs, check_numbers, check_names,
                         disc=whole["discussion"], sh=sh)
    else:
        av_used = check_after_vote(tav, sh.get("after_vote"), c, SHINSA, b["result_lines"], d.get("irregular"), errs, check_numbers, check_names,
                                   disc=tdis, sh=sh)
        for ln, mk in av_used:
            if not (a <= ln <= z) and not RG:
                continue
            (d_used_a if mk == "◎" else d_used_q).append(ln)

    # 採決のあとの理事者の発言（shinsa.after、[{lines, role, summary}]。2026-12-11 追加。令和7年3月の産業建設
    # 議第32〜34号の376行の市長）：議案の範囲の終わりより後、次の議案の範囲の始まりより前の ◎ の開始行。
    # 表の after_lines と同じ行。項目が無ければ空と読む（ほかの下書きには足さない）
    if part is None and not overall:
        want_after = b.get("after_lines") or []
        aft = sh.get("after")
        if aft is None:
            aft = []
        if not isinstance(aft, list):
            errs.append("shinsa.after は {lines, role, summary} の配列")
            aft = []
        nxt = [x["range"][0] for x in c["bills"] if "range" in x and x["range"][0] > b["range"][1]]
        upper = min(nxt) if nxt else 10**9
        all_sp = {s["start_line"]: s for s in speeches(d_split)}
        got_after: list[int] = []
        for ai, af in enumerate(aft, 1):
            wa = f"after {ai}"
            if not isinstance(af, dict) or set(af) != {"lines", "role", "summary"} or not af.get("lines"):
                errs.append(f"{wa}: lines（空でない）・role・summary だけを持つ")
                continue
            a_src = ""
            for ln in af["lines"]:
                s = all_sp.get(ln)
                if not s or s["marker"] != "◎":
                    errs.append(f"{wa}: {ln} は ◎ の開始行ではありません")
                    continue
                if not (b["range"][1] < ln < upper):
                    errs.append(f"{wa}: {ln} 行は、議案の範囲の終わり（{b['range'][1]}）より後で次の議案の範囲の始まりより前の行にする")
                if s["role"] != af.get("role"):
                    errs.append(f"{wa}: role「{af.get('role')}」が見出しの役職「{s['role']}」と違います")
                if ln in d_used_a or ln in d_used_q:
                    errs.append(f"{wa}: {ln} 行が exchanges・unmatched などにも入っています")
                a_src += speech_body(s)
                got_after.append(ln)
            summ = af.get("summary") or ""
            n = count_sentences(summ)
            if not (1 <= n <= 4) or not ends_ok(summ):
                errs.append(f"{wa}: 要約は1〜4文（今 {n} 文）で「。」で終わる")
            check_numbers(wa, summ, a_src)
            check_names(wa, summ)
        if got_after != want_after:
            errs.append(f"shinsa.after の行 {got_after} が表の after_lines {want_after} と違います")

    if part is not None:
        # この区切りの ◎ で、前の区切りの下書きの答弁が from_part で使っているもの（令和6年9月の認第1号の区切り13の1107行）。
        # 同じフォルダの前の区切りの下書きを読み、その行を、この区切りで使ったものと数える（どれも1回だけかは check-bill が見る）
        for q in sorted(path.parent.glob("part*.json")):
            m_ = re.fullmatch(r"part(\d+)\.json", q.name)
            if not m_ or not (0 < int(m_.group(1)) < part["no"]):
                continue
            for e_ in ((json.loads(q.read_text(encoding="utf-8")).get("shinsa") or {}).get("exchanges") or []):
                for an_ in e_.get("answers") or []:
                    if an_.get("from_part") == part["no"]:
                        for ln in an_.get("lines") or []:
                            if ln not in all_a:
                                errs.append(f"{q.name} の from_part の答弁の {ln} 行が、この区切りの範囲の ◎ の開始行ではありません")
                            used_a.append(ln)
    groups = [("", "◆", used_q, all_q), ("", "◎", used_a, all_a)]
    if RG:
        # 連合審査会の議案は、連合審査会の記録（上）と、委員会の審査の日の記録（委員間討議）を別々に数える
        groups = [("連合審査会の記録の", k, u, al) for _, k, u, al in groups] + [("委員会の審査の日の記録の", "◆", d_used_q, d_all_q), ("委員会の審査の日の記録の", "◎", d_used_a, d_all_a)]
    for where, kind, used, alls in groups:
        dup = sorted({ln for ln in used if used.count(ln) > 1})
        if dup:
            errs.append(f"{where}同じ {kind} が2回使われています: {dup}")
        miss = sorted(set(alls) - set(used))
        if miss:
            errs.append(f"{where}どこにも入っていない {kind}: {miss}")
    # 委員長の問い（表の chair_question_lines）：やり取りの問いか unmatched に、ちょうど1回
    for ln in CQ:
        if used_q.count(ln) != 1:
            errs.append(f"委員長の問い（表の chair_question_lines）の {ln} 行が、やり取りの問いか unmatched にちょうど1回入っていません（今 {used_q.count(ln)} 回）")
    # 別の日の記録の答弁（表の議案の late_sources）：表の行が、どれもちょうど1回 source_date の答弁に入っている
    # 1つの発言で2つのやり取りの答弁を訂正したとき（12月17日の39行）は、表の uses（その行を使う答弁の数）だけ使う
    want_other = collections.Counter((x["shinsa"]["file"], ln) for x in b.get("late_sources") or [] for ln in x["lines"] for _ in range(x.get("uses", 1)))
    got_other = collections.Counter(used_other)
    if got_other != want_other:
        errs.append(f"別の日の記録の答弁（source_date）の行の使われ方 {sorted(got_other.items())} が、表の late_sources {sorted(want_other.items())} と違います")

    # 閉会中の継続審査（shinsa.keizoku。2026-12-16 追加。令和6年9月の議第97・98号：9月26日の本会議で閉会中の継続審査になり、
    # 論点整理は10月11日、審査は10月18日（会期の外の日）、本会議の採決は次の会期の12月2日）。表の議案に keizoku がある議案だけが持つ。
    # decision（本会議で継続審査に決した言葉）・chair_words（委員長が継続審査であることを述べた言葉）・vote（本会議の採決の言葉）の
    # 日・ファイル・行が表と同じで、text がその記録の行と一字も同じ。vote は session（採決の会期の名前）も表と同じ。
    # 日の並び：決した日 ＜ 論点整理の日 ≦ 審査の日 ＜ 採決の日（論点整理の回が無い議案は審査の日だけ）
    tkz = None if (part is not None or overall) else b.get("keizoku")
    dkz = sh.get("keizoku")
    if tkz is None:
        if dkz is not None:
            errs.append("shinsa.keizoku は、表で閉会中の継続審査（keizoku）の議案だけが持つ")
    elif not isinstance(dkz, dict):
        errs.append("閉会中の継続審査の議案なので、shinsa.keizoku（decision・chair_words・vote）を持つ")
    else:
        if set(dkz) != {"decision", "chair_words", "vote"}:
            errs.append(f"shinsa.keizoku が持つのは decision・chair_words・vote だけ（今 {sorted(dkz)}）")

        def kz_one(where: str, got, want: dict, keys: set) -> None:
            if not isinstance(got, dict) or set(got) != keys | {"text"}:
                errs.append(f"{where} は {{{'・'.join(sorted(keys | {'text'}))}}}")
                return
            for k in keys:
                if got.get(k) != want[k]:
                    errs.append(f"{where}.{k} は表の「{want[k]}」（今「{got.get(k)}」）")
                    return
            d_or_k = KAIGIROKU_DIR if "_dai" in want["file"] else SRC_DIR
            ls = (d_or_k / want["file"]).read_bytes().decode("utf-8").split("\r\n")
            if not (1 <= want["line"] <= len(ls)) or got.get("text") != line_body(ls[want["line"] - 1]):
                errs.append(f"{where}: text が {want['file']} の {want['line']} 行と一字も同じではありません")

        kz_one("shinsa.keizoku.decision", dkz.get("decision"), tkz["decision"], {"date", "file", "line"})
        cw = dkz.get("chair_words")
        if not isinstance(cw, list) or len(cw) != len(tkz["chair_words"]):
            errs.append(f"shinsa.keizoku.chair_words は表と同じ {len(tkz['chair_words'])} つ（{{date, file, line, text}} の配列）")
        else:
            for i, (g, w) in enumerate(zip(cw, tkz["chair_words"]), 1):
                kz_one(f"shinsa.keizoku.chair_words {i}", g, w, {"date", "file", "line"})
        kz_one("shinsa.keizoku.vote", dkz.get("vote"), tkz["vote"], {"date", "session", "file", "line"})
        days = [tkz["decision"]["date"]] + ([RONTEN["date"]] if RONTEN is not None else []) + [SHINSA["date"], tkz["vote"]["date"]]
        if not (days[0] < days[1] and days[-2] < days[-1] and all(x <= y for x, y in zip(days, days[1:]))):
            errs.append(f"閉会中の継続審査の日の並びが違います（決した日・論点整理・審査・採決の日 {days}）")
        if {w["date"] for w in tkz["chair_words"]} != {x for x in days[1:-1]}:
            errs.append("shinsa.keizoku.chair_words の日は、論点整理の日と審査の日")

    for i in d.get("irregular") or []:
        if not i.get("what") or not i.get("lines"):
            errs.append(f"irregular {i}: lines と what が必要")
    for i in d.get("doubts") or []:
        if not isinstance(i, str):
            errs.append("doubts は文字の並び")
    # 注記の欄（doubts・point_clue・irregular・unmatched の reason・_note）の、理事者・事務局の氏名（2026-12-17）。
    # 議員の氏名はよい。氏名は出さず、名簿の役職で知らせる
    for where, text in note_fields(d):
        errs.extend(f"{where}: {m}" for m in official_name_hits(text, *pat_splits))
    # 下書きに出さない氏名（委員会の表の hidden_names。2026-12-18 追加。請願者・医師・病院長）：記録から字を取り出し、
    # 下書きのすべての欄（要約・注記・字のままの欄・キー）に無いことを確かめる。知らせる文に氏名は入れない
    hidden, h_errs = hidden_names(c)
    errs.extend(h_errs)
    if hidden:
        errs.extend(hidden_name_hits(d, hidden))

    if overall:
        ov = d.get("overall")
        if not isinstance(ov, dict) or set(ov) != {"method", "overview_explanation", "parts"}:
            errs.append("全体のファイルの overall は method・overview_explanation・parts を持つ")
            ov = ov if isinstance(ov, dict) else {}
        # 審査の方法の委員長の言葉
        m = ov.get("method") or {}
        ml = whole["method_line"]
        if set(m) != {"date", "file", "line", "text"}:
            errs.append("overall.method は {date, file, line, text}")
        if m.get("date") != ml["shinsa"]["date"] or m.get("file") != ml["shinsa"]["file"]:
            errs.append(f"overall.method の date・file は {ml['shinsa']['date']}・{ml['shinsa']['file']}")
        check_line_texts("overall.method", [{"line": m.get("line"), "text": m.get("text")}], [ml["line"]], load_lines(ml["shinsa"]["file"]), errs)
        # 予算全体の説明（行と役職だけ。要約しない）
        oe = ov.get("overview_explanation") or {}
        oz = whole["overview_explanation"]
        if oz is None:
            # 表が予算全体の説明を持たない議案（令和7年9月の認第1号。説明は区切り1の中にある）は null
            if ov.get("overview_explanation") is not None:
                errs.append("overall.overview_explanation は null（表が予算全体の説明を持たない議案）")
        elif set(oe) != {"date", "file", "lines", "role"}:
            errs.append("overall.overview_explanation は {date, file, lines, role}（要約しない）")
        elif oe.get("date") != oz["shinsa"]["date"] or oe.get("file") != oz["shinsa"]["file"]:
            errs.append(f"overall.overview_explanation の date・file は {oz['shinsa']['date']}・{oz['shinsa']['file']}")
        elif oe.get("lines") != oz["lines"]:
            errs.append(f"overall.overview_explanation.lines は {oz['lines']}（今 {oe.get('lines')}）")
        else:
            o_sp = {s["start_line"]: s for s in speeches(load_split(oz["shinsa"]["file"]))}
            for ln in oz["lines"]:
                s = o_sp.get(ln)
                if not s or s["marker"] != "◎":
                    errs.append(f"overall.overview_explanation: {ln} は ◎ の開始行ではありません")
                elif s["role"] != oe.get("role"):
                    errs.append(f"overall.overview_explanation: role「{oe.get('role')}」が見出しの役職「{s['role']}」と違います")
        # 区切りの一覧
        want_parts = [{"no": x["no"], "label": x["label"]} for x in whole["parts"]]
        if ov.get("parts") != want_parts:
            errs.append("overall.parts は表の区切りの no と label を、表の順に（[{no, label}]）")

    if not quiet:
        n_ans = sum(len(e.get("answers") or []) for e in exchanges)
        if overall:
            ov = d.get("overall") or {}
            print(f"{key} 全体のファイル: 審査の方法 {(ov.get('method') or {}).get('line')}行 / 予算全体の説明 {(ov.get('overview_explanation') or {}).get('lines')}行（{(ov.get('overview_explanation') or {}).get('role')}） / 区切り {len(ov.get('parts') or [])} / 討議の ◆ {len(all_q)}")
        av_ = sh.get("after_vote") if part is None else None
        if isinstance(av_, dict):
            sts_ = [x for x in av_.get("statements") or [] if isinstance(x, dict)]
            who_ = collections.Counter(x.get("speaker") for x in sts_ if not x.get("chair"))
            print(f"  採決のあとの協議 {av_.get('date')} {(av_.get('range') or [None, None])[0]}〜{(av_.get('range') or [None, None])[1]}行: " + (f"採決の前の言葉 {[x.get('line') for x in av_['announced'] if isinstance(x, dict)]}行 / " if isinstance(av_.get("announced"), list) else "") + f"発言 {sum(who_.values())}（" + "・".join(f"{k}{v}" for k, v in who_.items()) + f"） / 委員長の言葉 {sum(1 for x in sts_ if x.get('chair'))} / 決まったこと {len(av_.get('decided') or [])}行 / 翌日 {len(((av_.get('next_day') or {}).get('words')) or [])}行"
                  + (f" / 同じ日の理事者への言葉 {[x.get('line') for x in (av_['conveyed'].get('words') or []) if isinstance(x, dict)]}行" if isinstance(av_.get("conveyed"), dict) else ""))
        print(f"{key}" + (f" 区切り{part['no']}「{part['label']}」" if part else "") + f": やり取り {len(exchanges)} / 答弁の要約 {n_ans} / unmatched {len(sh.get('unmatched') or [])} / ◆ {len(all_q)} ◎ {len(all_a)}")
        if part:
            who = collections.Counter(e.get("questioner") for e in exchanges)
            print(f"  説明 {len(sh.get('explanation') or [])}人 / 尋ねた委員 " + "・".join(f"{k}{v}" for k, v in who.items()))
        if RG:
            byc = collections.Counter(e.get("questioner_committee") for e in exchanges)
            print(f"  連合審査会 {RG['shinsa']['date']} {RG['shinsa']['file']} 範囲 {RG['range'][0]}〜{RG['range'][1]}（やり取り・unmatched・説明の行はこの記録） / 問いをした委員の委員会 " + "・".join(f"{k}{v}" for k, v in byc.items()))
            print(f"  委員会の審査の日 {SHINSA['date']}: ◆ {len(d_all_q)} ◎ {len(d_all_a)}（委員間討議の所の ◆・副委員長の ○ {len(dis_q)}）")
        if not exchanges and not overall and not RG:
            print(f"  質疑: なし（{(sh.get('no_question') or {}).get('line')}行「{(sh.get('no_question') or {}).get('text')}」）")
        by_point = collections.defaultdict(list)
        for e in exchanges:
            for p in e.get("points") or []:
                by_point[p].append(e)
        if not b["points"]:
            print("  論点: なし（論点整理の回（の記録）が無い委員会）" if RONTEN is None else "  論点: なし（論点が出なかった議案）")
        for i, ptxt in enumerate(b["points"], 1):
            es = by_point.get(i, [])
            who = list(dict.fromkeys(e.get("questioner") for e in es))
            miss = next((p.get("missing") for p in pts if p.get("no") == i), None)
            print(f"  論点{i}" + (f"（{PCOMM.get(i, c['name'])}）" if PCOMM else "") + f"「{ptxt}」: 質疑 {len(es)}（{'・'.join(who) or 'なし'}）" + (f" / missing: {miss}" if miss else ""))
            rel = next((p.get("related") for p in pts if p.get("no") == i), None) or []
            for r in rel:
                print(f"      関わる発言 {r.get('line')}行 {r.get('speaker')}「{r.get('quote')}」")
        print(f"  論点のほかの質疑（points が空）: {sum(1 for e in exchanges if not e.get('points'))}")
        if b.get("about_bills_allowed"):
            # どの議案のことか（about_bills）の数。名指しの問いが1つも無い議案も出す
            tagged = [e for e in exchanges if isinstance(e.get("about_bills"), dict) and e["about_bills"].get("bills")]
            per = collections.Counter(x for e in tagged for x in e["about_bills"]["bills"])
            print(f"  どの議案のことか（about_bills）: 付けた {len(tagged)} / 付けない {len(exchanges) - len(tagged)}（2つ以上の議案 {sum(1 for e in tagged if len(e['about_bills']['bills']) > 1)}）")
            print("    議案ごと " + "・".join(f"{x.replace('議第', '').replace('号', '')}:{per[x]}" for x in b["bill_numbers"] if per[x]))
            none_ = [x for x in b["bill_numbers"] if not per[x]]
            print(f"    名指しの問いが無い議案 {len(none_)}: " + "・".join(x.replace("議第", "").replace("号", "") for x in none_))
        pr_ = (sh.get("discussion") or {}).get("proposal") if part is None else None
        if isinstance(pr_, dict):
            psts = [x for x in pr_.get("statements") or [] if isinstance(x, dict)]
            print(f"  討議をするかを決めた所 {(pr_.get('lines') or [None, None])[0]}〜{(pr_.get('lines') or [None, None])[1]}行: 結果 {pr_.get('result')} / 発言 {sum(1 for x in psts if not x.get('chair'))}（"
                  + "・".join(dict.fromkeys(x.get("speaker") for x in psts if not x.get("chair"))) + f"） / 委員長の言葉 {sum(1 for x in psts if x.get('chair'))} / 起立 {[x.get('line') for x in pr_.get('standing') or [] if isinstance(x, dict)]}行")
        if tdis["held"]:
            sts_all = (sh.get("discussion") or {}).get("statements") or []
            sts = [s for s in sts_all if not s.get("chair")]
            chs = [s for s in sts_all if s.get("chair")]
            print(f"  委員間討議: 発言 {len(sts)}（{'・'.join(dict.fromkeys(s.get('speaker') for s in sts))}）" + (f" / 委員長の言葉 {len(chs)}（{'・'.join(str(s.get('line')) for s in chs)}行）" if chs else ""))
        if PET:
            n_intro = sum(1 for e in exchanges for an in e.get("answers") or [] if str(an.get("role", "")).startswith("紹介議員"))
            print(f"  請願の審査の形: 紹介議員の答え {n_intro} / 理事者の答弁（◎） {len(all_a)} / 結果 {(sh.get('petition') or {}).get('result')}"
                  + "".join(f" / {k} {v}" for k, v in pet_info.items()))
        print(f"  untouched {sum(len(e['untouched']) if isinstance(e.get('untouched'), list) else 1 for e in exchanges if e.get('untouched'))} / doubts {len(d.get('doubts') or [])} / irregular {len(d.get('irregular') or [])}")
    return errs


def cmd_check(path: str) -> None:
    errs = check_draft(Path(path))
    if errs:
        print(f"NG（{len(errs)} 件）")
        for e in errs:
            print("  - " + e)
        sys.exit(1)
    if hidden_redacted_note():
        print("  " + hidden_redacted_note())
    print("OK")


def cmd_check_bill(bill: str, session: str | None = None) -> None:
    """区切りを持つ議案（3月の議第28号）のフォルダ全体を確かめる。"""
    cdir, c, b = find_bill(bill, session)
    if "parts" not in b:
        sys.exit(f"{bill} は区切り（parts）を持たない議案です（check で1つの下書きを確かめる）")
    sname = next(s for s, cs in SESSIONS.items() if cs.get(cdir) is c)
    key = file_key(b["bill_numbers"], sname)
    folder = DRAFTS_ROOT / sname / cdir / key
    errs: list[str] = []
    nos = [x["no"] for x in b["parts"]]
    if nos != list(range(1, len(nos) + 1)):
        errs.append(f"表の区切りの no が 1 から順ではありません: {nos}")
    want_files = ["part00.json"] + [f"part{n:02d}.json" for n in nos]
    have_files = sorted(p.name for p in folder.glob("*.json")) if folder.is_dir() else []
    for f in want_files:
        if f not in have_files:
            errs.append(f"{f} がありません")
    for f in have_files:
        if f not in want_files:
            errs.append(f"表に無いファイル {f} があります")
    # 表の区切りの範囲が、議案の範囲の中にあり、同じ日の中で重ならないこと
    for x in b["parts"]:
        rr = next((r for r in b["ranges"] if r["shinsa"] == x["shinsa"]), None)
        if rr is None or not (rr["range"][0] <= x["range"][0] <= x["range"][1] <= rr["range"][1]):
            errs.append(f"表の区切り{x['no']}の範囲 {x['range']} が議案の範囲の中にありません")
    for x, y in zip(b["parts"], b["parts"][1:]):
        if x["shinsa"] == y["shinsa"] and not x["range"][1] < y["range"][0]:
            errs.append(f"表の区切り{x['no']}と{y['no']}の範囲が重なっています")
    docs: dict[str, dict] = {}
    for f in want_files:
        p = folder / f
        if not p.exists():
            continue
        e = check_draft(p, quiet=True)
        if e:
            errs.append(f"{f} が check を通りません（{len(e)} 件。先頭：{e[0]}）")
        docs[f] = json.loads(p.read_text(encoding="utf-8"))
    seen_parts = [(dd.get("part") or {}).get("no") for f, dd in docs.items() if f != "part00.json"]
    if sorted(n for n in seen_parts if isinstance(n, int)) != sorted(n for n in nos if f"part{n:02d}.json" in docs):
        errs.append(f"区切りの no に抜けか重なりがあります（今 {seen_parts}）")
    for f, dd in docs.items():
        if f == "part00.json":
            continue
        x = next((x for x in b["parts"] if x["no"] == (dd.get("part") or {}).get("no")), None)
        if x is None or dd["part"].get("label") != x["label"] or f != f"part{x['no']:02d}.json":
            errs.append(f"{f}: part の no・label が表と違います")
    # ◆・◎ がちょうど1回ずつ（2日分の範囲。ファイルと行の組で数える）
    used: dict[str, list[tuple[str, int, str]]] = {"◆": [], "◎": []}
    marks = {r["shinsa"]["file"]: {s["start_line"]: s["marker"] for s in speeches(load_split(r["shinsa"]["file"]))} for r in b["ranges"]}

    def add(fname: str, ln: int, where: str) -> None:
        mk = marks.get(fname, {}).get(ln)
        if mk in used:
            used[mk].append((fname, ln, where))
        elif mk is None:
            errs.append(f"{where}: {fname} の {ln} 行は議案の記録の発言の開始行ではありません")

    for f, dd in docs.items():
        sh = dd.get("shinsa") or {}
        fn = sh.get("file")
        if f == "part00.json":
            oe = (dd.get("overall") or {}).get("overview_explanation") or {}
            for ln in oe.get("lines") or []:
                add(oe.get("file"), ln, f"{f} overview_explanation")
            for st in (sh.get("discussion") or {}).get("statements") or []:
                if not st.get("chair"):
                    for ln in st.get("lines") or []:
                        add(fn, ln, f"{f} statements")
            # 討議をするかを決めた所（proposal。2026-12-18 追加。令和5年9月の認第1号）の委員の発言
            pr0 = (sh.get("discussion") or {}).get("proposal")
            for st in (pr0.get("statements") or []) if isinstance(pr0, dict) else []:
                if isinstance(st, dict) and not st.get("chair"):
                    for ln in st.get("lines") or []:
                        add(fn, ln, f"{f} proposal.statements")
            continue
        for ex in sh.get("explanation") or []:
            for ln in ex.get("lines") or []:
                add(fn, ln, f"{f} explanation")
        for e in sh.get("exchanges") or []:
            for ln in e.get("question_lines") or []:
                add(fn, ln, f"{f} やり取り{e.get('no')}")
            for an in e.get("answers") or []:
                for ln in an.get("lines") or []:
                    add(fn, ln, f"{f} やり取り{e.get('no')}")
        for u in sh.get("unmatched") or []:
            for ln in u.get("lines") or []:
                add(fn, ln, f"{f} unmatched")
    totals = {}
    for mk in ("◆", "◎"):
        want = {(r["shinsa"]["file"], s["start_line"]) for r in b["ranges"] for s in speeches(load_split(r["shinsa"]["file"]))
                if s["marker"] == mk and r["range"][0] <= s["start_line"] <= r["range"][1]}
        got = [(fn, ln) for fn, ln, _ in used[mk]]
        dup = sorted({g for g in got if got.count(g) > 1})
        if dup:
            errs.append(f"同じ {mk} が2回以上使われています: {dup}")
        miss = sorted(want - set(got))
        if miss:
            errs.append(f"どのファイルにも入っていない {mk}: {miss}")
        out = sorted(set(got) - want)
        if out:
            errs.append(f"議案の範囲の外の {mk} を指しています: {out}")
        totals[mk] = len(want)
    print(f"# {key}（{c['name']}、{sname}）フォルダ {folder.relative_to(REPO_ROOT)}")
    print(f"範囲の ◆ {totals['◆']} / ◎ {totals['◎']}（" + "・".join(f"{r['shinsa']['date']} {r['range'][0]}〜{r['range'][1]}" for r in b["ranges"]) + "）")
    sums = collections.Counter()
    who_all = collections.Counter()
    for x in b["parts"]:
        dd = docs.get(f"part{x['no']:02d}.json")
        if dd is None:
            continue
        sh = dd["shinsa"]
        exs = sh.get("exchanges") or []
        row = {
            "やり取り": len(exs),
            "答弁の要約": sum(len(e.get("answers") or []) for e in exs),
            "unmatched": len(sh.get("unmatched") or []),
            "untouched": sum(1 for e in exs if e.get("untouched")),
            "chair": sum(len(e.get("chair") or []) for e in exs),
            "説明": len(sh.get("explanation") or []),
        }
        sums.update(row)
        who = collections.Counter(e.get("questioner") for e in exs)
        who_all.update(who)
        print(f"区切り{x['no']}「{x['label']}」: " + " / ".join(f"{k} {v}" for k, v in row.items()) + " / 尋ねた委員 " + "・".join(f"{k}{v}" for k, v in who.items()))
    print("合計: " + " / ".join(f"{k} {v}" for k, v in sums.items()) + f" / 尋ねた委員 {len(who_all)}人")
    print("  " + "・".join(f"{k}{v}" for k, v in who_all.most_common()))
    d0 = docs.get("part00.json")
    if d0:
        sts = (d0["shinsa"].get("discussion") or {}).get("statements") or []
        print(f"全体のファイル: 委員間討議の発言 {sum(1 for s in sts if not s.get('chair'))}（" + "・".join(s.get("speaker") for s in sts if not s.get("chair")) + "）/ 委員長の言葉 " + "・".join(f"{s.get('line')}行" for s in sts if s.get("chair")) + f" / 結果 {[r.get('line') for r in d0['shinsa'].get('results') or []]}")
        av_ = d0["shinsa"].get("after_vote")
        pr0 = (d0["shinsa"].get("discussion") or {}).get("proposal")
        if isinstance(pr0, dict):
            psts = [x for x in pr0.get("statements") or [] if isinstance(x, dict)]
            print(f"討議をするかを決めた所: 結果 {pr0.get('result')} / 発言 {sum(1 for x in psts if not x.get('chair'))}（" + "・".join(x.get("speaker") or "" for x in psts if not x.get("chair")) + f"）/ 委員長の言葉 {sum(1 for x in psts if x.get('chair'))} / 起立 {[x.get('line') for x in pr0.get('standing') or [] if isinstance(x, dict)]}行")
        if isinstance(av_, dict):
            sts_ = [x for x in av_.get("statements") or [] if isinstance(x, dict)]
            print("採決のあとの協議: " + (f"採決の前の言葉 {[x.get('line') for x in av_['announced'] if isinstance(x, dict)]}行 / " if isinstance(av_.get("announced"), list) else "") + f"発言 {sum(1 for x in sts_ if not x.get('chair'))} / 委員長の言葉 {sum(1 for x in sts_ if x.get('chair'))} / 決まったこと {len(av_.get('decided') or [])}行 / 翌日 {len(((av_.get('next_day') or {}).get('words')) or [])}行")
    if errs:
        print(f"NG（{len(errs)} 件）")
        for e in errs:
            print("  - " + e)
        sys.exit(1)
    if hidden_redacted_note():
        print("  " + hidden_redacted_note())
    print("OK")


def bill_sort_key(bill_number: str) -> tuple[str, int]:
    m = re.match(r"^(\D+)(\d+)号$", bill_number)
    return (m.group(1), int(m.group(2))) if m else (bill_number, 0)


def carry_about_bills(exchanges: list) -> None:
    """merge でやり取りの about_bills を運ぶ形にする（その場で書き替える）：札のあるもの（bills が1つ以上）は {bills, clue}、
    札の無いもの（null・{bills: [], clue: null}）は項目を落とす。項目が無いやり取りはそのまま"""
    for e in exchanges:
        if isinstance(e, dict) and "about_bills" in e:
            ab = e.pop("about_bills")
            if isinstance(ab, dict) and ab.get("bills"):
                e["about_bills"] = {"bills": list(ab["bills"]), "clue": ab["clue"]}


def mark_chair_questions(d: dict, committees: dict) -> None:
    """merge で、表の議案の chair_question_lines（委員長の問いの行）を問いに持つやり取りに chair_question: true を付ける（その場で書き替える）。
    表に chair_question_lines が無い議案（前からの会期のすべて）は何も変えない"""
    b = next((x for c in committees.values() if c["name"] == d.get("committee") for x in c["bills"] if x["bill_numbers"] == d.get("bill_numbers")), None)
    cq = set((b or {}).get("chair_question_lines") or [])
    if not cq:
        return
    for e in (d.get("shinsa") or {}).get("exchanges") or []:
        if isinstance(e, dict) and set(e.get("question_lines") or []) & cq:
            e["chair_question"] = True


def cmd_merge(session: str, out: Path | None = None) -> None:
    if session not in SESSIONS:
        sys.exit(f"会期 {session} の範囲と論点の表がありません（いまは {', '.join(SESSIONS)}）")
    COMMITTEES = SESSIONS[session]
    paths = draft_paths(session)
    if not paths:
        sys.exit(f"{(DRAFTS_ROOT / session).relative_to(REPO_ROOT)} に下書きがありません")
    reviews = []
    for p in paths:
        errs = check_draft(p, quiet=True)
        if errs:
            sys.exit(f"{p.relative_to(REPO_ROOT)} が check を通りません（{len(errs)} 件）。先に直してください")
        d = json.loads(p.read_text(encoding="utf-8"))
        if d.get("session") != session:
            sys.exit(f"{p.name}: session が {session} ではありません")
        # どの議案のことか（about_bills。2026-12-18 追加、令和5年 第3段階で運ぶようにした）：札のあるもの（bills が1つ以上）だけ
        # {bills, clue} の形で運ぶ（clue は照合で使う。画面には出さない）。札の無いもの（項目なし・null・bills が空）は項目を落とす。
        # この項目を持つのは表で about_bills_allowed のまとまりだけ（check で止める）なので、前からの会期のまとめたファイルは変わらない
        carry_about_bills((d.get("shinsa") or {}).get("exchanges") or [])
        # 請願の審査の形（shinsa.petition。2026-12-18 追加）は、下書きのまま運ぶ（令和5年 第11段階 F。行番号は照合で使い、変換で落とす。
        # 挨拶の欄 hearing.greetings も運ぶ：変換は読み飛ばし、照合は ◆・◎ の「ちょうど1回」の数えにだけ使う）。
        # この項目を持つのは表で petition のある議案だけ（check で止める）なので、前からの会期のまとめたファイルは変わらない
        # 委員長の問い（表の chair_question_lines。令和5年6月の議第55号の262行）：その行を問いに持つやり取りに chair_question: true の印を
        # 付けて運ぶ（変換は、この印のあるやり取りだけ尋ねた人の肩書「委員長」を通す。印は review に入れない）。
        # 表に chair_question_lines のある議案だけが持つので、前からの会期のまとめたファイルは変わらない
        mark_chair_questions(d, COMMITTEES)
        # 討議をするかを決めた所（discussion.proposal。2026-12-18 追加）は、下書きのまま運ぶ（令和5年 第7段階 F。行番号は照合で使い、変換で落とす）。
        # この項目を持つのは表で proposal のある議案だけ（check で止める）なので、前からの会期のまとめたファイルは変わらない
        reviews.append(d)
    for folder in part_folders(session):
        # 区切りを持つ議案：check-bill を通してから組み立てる（通らなければ止まる）
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                cmd_check_bill(folder.name, session)
        except SystemExit as ex:
            sys.exit(f"{folder.relative_to(REPO_ROOT)} が check-bill を通りません（{ex.code}）。先に直してください" + chr(10) + buf.getvalue())
        # 区切りを持つ議案の proposal（認第1号の全体のファイル）は、assemble_parts が discussion ごとそのまま運ぶ
        d = assemble_parts(folder)
        if d.get("session") != session:
            sys.exit(f"{folder.name}: session が {session} ではありません")
        reviews.append(d)
    keys = [(d["committee"], n) for d in reviews for n in d["bill_numbers"]]
    if len(set(keys)) != len(keys):
        sys.exit("同じ委員会・議案番号の下書きが重なっています")
    order = {c["name"]: i for i, c in enumerate(COMMITTEES.values())}
    reviews.sort(key=lambda d: (order.get(d["committee"], len(order)), bill_sort_key(d["bill_numbers"][0])))
    data = {
        "_note": (
            f"委員会の質疑（{session}）。委員会記録（takayama/sources/iinkai/）から、論点と、委員の問い・理事者の答弁を要約した下書き"
            "（takayama/committee/drafts/）を、committee_tool.py merge で1つにまとめたもの。中身は下書きのまま。"
            "画面に出さない項目（行番号、unmatched、doubts、irregular、point_clue）も含む。変換（convert_sessions.py）で落とす。"
            "並びは委員会の表（COMMITTEES）の順・最初の議案番号の順。一括審査はまとまりで1つ（bill_numbers に全部）。"
        ),
        "session_slug": session,
        "reviews": reviews,
    }
    out = out or COMMITTEE_ROOT / f"{session}.committee.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    try:
        shown = out.resolve().relative_to(REPO_ROOT)
    except ValueError:
        shown = out
    print(f"作りました: {shown}（{len(reviews)} 件）")


def main() -> None:
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "show":
        cmd_show(args[1])
    elif len(args) == 4 and args[0] == "show" and args[2] == "--session":
        cmd_show(args[1], args[3])
    elif len(args) == 4 and args[0] == "show" and args[2] == "--part":
        cmd_show(args[1], None, int(args[3]))
    elif len(args) == 6 and args[0] == "show" and args[2] == "--session" and args[4] == "--part":
        cmd_show(args[1], args[3], int(args[5]))
    elif len(args) == 2 and args[0] == "check":
        cmd_check(args[1])
    elif len(args) == 2 and args[0] == "check-bill":
        cmd_check_bill(args[1])
    elif len(args) == 4 and args[0] == "check-bill" and args[2] == "--session":
        cmd_check_bill(args[1], args[3])
    elif len(args) == 3 and args[0] == "merge" and args[1] == "--session":
        cmd_merge(args[2])
    elif len(args) == 5 and args[0] == "merge" and args[1] == "--session" and args[3] == "--out":
        cmd_merge(args[2], Path(args[4]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
