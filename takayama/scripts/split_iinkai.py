#!/usr/bin/env python3
"""
委員会の記録（会議録検索システムの文字版）を、発言ごとに切り分ける。

使い方（リポジトリ直下で）:
    python takayama/scripts/split_iinkai.py

入力: takayama/sources/iinkai/<日付>_<委員会>_<種類>.txt（FILES に並べたもの）
出力: takayama/sources/iinkai/split/<同じ名前>.speeches.json

本会議の切り分け（split_kaigiroku.py）と違う所:
- 発言の見出しに「（氏名君）」が無い。委員は「西本泰輝委員長」「水野千惠子委員」（氏名＋役職）、
  理事者は「都竹指令課長」「森本総務課職員」（氏＋役職）の形
- 冒頭の出席者の一覧（出席議員・理事者・事務局）から、見出しを「氏名」と「役職」に分ける。
  見出しが一覧のどれにも当たらない、または2人以上に当たるときは止まる
- 一覧の「（議長）」「（副議長）」は、その人だけに付く注記（note）。役職は前の行の「委員」のまま
- 事務局の人は、見出しが「氏＋議会事務局長」、一覧が「局長」。役職は「議会事務局長」とする（記号は ◎）。
  次長は、見出しが「氏＋議会事務局次長」、一覧が「次長」。役職は「議会事務局次長」とする（6月の記録から）
- 兼務の役職（「清見支所次長兼地域振興課長事務取扱」）は、見出しが「兼」の前だけのことがある。役職は見出しの側（「清見支所次長」）。全部の役職で当たらないときだけ見る
- △日程の行は無い。議案の範囲は委員会の道具（committee_tool.py）の側で行番号で持つ

同じ所:
- 行の頭が「○」（委員長・副委員長）、「◆」（委員）、「◎」（理事者）の行から新しい発言が始まり、
  見出しのあとに全角の空白が1つある。続きの行は全角の空白1つで始まる行
- それ以外の行（時刻・休憩、〔「異議なし」と呼ぶ者あり〕、出席者の一覧、空行など）は発言ではない（kind: "other"）
- 切り分けたものを順に改行（CRLF）でつなぐと、もとのファイルと一字も違わないことを確かめる（違えば終了コード 1）

例外（CONTINUATION_LINES）:
- 行の頭に全角の空白が無いが、前の発言の続きである行を、記録のファイルと行番号で1行ずつ指す
  （3月17日の予算決算の587行。586行の委員の発言の続き）。行の頭に空白が無い行を一律に続きとはしない。
  令和7年3月18日の自治基本条例等及び総合計画に関する特別委員会の239・247行は、行の頭が全角の空白6つの続き。
  令和7年9月22日の予算決算の225行は、224行の終わりで文が切れた答弁の続き（行の頭に空白が無い）。
  令和6年3月21日の予算決算の506・555・1063行は、行の頭が全角の空白6つの、委員の発言の続き（505行の沼津委員、
  554行の渡辺委員、1062行の倉田委員）。555行を続きにすると、そのあとの556・557行（ふつうの続きの形）も
  554行の発言に入る。1063行のあとの1064・1065行も同じ（1062行の発言に入る）。
  令和6年3月の同じ形の行（行の頭が全角の空白6つ）：3月6日の産業建設の論点整理の167行（166行の西本副委員長）、
  3月15日の福祉文教の256行（255行の福祉部長。そのあとの257行からも入る）・845行（839行からの委員長）、
  3月18日の産業建設の1076・1077行（1072行からの議会事務局書記。1077行も全角の空白6つなので、どちらも指す。
  そのあとの1078行も入る）。
  指した行が、空でなく、記号でも、ふつうの続きの形（全角の空白1つ）でも、半角の空白でも始まらず、
  発言のすぐあとに来ることを確かめる（違えば止まる）

例外（CONTINUATION_AFTER_BRACKET）:
- 〔「なし」と呼ぶ者あり〕のような〔…〕の行をはさんで、見出しの無いまま前の発言の人が話を続けている所を、
  記録のファイルと、続きの始めの行番号で指す（令和7年6月18日の予算決算の240行。238行の委員長の
  「他に御質疑はありませんか。」、239行の〔「なし」と呼ぶ者あり〕のあとの、240・241行の委員長の言葉）。
  指した行から、ふつうの続きの形（全角の空白1つ）の行が続くところまでを、1つの発言（kind: "speech"）にする。
  記号・見出し・役職・氏名は、〔…〕の行の前の発言のものを写し、"continued_from" にその発言の始めの行を入れる。
  〔…〕の行は、これまでどおり発言ではない（kind: "other"）。指した行が、ふつうの続きの形であること、
  その前の行が1つ以上の〔…〕の行で、さらにその前が発言の終わりであることを確かめる（違えば止まる）。
  この表に無い所は、これまでと同じ切り分けで、出す JSON も変わらない

例外（HEADING_CHAR_VARIANTS）:
- 見出しと出席者の一覧で、氏の字の形だけが違う所を、記録のファイルと（見出しの字 → 一覧の字）で指す
  （令和6年12月17日の産業建設委員会：見出し「◎尾崎建築住宅課長」、一覧「尾﨑啓介君」）。
  見出しをその字に置き換えたうえで一覧に当てる。出す JSON の見出し（heading）は記録の字のまま。
  指した字の組が、そのファイルで一度も使われなければ止まる。この表に無いファイルは、これまでと同じ

例外（HEADING_ROLE_LINES）:
- 見出しの役職が、出席者の一覧の役職と違う所を、記録のファイルと行番号で（見出しの役職 → 一覧の役職）指す
  （令和6年3月15日の福祉文教委員会の623・804行：見出し「◆水野千惠子委員」、一覧「副委員長　水野千惠子君」。
  令和6年3月6日の産業建設委員会の193行：見出し「◆西本泰輝委員」、一覧「副委員長　西本泰輝君」）。
  見出しの役職を一覧の役職に置き換えて一覧に当てる。出す JSON の見出し（heading）と役職（role）は記録の字のまま。
  指した行が見出しの行でないとき、見出しがその役職で終わらないときは止まる。この表に無いファイルは、これまでと同じ

例外（UNLISTED_LINES）:
- 出席者の一覧に載っていない理事者の見出しを、記録のファイルと行番号で指し、役職だけを当てる（speaker は null）
  （令和7年3月14日の予算決算の735・738行「◎森本総務課職員」）

例外（ROSTER_GROUP_LINES）:
- 出席者の一覧で、欄の名前（「理事者」）の字が抜けている所を、記録のファイルと行番号で（その行から始まる欄）指す
  （令和5年12月18日の産業建設委員会の17行：「市長　田中　明君」の行の頭に「理事者」が無く、そのままでは
  市長からあとが出席議員の欄に入る）。指した行から、その欄として読む。指した行が一覧の続きの行でないとき、
  その行で欄が変わらないとき（もう同じ欄のとき）は止まる。この表に無いファイルは、これまでと同じ

参考人（2026-12-18、令和5年6月14日の福祉文教委員会。請願第1号の参考人招致）:
- 出席者の一覧に「参考人」の欄がある（「参考人　…氏名君」。役職の列は無い）。この欄の人の役職は「参考人」とする。
  見出しは「◎氏＋参考人」で、理事者と同じく氏＋役職として一覧に当てる（記号は ◎、type は "answer"）。
  一覧に参考人の欄が無いファイルは、これまでと同じ

行番号は 1 から数える（CRLF を1つの改行として数える）。標準ライブラリだけで動く。
"""

from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "takayama" / "sources" / "iinkai"
OUT_DIR = SRC_DIR / "split"
FILES = [
    # 令和8年第2回定例会（3月）総務環境委員会
    "2026-03-03_soumu-kankyou_ronten.txt",
    "2026-03-11_soumu-kankyou_shinsa.txt",
    # 令和8年第2回定例会（3月）福祉文教委員会
    "2026-03-03_fukushi-bunkyou_ronten.txt",
    "2026-03-12_fukushi-bunkyou_shinsa.txt",
    # 令和8年第2回定例会（3月）産業建設委員会
    "2026-03-03_sangyou-kensetsu_ronten.txt",
    "2026-03-13_sangyou-kensetsu_shinsa.txt",
    # 令和8年第2回定例会（3月）予算決算特別委員会（3月16日・17日・18日）
    "2026-03-16_yosan-kessan_shinsa.txt",
    "2026-03-17_yosan-kessan_shinsa.txt",
    "2026-03-18_yosan-kessan_shinsa.txt",
    # 令和8年第4回定例会（6月）総務環境委員会
    "2026-06-04_soumu-kankyou_ronten.txt",
    "2026-06-16_soumu-kankyou_shinsa.txt",
    # 令和8年第4回定例会（6月）福祉文教委員会
    "2026-06-04_fukushi-bunkyou_ronten.txt",
    "2026-06-17_fukushi-bunkyou_shinsa.txt",
    # 令和8年第4回定例会（6月）産業建設委員会
    "2026-06-04_sangyou-kensetsu_ronten.txt",
    "2026-06-18_sangyou-kensetsu_shinsa.txt",
    "2026-06-19_yosan-kessan_shinsa.txt",
    # 令和8年第5回定例会（9月）産業建設委員会（総務環境・福祉文教は、審査の回の記録が載ってから）
    "2026-09-10_sangyou-kensetsu_ronten.txt",
    "2026-09-25_sangyou-kensetsu_shinsa.txt",
    # 令和7年第2回定例会（3月）総務環境委員会
    "2025-03-03_soumu-kankyou_ronten.txt",
    "2025-03-11_soumu-kankyou_shinsa.txt",
    # 令和7年第2回定例会（3月）福祉文教委員会
    "2025-03-03_fukushi-bunkyou_ronten.txt",
    "2025-03-12_fukushi-bunkyou_shinsa.txt",
    # 令和7年第2回定例会（3月）産業建設委員会
    "2025-03-03_sangyou-kensetsu_ronten.txt",
    "2025-03-13_sangyou-kensetsu_shinsa.txt",
    # 令和7年第2回定例会（3月）予算決算特別委員会（3月14日・17日・18日）
    "2025-03-14_yosan-kessan_shinsa.txt",
    "2025-03-17_yosan-kessan_shinsa.txt",
    "2025-03-18_yosan-kessan_shinsa.txt",
    # 令和7年第2回定例会（3月）自治基本条例等及び総合計画に関する特別委員会（議第26号の審査）
    "2025-03-18_jichi-sougou_shinsa.txt",
    # 令和7年第2回定例会（3月）高山駅西地区まちづくり構想に関する特別委員会（議第35号。3月5日は審査の進め方の協議）
    "2025-03-05_ekinishi_ronten.txt",
    "2025-03-13_ekinishi_shinsa.txt",
    # 令和7年第4回定例会（6月）総務環境委員会
    "2025-06-05_soumu-kankyou_ronten.txt",
    "2025-06-13_soumu-kankyou_shinsa.txt",
    # 令和7年第4回定例会（6月）産業建設委員会（6月13日は追加議案（議第68〜70号）の論点整理、6月17日は5件の審査）
    "2025-06-05_sangyou-kensetsu_ronten.txt",
    "2025-06-13_sangyou-kensetsu_ronten.txt",
    "2025-06-17_sangyou-kensetsu_shinsa.txt",
    # 令和7年第4回定例会（6月）予算決算特別委員会
    "2025-06-18_yosan-kessan_shinsa.txt",
    # 令和7年第5回定例会（9月）総務環境委員会
    "2025-09-04_soumu-kankyou_ronten.txt",
    "2025-09-12_soumu-kankyou_shinsa.txt",
    # 令和7年第5回定例会（9月）福祉文教委員会
    "2025-09-04_fukushi-bunkyou_ronten.txt",
    "2025-09-16_fukushi-bunkyou_shinsa.txt",
    # 令和7年第5回定例会（9月）産業建設委員会
    "2025-09-04_sangyou-kensetsu_ronten.txt",
    "2025-09-17_sangyou-kensetsu_shinsa.txt",
    # 令和7年第5回定例会（9月）予算決算特別委員会（9月18日・19日は認第1号、22日は認第2〜9号と議第81〜85号）
    "2025-09-18_yosan-kessan_shinsa.txt",
    "2025-09-19_yosan-kessan_shinsa.txt",
    "2025-09-22_yosan-kessan_shinsa.txt",
    # 令和7年第6回定例会（12月）総務環境委員会
    "2025-12-04_soumu-kankyou_ronten.txt",
    "2025-12-12_soumu-kankyou_shinsa.txt",
    # 12月17日は、審査を終えた議第111号の答弁の訂正だけの回（2026-12-13、第40段階。委員会の下書きの late の答弁が source_date で指す）
    "2025-12-17_soumu-kankyou_teisei.txt",
    # 令和7年第6回定例会（12月）福祉文教委員会
    "2025-12-04_fukushi-bunkyou_ronten.txt",
    "2025-12-15_fukushi-bunkyou_shinsa.txt",
    # 令和7年第6回定例会（12月）産業建設委員会
    "2025-12-04_sangyou-kensetsu_ronten.txt",
    "2025-12-16_sangyou-kensetsu_shinsa.txt",
    # 令和7年第6回定例会（12月）予算決算特別委員会（議第117〜123号）
    "2025-12-17_yosan-kessan_shinsa.txt",
    # 令和6年第5回定例会（12月）総務環境委員会（論点整理が12月5日と、追加の議第125〜127号の12月11日の2回）
    "2024-12-05_soumu-kankyou_ronten.txt",
    "2024-12-11_soumu-kankyou_ronten.txt",
    "2024-12-13_soumu-kankyou_shinsa.txt",
    # 令和6年第5回定例会（12月）福祉文教委員会
    "2024-12-05_fukushi-bunkyou_ronten.txt",
    "2024-12-16_fukushi-bunkyou_shinsa.txt",
    # 令和6年第5回定例会（12月）産業建設委員会
    "2024-12-05_sangyou-kensetsu_ronten.txt",
    "2024-12-17_sangyou-kensetsu_shinsa.txt",
    # 令和6年第5回定例会（12月）産業建設委員会総務環境委員会連合審査会（議第100号の説明と質疑。キー rengou）
    "2024-12-17_rengou_shinsa.txt",
    # 令和6年第5回定例会（12月）予算決算特別委員会（議第121〜123・128〜132号）
    "2024-12-18_yosan-kessan_shinsa.txt",
    # 令和6年第4回定例会（9月）総務環境委員会
    "2024-09-05_soumu-kankyou_ronten.txt",
    "2024-09-13_soumu-kankyou_shinsa.txt",
    # 令和6年第4回定例会（9月）福祉文教委員会
    "2024-09-05_fukushi-bunkyou_ronten.txt",
    "2024-09-17_fukushi-bunkyou_shinsa.txt",
    # 令和6年第4回定例会（9月）福祉文教委員会、閉会中の継続審査（議第97・98号。10月11日は論点整理、10月18日は審査）
    "2024-10-11_fukushi-bunkyou_ronten.txt",
    "2024-10-18_fukushi-bunkyou_shinsa.txt",
    # 令和6年第4回定例会（9月）産業建設委員会
    "2024-09-05_sangyou-kensetsu_ronten.txt",
    "2024-09-18_sangyou-kensetsu_shinsa.txt",
    # 令和6年第4回定例会（9月）予算決算特別委員会（9月19日・20日は認第1号、24日は認第2〜9号と議第91・92号）
    "2024-09-19_yosan-kessan_shinsa.txt",
    "2024-09-20_yosan-kessan_shinsa.txt",
    "2024-09-24_yosan-kessan_shinsa.txt",
    # 令和6年第3回定例会（6月）総務環境委員会（6月4日の論点整理は委員の発言が無い）
    "2024-06-04_soumu-kankyou_ronten.txt",
    "2024-06-13_soumu-kankyou_shinsa.txt",
    # 令和6年第3回定例会（6月）福祉文教委員会
    "2024-06-04_fukushi-bunkyou_ronten.txt",
    "2024-06-14_fukushi-bunkyou_shinsa.txt",
    # 令和6年第3回定例会（6月）予算決算特別委員会（議第78〜80号。産業建設委員会は付託なし）
    "2024-06-18_yosan-kessan_shinsa.txt",
    # 令和6年第1回定例会（3月）総務環境委員会
    "2024-03-06_soumu-kankyou_ronten.txt",
    "2024-03-14_soumu-kankyou_shinsa.txt",
    # 令和6年第1回定例会（3月）福祉文教委員会
    "2024-03-06_fukushi-bunkyou_ronten.txt",
    "2024-03-15_fukushi-bunkyou_shinsa.txt",
    # 令和6年第1回定例会（3月）産業建設委員会
    "2024-03-06_sangyou-kensetsu_ronten.txt",
    "2024-03-18_sangyou-kensetsu_shinsa.txt",
    # 令和6年第1回定例会（3月）予算決算特別委員会（19日は互選と議第34〜38号と議第39号、21日は議第39号、22日は議第40〜47号）
    "2024-03-19_yosan-kessan_shinsa.txt",
    "2024-03-21_yosan-kessan_shinsa.txt",
    "2024-03-22_yosan-kessan_shinsa.txt",
    # 令和5年第5回定例会（12月）総務環境委員会
    "2023-12-06_soumu-kankyou_ronten.txt",
    "2023-12-14_soumu-kankyou_shinsa.txt",
    # 令和5年第5回定例会（12月）福祉文教委員会（13日は追加の議第170・171号の論点整理）
    "2023-12-06_fukushi-bunkyou_ronten.txt",
    "2023-12-13_fukushi-bunkyou_ronten.txt",
    "2023-12-15_fukushi-bunkyou_shinsa.txt",
    # 令和5年第5回定例会（12月）産業建設委員会
    "2023-12-06_sangyou-kensetsu_ronten.txt",
    "2023-12-18_sangyou-kensetsu_shinsa.txt",
    # 令和5年第5回定例会（12月）予算決算特別委員会（互選と議第164〜168・172号）
    "2023-12-19_yosan-kessan_shinsa.txt",
    # 令和5年第4回定例会（9月）総務環境委員会
    "2023-09-06_soumu-kankyou_ronten.txt",
    "2023-09-14_soumu-kankyou_shinsa.txt",
    # 令和5年第4回定例会（9月）福祉文教委員会
    "2023-09-06_fukushi-bunkyou_ronten.txt",
    "2023-09-15_fukushi-bunkyou_shinsa.txt",
    # 令和5年第4回定例会（9月）産業建設委員会（13日は追加の議第103号の論点整理。現地調査をはさむ）
    "2023-09-06_sangyou-kensetsu_ronten.txt",
    "2023-09-13_sangyou-kensetsu_ronten.txt",
    "2023-09-19_sangyou-kensetsu_shinsa.txt",
    # 令和5年第4回定例会（9月）予算決算特別委員会（互選と認第1号の初日、認第1号の続き、認第2〜9号と議第94〜96号）
    "2023-09-20_yosan-kessan_shinsa.txt",
    "2023-09-21_yosan-kessan_shinsa.txt",
    "2023-09-22_yosan-kessan_shinsa.txt",
    # 令和5年第3回定例会（6月）総務環境委員会
    "2023-06-06_soumu-kankyou_ronten.txt",
    "2023-06-15_soumu-kankyou_shinsa.txt",
    # 令和5年第3回定例会（6月）福祉文教委員会（14日は請願第1号の参考人招致と論点整理。出席者の一覧に参考人の欄がある）
    "2023-06-06_fukushi-bunkyou_ronten.txt",
    "2023-06-14_fukushi-bunkyou_sankounin.txt",
    "2023-06-16_fukushi-bunkyou_shinsa.txt",
    # 令和5年第3回定例会（6月）産業建設委員会
    "2023-06-06_sangyou-kensetsu_ronten.txt",
    "2023-06-19_sangyou-kensetsu_shinsa.txt",
    # 令和5年第3回定例会（6月）予算決算特別委員会（互選と議第59・80・60号）
    "2023-06-20_yosan-kessan_shinsa.txt",
]

# 行の頭に全角の空白が無いが、前の発言の続きとして扱う行（記録のファイル → 行番号。1 から数える）
CONTINUATION_LINES: dict[str, set[int]] = {
    # 586行（委員の問い）の続き。行の頭に全角の空白が無い
    "2026-03-17_yosan-kessan_shinsa.txt": {587},
    # 238行・246行（委員長の「休憩を解いて、会議を続行します。」）の続き。行の頭が全角の空白6つ（2026-12-10）
    "2025-03-18_jichi-sougou_shinsa.txt": {239, 247},
    # 223行（国保年金課長の答弁）の続き。224行の終わりで文が切れ、225行は行の頭に全角の空白が無い（2026-12-12）
    "2025-09-22_yosan-kessan_shinsa.txt": {225},
    # 505行（沼津委員）・554行（渡辺委員）・1062行（倉田委員）の問いの続き。行の頭が全角の空白6つ。
    # 556・557行と1064・1065行は、そのあとのふつうの続きで、554行・1062行の発言に入る
    # （2026-12-17、令和6年3月21日の予算決算）
    "2024-03-21_yosan-kessan_shinsa.txt": {506, 555, 1063},
    # 166行（西本副委員長）の続き。行の頭が全角の空白6つ（2026-12-17、令和6年3月6日の産業建設の論点整理）
    "2024-03-06_sangyou-kensetsu_ronten.txt": {167},
    # 255行（福祉部長の議第13号の説明）・839行（委員長）の続き。行の頭が全角の空白6つ。
    # 257行からのふつうの続きも255行の発言に入る（2026-12-17、令和6年3月15日の福祉文教）
    "2024-03-15_fukushi-bunkyou_shinsa.txt": {256, 845},
    # 1072行（議会事務局書記の政策課題研修の説明）の続き。1076・1077行とも行の頭が全角の空白6つ。
    # 1078行のふつうの続きも入る（2026-12-17、令和6年3月18日の産業建設）
    "2024-03-18_sangyou-kensetsu_shinsa.txt": {1076, 1077},
    # 1000行（契約管財課長の答弁）の続き。行の頭が全角の空白6つ（2026-12-26、令和6年9月19日の予算決算）
    "2024-09-19_yosan-kessan_shinsa.txt": {1001},
    # 93行（委員長）の続き。96・97行とも行の頭が全角の空白6つ。
    # 98・99行のふつうの続きも入る（2026-12-26、令和6年12月5日の産業建設の論点整理）
    "2024-12-05_sangyou-kensetsu_ronten.txt": {96, 97},
    # 544行（副委員長）・998行（委員の問い）・1092行（委員の政策提言の日程の話）の続き。行の頭が全角の空白6つ
    # （2026-12-26、令和6年12月17日の産業建設）
    "2024-12-17_sangyou-kensetsu_shinsa.txt": {545, 999, 1094},
    # 185行（委員長）の続き。行の頭が全角の空白6つ。
    # 191・192行のふつうの続きも入る（2026-12-26、令和8年3月3日の産業建設の論点整理）
    "2026-03-03_sangyou-kensetsu_ronten.txt": {190},
}
# 〔…〕の行をはさんだ、見出しの無い続き（記録のファイル → 続きの始めの行番号。1 から数える）
CONTINUATION_AFTER_BRACKET: dict[str, set[int]] = {
    # 238行（委員長「他に御質疑はありませんか。」）、239行〔「なし」と呼ぶ者あり〕のあとの240・241行（委員長。2026-12-12）
    "2025-06-18_yosan-kessan_shinsa.txt": {240},
}
BRACKET_RE = re.compile(r"^　*〔.*〕$")
# 出席者の一覧に載っていない理事者の見出し（記録のファイル → 行番号 → 見出しの役職）。
# 一覧に無い人は氏名を当てず、speaker と roster_line は null にする（2026-12-10、令和7年3月14日の予算決算）
UNLISTED_LINES: dict[str, dict[int, str]] = {
    # 「◎森本総務課職員」。一覧の理事者の欄に総務課職員が無い
    "2025-03-14_yosan-kessan_shinsa.txt": {735: "総務課職員", 738: "総務課職員"},
}

# 見出しの役職が一覧の役職と違う所（記録のファイル → 行番号 → (見出しの役職, 一覧の役職)）
HEADING_ROLE_LINES: dict[str, dict[int, tuple[str, str]]] = {
    # 「◆水野千惠子委員」。一覧では副委員長（2026-12-17、令和6年3月15日の福祉文教。議第14号の委員間討議と、委員会の審査方針の話）
    "2024-03-15_fukushi-bunkyou_shinsa.txt": {623: ("委員", "副委員長"), 804: ("委員", "副委員長")},
    # 「◆西本泰輝委員」。一覧では副委員長（令和6年3月6日の産業建設の論点整理）
    "2024-03-06_sangyou-kensetsu_ronten.txt": {193: ("委員", "副委員長")},
    # 「◆水野千惠子委員」。一覧では副委員長（2026-12-18、令和5年9月6日の福祉文教の論点整理。議第83号の論点の話）
    "2023-09-06_fukushi-bunkyou_ronten.txt": {84: ("委員", "副委員長"), 131: ("委員", "副委員長")},
}

# 見出しと出席者の一覧で、氏の字の形だけが違う所（記録のファイル → 見出しの字 → 一覧の字）
HEADING_CHAR_VARIANTS: dict[str, dict[str, str]] = {
    # 見出し「◎尾崎建築住宅課長」、一覧「建築住宅課長　尾﨑啓介君」（2026-12-16、令和6年12月17日の産業建設）
    "2024-12-17_sangyou-kensetsu_shinsa.txt": {"崎": "﨑"},
}

# 出席者の一覧で、欄の名前の字が抜けている行（記録のファイル → 行番号 → 欄の名前）
ROSTER_GROUP_LINES: dict[str, dict[int, str]] = {
    # 17行「　…市長　…田中　明君」の頭に「理事者」が無い（2026-12-18、令和5年12月18日の産業建設）
    "2023-12-18_sangyou-kensetsu_shinsa.txt": {17: "理事者"},
}

HEAD_RE = re.compile(r"^([○◆◎])([^　\s]+)　")
CONT_RE = re.compile(r"^　(?!　)\S")
# 出席者の一覧の行：「出席議員　…委員長　…西本泰輝君」「　…　榎　隆司君」
ROSTER_GROUP_RE = re.compile(r"^(出席議員|理事者|参考人|事務局)　+(.*)$")
ROSTER_CONT_RE = re.compile(r"^　{5,}(.*)$")
# 役職と氏名のあいだは全角の空白2つ以上。氏名の中の空白（「榎　隆司」）は1つ
ROSTER_ITEM_RE = re.compile(r"^(?:(\S+)　{2,})?(\S+(?:　\S+)?)君$")
# 役職だけの行（氏名が次の行にある）：「　…　委員」
ROSTER_ROLE_ONLY_RE = re.compile(r"^[^\s　（）]+(?<!君)$")


def fail(msg: str) -> None:
    print(f"エラー: {msg}", file=sys.stderr)
    sys.exit(1)


def read_roster(lines: list[str], name: str = "") -> list[dict]:
    """冒頭の出席者の一覧を読む。役職が空の行は、前の行の役職を引き継ぐ。"""
    roster: list[dict] = []
    group = None
    role = None
    group_lines = ROSTER_GROUP_LINES.get(name, {})
    used_group_lines: set[int] = set()
    for i, line in enumerate(lines):
        if HEAD_RE.match(line) or line.startswith("　　　　　午"):
            break
        g = ROSTER_GROUP_RE.match(line)
        if g:
            group, body = g.group(1), g.group(2)
            if group == "参考人":
                # 参考人の欄には役職の列が無い。役職は「参考人」（令和5年6月14日の福祉文教）
                role = "参考人"
        elif group and ROSTER_CONT_RE.match(line):
            body = ROSTER_CONT_RE.match(line).group(1)
            if i + 1 in group_lines:
                if group_lines[i + 1] == group:
                    fail(f"{name}: 欄の名前の抜けとして指した {i + 1} 行は、もう {group} の欄です")
                group, role = group_lines[i + 1], None
                used_group_lines.add(i + 1)
        else:
            if line.strip() == "" and group:
                break
            continue
        if ROSTER_ROLE_ONLY_RE.match(body):
            # 9月10日の産業建設：「委員」だけの行のあと、「（副議長）　…石原正裕君」が続く。役職だけを次の行へ渡す
            role = body
            continue
        m = ROSTER_ITEM_RE.match(body)
        if not m:
            fail(f"出席者の一覧の {i + 1} 行目が読めません: {line}")
        note = None
        if m.group(1) and m.group(1).startswith("（"):
            # 「（議長）」「（副議長）」は、その人に付く注記。役職は前の行の「委員」を引き継ぎ、次の行へは渡さない
            note = m.group(1)
        elif m.group(1):
            role = m.group(1)
        name = m.group(2)
        item = {"group": group, "role": role, "name": name, "name_plain": name.replace("　", ""), "line": i + 1}
        if note:
            item["note"] = note
        roster.append(item)
    if not roster:
        fail("出席者の一覧が見つかりません")
    if used_group_lines != set(group_lines):
        fail(f"{name}: 欄の名前の抜けとして指した行 {sorted(set(group_lines) - used_group_lines)} が、一覧の続きの行ではありません")
    return roster


def resolve_heading(heading: str, marker: str, roster: list[dict]) -> dict:
    """見出しを、出席者の一覧の1人に当てる。"""
    hits = []
    for p in roster:
        full = p["name_plain"]
        if p["group"] == "出席議員":
            # 委員：氏名＋役職（委員長・副委員長・委員・議長）
            if heading == full + p["role"]:
                hits.append((p, p["role"]))
            elif marker == "○" and p["role"] == "委員長" and heading == full + "議長":
                # 予算決算特別委員会（6月19日）：委員長の互選までは、議長が「○…議長」の見出しで進める。
                # 一覧では、のちに互選された委員長として載っている
                hits.append((p, "議長"))
        else:
            # 理事者：氏＋役職。氏は氏名の頭の1文字以上
            for k in range(1, len(full)):
                if heading == full[:k] + p["role"]:
                    hits.append((p, p["role"]))
                elif p["group"] == "事務局" and heading == full[:k] + "議会事務" + p["role"]:
                    # 事務局は、見出しが「氏＋議会事務局長」、一覧が「局長」
                    hits.append((p, "議会事務" + p["role"]))
                elif p["group"] == "事務局" and heading == full[:k] + "議会事務局" + p["role"]:
                    # 事務局の次長は、見出しが「氏＋議会事務局次長」、一覧が「次長」
                    hits.append((p, "議会事務局" + p["role"]))
    if not hits:
        # 一覧の役職が「清見支所次長兼地域振興課長事務取扱」のような兼務で、見出しが「兼」の前だけのとき
        for p in roster:
            if p["group"] == "理事者" and "兼" in p["role"]:
                head_role = p["role"].split("兼")[0]
                full = p["name_plain"]
                for k in range(1, len(full)):
                    if heading == full[:k] + head_role:
                        hits.append((p, head_role))
    if len(hits) != 1:
        fail(f"見出し「{heading}」が出席者の一覧の {len(hits)} 人に当たります")
    p, role = hits[0]
    expected = {"○": ("出席議員",), "◆": ("出席議員",), "◎": ("理事者", "事務局", "参考人")}[marker]
    if p["group"] not in expected:
        fail(f"見出し「{marker}{heading}」の人が {p['group']} の欄にいます")
    return {"role": role, "speaker": p["name_plain"], "roster_line": p["line"]}


def split_file(name: str) -> dict:
    raw = (SRC_DIR / name).read_bytes().decode("utf-8")
    lines = raw.split("\r\n")
    roster = read_roster(lines, name)
    segments: list[dict] = []
    cont_lines = CONTINUATION_LINES.get(name, set())
    used_cont: set[int] = set()
    used_unlisted: set[int] = set()
    used_variants: set[str] = set()
    used_role_lines: set[int] = set()
    for n in cont_lines:
        if not (1 <= n <= len(lines)):
            fail(f"{name}: 続きとして指した {n} 行目がありません")
        t = lines[n - 1]
        if t == "" or t[0] in "○◆◎" or CONT_RE.match(t) or (t[0].isspace() and t[0] != "　"):
            fail(f"{name}: 続きとして指した {n} 行目が、空か、記号か、ふつうの続きの形（全角の空白1つ）か、半角の空白で始まります")

    after_bracket = CONTINUATION_AFTER_BRACKET.get(name, set())
    used_after: set[int] = set()
    for n in after_bracket:
        if not (2 <= n <= len(lines)) or not CONT_RE.match(lines[n - 1]):
            fail(f"{name}: 〔…〕のあとの続きとして指した {n} 行目が、ふつうの続きの形（全角の空白1つ）ではありません")
        if not BRACKET_RE.match(lines[n - 2]):
            fail(f"{name}: 〔…〕のあとの続きとして指した {n} 行目の前の行が、〔…〕の行ではありません")

    def push_other(i: int) -> None:
        if segments and segments[-1]["kind"] == "other" and segments[-1]["end_line"] == i:
            segments[-1]["end_line"] = i + 1
            segments[-1]["lines"].append(lines[i])
        else:
            segments.append({"kind": "other", "start_line": i + 1, "end_line": i + 1, "lines": [lines[i]]})

    i = 0
    while i < len(lines):
        line = lines[i]
        m = HEAD_RE.match(line)
        if m:
            marker, heading = m.group(1), m.group(2)
            unlisted = UNLISTED_LINES.get(name, {})
            if (i + 1) in unlisted:
                role = unlisted[i + 1]
                if marker != "◎" or not heading.endswith(role):
                    fail(f"{name}: {i + 1} 行目は一覧に無い見出しとして指しましたが、見出し「{marker}{heading}」が役職「{role}」で終わる ◎ ではありません")
                used_unlisted.add(i + 1)
                who = {"role": role, "speaker": None, "roster_line": None}
            else:
                variants = HEADING_CHAR_VARIANTS.get(name, {})
                looked = heading
                for a, b in variants.items():
                    if a in looked:
                        looked = looked.replace(a, b)
                        used_variants.add(a)
                role_fix = HEADING_ROLE_LINES.get(name, {}).get(i + 1)
                if role_fix:
                    h_role, r_role = role_fix
                    if not looked.endswith(h_role):
                        fail(f"{name}: {i + 1} 行目の見出し「{marker}{heading}」が役職「{h_role}」で終わりません")
                    used_role_lines.add(i + 1)
                    who = resolve_heading(looked[: -len(h_role)] + r_role, marker, roster)
                    who = {**who, "role": h_role}
                else:
                    who = resolve_heading(looked, marker, roster)
            start = i
            i += 1
            while i < len(lines) and not HEAD_RE.match(lines[i]) and (CONT_RE.match(lines[i]) or (i + 1) in cont_lines):
                if (i + 1) in cont_lines:
                    used_cont.add(i + 1)
                i += 1
            segments.append(
                {
                    "kind": "speech",
                    "marker": marker,
                    "type": {"○": "chair", "◆": "member", "◎": "answer"}[marker],
                    "heading": heading,
                    "role": who["role"],
                    "speaker": who["speaker"],
                    "roster_line": who["roster_line"],
                    "start_line": start + 1,
                    "end_line": i,
                    "lines": lines[start:i],
                }
            )
            continue
        if (i + 1) in after_bracket:
            # 〔…〕の行の前の発言を探す（あいだは〔…〕の行だけ）
            k = len(segments) - 1
            if k < 1 or segments[k]["kind"] != "other" or not all(BRACKET_RE.match(t) for t in segments[k]["lines"]) or segments[k - 1]["kind"] != "speech":
                fail(f"{name}: 〔…〕のあとの続きとして指した {i + 1} 行目の前が、発言のあとの〔…〕の行だけではありません")
            prev = segments[k - 1]
            start = i
            i += 1
            while i < len(lines) and not HEAD_RE.match(lines[i]) and CONT_RE.match(lines[i]):
                i += 1
            used_after.add(start + 1)
            seg = {key: prev[key] for key in ("kind", "marker", "type", "heading", "role", "speaker", "roster_line")}
            seg.update({"continued_from": prev["start_line"], "start_line": start + 1, "end_line": i, "lines": lines[start:i]})
            segments.append(seg)
            continue
        if line and line[0] in "○◆◎":
            fail(f"{name}: {i + 1} 行目の頭に記号がありますが、見出しの形ではありません")
        push_other(i)
        i += 1

    if used_variants != set(HEADING_CHAR_VARIANTS.get(name, {})):
        fail(f"{name}: 字の形の違いとして指した字 {sorted(set(HEADING_CHAR_VARIANTS.get(name, {})) - used_variants)} が、見出しにありません")
    if used_role_lines != set(HEADING_ROLE_LINES.get(name, {})):
        fail(f"{name}: 役職の違いとして指した行 {sorted(set(HEADING_ROLE_LINES.get(name, {})) - used_role_lines)} が、見出しの行ではありません")
    if used_unlisted != set(UNLISTED_LINES.get(name, {})):
        fail(f"{name}: 一覧に無い見出しとして指した行 {sorted(set(UNLISTED_LINES.get(name, {})) - used_unlisted)} が、見出しの行ではありません")
    if used_after != after_bracket:
        fail(f"{name}: 〔…〕のあとの続きとして指した行 {sorted(after_bracket - used_after)} を使いませんでした")
    if used_cont != cont_lines:
        fail(f"{name}: 続きとして指した行 {sorted(cont_lines - used_cont)} が、発言のすぐあとにありません")

    rebuilt = "\r\n".join(l for s in segments for l in s["lines"])
    if rebuilt != raw:
        fail(f"{name}: つなぎ直した文字がもとのファイルと違います")
    covered = [n for s in segments for n in range(s["start_line"], s["end_line"] + 1)]
    if covered != list(range(1, len(lines) + 1)):
        fail(f"{name}: 行番号に抜けか重なりがあります")

    for s in segments:
        s["text"] = "\r\n".join(s.pop("lines"))
    return {
        "file": f"takayama/sources/iinkai/{name}",
        "line_count": len(lines),
        "roster": [{k: p[k] for k in ("group", "role", "name", "line", "note") if k in p} for p in roster],
        "segments": segments,
    }


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    for name in FILES:
        data = split_file(name)
        out = OUT_DIR / name.replace(".txt", ".speeches.json")
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        speeches = [s for s in data["segments"] if s["kind"] == "speech"]
        c = collections.Counter(s["marker"] for s in speeches)
        print(f"{name}: {data['line_count']} 行 / 出席者 {len(data['roster'])} / 発言 {len(speeches)}（○{c['○']} ◆{c['◆']} ◎{c['◎']}）/ つなぎ直し一致")
        heads = collections.Counter((s["marker"], s["heading"], s["role"]) for s in speeches)
        for (mk, h, r), n in heads.items():
            print(f"  {mk}{h} → 役職「{r}」: {n}")


if __name__ == "__main__":
    main()
