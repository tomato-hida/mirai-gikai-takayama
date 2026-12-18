#!/usr/bin/env python3
"""
一般質問の通告（PDF）から取り出した文字から、一般質問の元データ（JSON）を作る。

使い方（リポジトリ直下で。Windows の Git Bash には pdftotext が付いている）:
    pdftotext -raw -enc UTF-8 takayama/sources/ippann2609.pdf takayama/sources/ippann2609.raw.txt
    python takayama/scripts/extract_questions_pdf.py          # すべての会期
    python takayama/scripts/extract_questions_pdf.py 12       # 令和8年12月だけ（03・06・09・12・r5-06・r5-09・r5-12・r6-03・r6-06・r6-09・r6-12・r7-03・r7-06・r7-09・r7-12 のどれか）

会期ごとの入力・出力は SESSIONS にある。キーは令和8年が月（03・06・09・12）、令和7年は「r7-」＋月、令和6年は「r6-」＋月、令和5年は「r5-」＋月。
- r5-06：takayama/sources/202306sitsumon.raw.txt → takayama/data/reiwa5-06-teireikai.questions.json
- r5-09：takayama/sources/2023ippansitsumon1.raw.txt → takayama/data/reiwa5-09-teireikai.questions.json
- r5-12：takayama/sources/202312ippannsitumon1-1.raw.txt → takayama/data/reiwa5-12-teireikai.questions.json
- r6-06：takayama/sources/202406ippan.raw.txt → takayama/data/reiwa6-06-teireikai.questions.json
- r6-09：takayama/sources/202409ippan.raw.txt → takayama/data/reiwa6-09-teireikai.questions.json
- r6-12：takayama/sources/ippan2412-2.raw.txt → takayama/data/reiwa6-12-teireikai.questions.json
- r7-03：takayama/sources/ippan2503.raw.txt → takayama/data/reiwa7-03-teireikai.questions.json
- r7-06：takayama/sources/isshitu2506.raw.txt → takayama/data/reiwa7-06-teireikai.questions.json
- r7-09：takayama/sources/ippan0709.raw.txt → takayama/data/reiwa7-09-teireikai.questions.json
- r7-12：takayama/sources/isshitsu2512.raw.txt → takayama/data/reiwa7-12-teireikai.questions.json
- 03：takayama/sources/ippan2603-03.raw.txt → takayama/data/reiwa8-03-teireikai.questions.json
- 06：takayama/sources/ippan2606-02.raw.txt → takayama/data/reiwa8-06-teireikai.questions.json
- 09：takayama/sources/ippann2609.raw.txt → takayama/data/reiwa8-09-teireikai.questions.json
- 12：takayama/sources/ippan2612-2.raw.txt → takayama/data/reiwa8-12-teireikai.questions.json

決まり（文言は一字も変えない。変えるのは次の点だけ）:
- 行の折り返しはつなぐ（改行を取るだけで、文字は足さない）
- ページの先頭の番号（3月・9月は「- 1 -」、6月・12月は「1」）は外す。1 から続く番号であることを確かめる
- 大項目の番号（「１．」）と小項目の番号（「①」）は外す（並び順は配列の順で持つ）。
  大項目は、その議員の次の番号の行だけ（折り返しの行頭の「６６．１％」を大項目と取り違えないため）。
  番号のあとの点が半角の「.」の大項目もある（令和5年9月の「３.インバウンドの対応について」）。
  半角の「.」のすぐあとが数字の行は、小数として大項目にしない（「３.２％」）。組み立て直しのときは元の点に戻す
- 小項目の下の「ア．」「イ．」「ウ．」は、親の小項目とは分けて children に持つ（番号は残す）
- 本文に入り込んだふりがな（会期ごとの ruby_fixes）と、そのあとの空白を外す。外したことは JSON の _ruby_removed に残す。
  location が「6-①」なら小項目の文、「6」なら大項目の題から外す（令和5年9月の題「クマ剥はぎ」）
- 議員名は、順序表の「山腰 恵一」のような姓と名のあいだの空白を外す。会派名の中の空白（「無 会 派」「未 来」）も外す
- 日付は西暦（2026-09-14）、ページは数字にする。年は会期の設定（year）から取る
- 議席番号（seat）は、会議録 第1号がある会期（3月・6月）は出席議員の一覧から取り、通告の文字版と
  会議録の発言の見出し（◆１５番（山腰恵一君））の両方と一致することを確かめる。
  文字版の名前の字が欠けている所は、会期ごとの tsuukoku_name_aliases で読み替える（3月の「車　明良」）。
  第1号が無く通告の文字版がある会期（9月）は文字版から取る。どちらも無い会期は null

最後に、外した番号・ふりがなを戻して組み立て直した文字が、PDF から取り出した文字と
一字も違わないことを確かめる（違えば終了コード 1）。

通告の文字版がある会期は、そのあと、取り出した文（ふりがなを外したあと）と文字版を小項目ごとに比べて、
違う所を出す（止めない）。全角・半角（NFKC でそろう字）と空白の違いは数えない。PDF の文字の側にも
ふりがなが入っているので、上の一致の確かめではふりがなの混ざりが見つからない。この比べで見つける。
notice_text_differences に書いていない場所の違いには「（書き留めていない）」を付ける。

標準ライブラリだけで動く。
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCES_DIR = REPO_ROOT / "takayama" / "sources"
DATA_DIR = REPO_ROOT / "takayama" / "data"
SEAT_RE = re.compile(r"^[◯○]([０-９]+)番　(.+?)議員\s*$")

# 会期ごとの設定
# - ruby_fixes：本文に入り込んだふりがな。PDF の漢字の上にふりがなが付いていて、取り出すと本文の中に入る。
#   extracted（取り出した文字のまま）を fixed（本文の漢字だけ）に置き換える。
#   どちらも前後の1字を含めて、その小項目の中で1か所だけになるようにしてある（戻すときも1か所に決まる）。
#   location は小項目なら「6-①」、大項目の題なら「6」。
# - tsuukoku_txt：通告の文字版（議席番号を取る）。無い会期は None（seat は null）
# - attendance_txt：会議録 第1号（出席議員の一覧から議席番号を取る）。無い会期は書かない
# - speech_txts：一般質問の日の会議録（発言の見出しの議席番号と照らす）
# - notice_text_differences：通告の PDF と文字版の違い（文言は PDF のとおりにしている）
SESSIONS: dict[str, dict] = {
    "03": {
        "year": 2026,  # 令和8年
        "raw_txt": "ippan2603-03.raw.txt",
        "pdf": "ippan2603-03.pdf",
        "out_json": "reiwa8-03-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/023/062/ippan2603-03.pdf",
        "session_slug": "reiwa8-03-teireikai",
        "title": "令和８年第２回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_032300sr.txt",
        # 文字版は「車戸明良」の「戸」が全角の空白になっている（「◯２２番　車　明良議員」）。その名前を読み替える
        "tsuukoku_name_aliases": {"車　明良": "車戸明良"},
        "attendance_txt": "kaigiroku/2026-02-26_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2026-03-05_dai2gou.txt",
            "kaigiroku/2026-03-06_dai3gou.txt",
            "kaigiroku/2026-03-09_dai4gou.txt",
        ],
        "drafted_on": "2026-12-04",
        "ruby_fixes": [],
        # 文字版の段落の改行（倉田博之 13か所）は、6月・9月と同じく記さない
        "notice_text_differences": [
            {"questioner": "西田稔", "location": "1-②", "kind": "文の有無", "detail": "文字版は②と③のあいだに「以上、二つの事案についてお話をいただきたい」の1行がある。PDF には無い"},
            {"questioner": "山腰恵一", "location": "1-④", "kind": "空白", "detail": "文字版は「救命サポーター　ｔｅａｍ　ＡＳＵＫＡ」と全角の空白、PDF から取り出した文字は半角の空白（2か所）"},
            {"questioner": "中筬博之", "location": "3（大項目の題）", "kind": "文の有無", "detail": "文字版は「リフィル処方箋について統的酒造り」の振興について」と、題のあとに「統的酒造り」の振興について」が続く。PDF は「リフィル処方箋について」だけ"},
            {"questioner": "片野晶子", "location": "2（大項目の題）", "kind": "字の有無", "detail": "文字版は「ＩＣＴ教育の検証と方針につい」で「て」が無い。PDF は「…方針について」"},
            {"questioner": "片野晶子", "location": "4-⑤", "kind": "空白", "detail": "文字版は「９, ４５１件」と桁区切りのあとに半角の空白がある。PDF は「９,４５１件」（行の変わり目）"},
            {"questioner": "倉田博之", "location": "1-②", "kind": "字の違い・読点", "detail": "文字版は「飛騨市」、PDF は「飛驒市」（2か所）。文字版は「決算状況を踏まえ可能な範囲での積立て」、PDF は「踏まえ、可能な範囲」と読点がある"},
            {"questioner": "倉田博之", "location": "1-③", "kind": "字の違い", "detail": "文字版は「飛騨市」、PDF は「飛驒市」（1か所）"},
            {"questioner": "車戸明良", "location": "議員名", "kind": "字の有無", "detail": "文字版は「◯２２番　車　明良議員」と「戸」が全角の空白になっている。PDF・会議録は「車戸」"},
            {"questioner": "車戸明良", "location": "1-②", "kind": "字の有無", "detail": "文字版は「産品を創出しす」と「ま」が無い。PDF は「産品を創出します」"},
            {"questioner": "中筬博之", "location": "3", "kind": "字の違い", "detail": "大項目の題。文字版は「リフィル処方箋について統的酒造り」の」と、題のあとにほかの文の切れ端が付いている。PDF は「リフィル処方箋について」"},
            {"questioner": "片野晶子", "location": "2", "kind": "字の違い", "detail": "大項目の題。文字版は「ＩＣＴ教育の検証と方針につい」で終わり「て」が無い。PDF は「…方針について」"},
        ],
    },
    "06": {
        "year": 2026,  # 令和8年
        "raw_txt": "ippan2606-02.raw.txt",
        "pdf": "ippan2606-02.pdf",
        "out_json": "reiwa8-06-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/023/277/ippan2606-02.pdf",
        "session_slug": "reiwa8-06-teireikai",
        "title": "令和８年第４回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^(\d+)$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_062300sr.txt",
        "attendance_txt": "kaigiroku/2026-06-01_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2026-06-08_dai2gou.txt",
            "kaigiroku/2026-06-11_dai3gou.txt",
            "kaigiroku/2026-06-12_dai4gou.txt",
        ],
        "drafted_on": "2026-12-03",
        "ruby_fixes": [],
        # 文字版の段落の改行（PDF も段落の頭を下げているが、JSON は行の折り返しをつなぐので持たない）は、9月と同じく記さない
        "notice_text_differences": [
            {"questioner": "丸山純平", "location": "3-①", "kind": "字の違い", "detail": "文字版は「生かした」、PDF は「活かした」"},
            {"questioner": "山腰恵一", "location": "2-③", "kind": "字の違い", "detail": "文字版は「合わせた」、PDF は「あわせた」"},
            {"questioner": "西本泰輝", "location": "1-④", "kind": "桁区切り", "detail": "文字版は桁区切りが半角の「,」、PDF は全角の「，」（1か所）"},
            {"questioner": "西本泰輝", "location": "2-②", "kind": "桁区切り", "detail": "文字版は桁区切りが半角の「,」、PDF は全角の「，」（6か所）"},
            {"questioner": "片野晶子", "location": "3-②", "kind": "字の違い", "detail": "文字版は「位置づけ」、PDF は「位置付け」"},
            {"questioner": "倉田博之", "location": "1-①", "kind": "字の違い・英字・桁区切り", "detail": "文字版は「人生の中で」、PDF は「人生のなかで」。文字版は「リチェ.ｎｅｔ」と英字が全角、PDF は「リチェ.net」と半角。文字版は桁区切りが半角の「,」（1か所）"},
            {"questioner": "倉田博之", "location": "1-②", "kind": "字の違い", "detail": "文字版は「その上で」「今さら」、PDF は「そのうえで」「今更」"},
            {"questioner": "車戸明良", "location": "1-③", "kind": "字の違い", "detail": "文字版は「必要なとき」、PDF は「必要な時」"},
            {"questioner": "車戸明良", "location": "2-④", "kind": "字の違い", "detail": "文字版は「１つの」、PDF は「一つの」"},
            {"questioner": "車戸明良", "location": "3-③", "kind": "字の違い", "detail": "文字版は「根差した」、PDF は「根ざした」"},
            {"questioner": "車戸明良", "location": "3-④", "kind": "単位・桁区切り", "detail": "文字版は「メートル」、PDF は「ｍ」（2か所）。文字版は桁区切りが半角の「,」（2か所）"},
        ],
    },
    "09": {
        "year": 2026,  # 令和8年
        "raw_txt": "ippann2609.raw.txt",
        "pdf": "ippann2609.pdf",
        "out_json": "reiwa8-09-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/023/764/ippann2609.pdf",
        "session_slug": "reiwa8-09-teireikai",
        "title": "令和８年第５回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_100200sr.txt",
        "drafted_on": "2026-12-02",
        "ruby_fixes": [
            {"questioner": "中村匠郎", "location": "2-②", "base": "錺", "reading": "かざり", "extracted": "かざり錺 、", "fixed": "錺、"},
            {"questioner": "松山篤夫", "location": "4-②", "base": "虎斑", "reading": "とらふ", "extracted": "とら虎ふ斑の", "fixed": "虎斑の"},
            {"questioner": "松山篤夫", "location": "4-②", "base": "斑", "reading": "まだら", "extracted": "まだら斑 が", "fixed": "斑が"},
            {"questioner": "伊東寿充", "location": "1-④", "base": "稠密", "reading": "ちゅうみつ", "extracted": "ちゅうみつ稠密 度", "fixed": "稠密度"},
        ],
        "notice_text_differences": [
            {"questioner": "中村匠郎", "location": "2-②", "kind": "ふりがな", "detail": "文字版は「錺(かざり)」と読みを括弧で入れている"},
            {"questioner": "松山篤夫", "location": "4-②", "kind": "ふりがな", "detail": "文字版は「虎(とら)斑(ふ)」「斑(まだら)」と読みを括弧で入れている"},
            {"questioner": "伊東寿充", "location": "1-④", "kind": "ふりがな", "detail": "文字版は「稠密(ちゅうみつ)」と読みを括弧で入れている"},
            {"questioner": "片野晶子", "location": "2-①", "kind": "小数点", "detail": "文字版は小数点が半角の「.」（3か所）"},
            {"questioner": "松山篤夫", "location": "4-②", "kind": "小数点", "detail": "文字版は「０.７２」と小数点が半角の「.」"},
            {"questioner": "倉田博之", "location": "1-②", "kind": "字の違い", "detail": "文字版は「夏季」、PDF は「夏期」（2か所）"},
            {"questioner": "倉田博之", "location": "3-①", "kind": "字の違い・空白", "detail": "文字版は「取組」、PDF は「取組み」。PDF は「中部広域圏 空港要覧」と空白があり、文字版には無い"},
            {"questioner": "松山篤夫", "location": "3-①", "kind": "空白", "detail": "PDF は「持つ 「義景竜」」と空白があり、文字版には無い"},
        ],
    },
    "12": {
        "year": 2026,  # 令和8年
        "raw_txt": "ippan2612-2.raw.txt",
        "pdf": "ippan2612-2.pdf",
        "out_json": "reiwa8-12-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/023/944/ippan2612-2.pdf",
        "session_slug": "reiwa8-12-teireikai",
        "title": "令和８年第６回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^(\d+)$"),
        "tsuukoku_txt": None,
        "drafted_on": "2026-12-03",
        "ruby_fixes": [
            {"questioner": "倉田博之", "location": "1-②", "base": "一尋", "reading": "ひとひろ", "extracted": "にひと一ひろ尋深", "fixed": "に一尋深"},
            {"questioner": "倉田博之", "location": "2-①", "base": "逗留", "reading": "とうりゅう", "extracted": "にとうりゅう逗留 し", "fixed": "に逗留し"},
            {"questioner": "倉田博之", "location": "2-①", "base": "生", "reading": "なま", "extracted": "るなま生学", "fixed": "る生学"},
        ],
        "notice_text_differences": None,
    },
    "r7-03": {
        "year": 2025,  # 令和7年
        "raw_txt": "ippan2503.raw.txt",
        "pdf": "ippan2503.pdf",
        "out_json": "reiwa7-03-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/021/439/ippan2503.pdf",
        "session_slug": "reiwa7-03-teireikai",
        "title": "令和７年第２回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^(\d+)$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_032100sr.txt",
        "attendance_txt": "kaigiroku/2025-02-26_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2025-03-05_dai2gou.txt",
            "kaigiroku/2025-03-06_dai3gou.txt",
            "kaigiroku/2025-03-07_dai4gou.txt",
        ],
        "drafted_on": "2026-12-10",
        "ruby_fixes": [
            {"questioner": "西田稔", "location": "2-⑤", "base": "橘曙覧", "reading": "たちばなあけみ", "extracted": "であるたちばな橘あけ曙み覧の", "fixed": "である橘曙覧の"},
        ],
        # 文字版の段落の改行（倉田博之ほか）は、令和8年と同じく記さない
        "notice_text_differences": [
            {"questioner": "西田稔", "location": "2-⑤", "kind": "ふりがな", "detail": "文字版は「橘曙覧(たちばなあけみ)」と読みを括弧で入れている"},
        ],
    },
    "r7-06": {
        "year": 2025,  # 令和7年
        "raw_txt": "isshitu2506.raw.txt",
        "pdf": "isshitu2506.pdf",
        "out_json": "reiwa7-06-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/021/717/isshitu2506.pdf",
        "session_slug": "reiwa7-06-teireikai",
        "title": "令和７年第４回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_062000sr.txt",
        "attendance_txt": "kaigiroku/2025-06-02_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2025-06-09_dai2gou.txt",
            "kaigiroku/2025-06-10_dai3gou.txt",
            "kaigiroku/2025-06-11_dai4gou.txt",
        ],
        "drafted_on": "2026-12-12",
        "ruby_fixes": [],
        # PDF から取り出した文字では「ＤＭＯ」「ＤＭＣ」の Ｄ・Ｍ が、ローマ数字の字（Ⅾ U+216E・Ⅿ U+216F）になる。
        # 文言は PDF のとおりにする決まりなので、そのままにして、違いとして記す
        "notice_text_differences": [
            {"questioner": "松山篤夫", "location": "2-⑥", "kind": "桁区切り", "detail": "文字版は桁区切りが半角の「,」、PDF は全角の「，」（1か所）"},
            {"questioner": "車戸明良", "location": "1（大項目の題）・1-①・1-③", "kind": "空白", "detail": "文字版は「Ｂｉｇ　Ｂｒｉｄｇｅ」と全角の空白、PDF から取り出した文字は半角の空白（4か所）"},
            {"questioner": "車戸明良", "location": "1-①・2-①〜⑥", "kind": "字の違い", "detail": "文字版は「ＤＭＯ」「ＤＭＣ」と全角の英字、PDF から取り出した文字は「ⅮⅯＯ」「ＤⅯＣ」で、Ｄ・Ｍ の一部がローマ数字の字（Ⅾ・Ⅿ）になる（ⅮⅯＯ 10か所、ＤⅯＣ 3か所）"},
            {"questioner": "西本泰輝", "location": "1-②", "kind": "小数点", "detail": "文字版は小数点が半角の「.」、PDF は全角の「．」（4か所）"},
            {"questioner": "丸山純平", "location": "2-①", "kind": "空白", "detail": "文字版は「第九次総合計画　実施計画」と全角の空白、PDF から取り出した文字は半角の空白"},
            {"questioner": "倉田博之", "location": "1-①", "kind": "空白", "detail": "文字版は「①契約の目的　②契約の方法」のように全角の空白、PDF から取り出した文字は半角の空白（3か所）"},
            {"questioner": "倉田博之", "location": "1-②", "kind": "桁区切り・小数点", "detail": "文字版は「２３,９１１.４８㎡」と半角の「,」「.」、PDF は全角の「，」「．」"},
            {"questioner": "倉田博之", "location": "1-③", "kind": "空白", "detail": "PDF は「べきものだ。 工事未完了」と句点のあとに空白があり、文字版には無い"},
        ],
    },
    "r7-09": {
        "year": 2025,  # 令和7年
        "raw_txt": "ippan0709.raw.txt",
        "pdf": "ippan0709.pdf",
        "out_json": "reiwa7-09-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/022/425/ippan0709.pdf",
        "session_slug": "reiwa7-09-teireikai",
        "title": "令和７年第５回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_092500sr.txt",
        "attendance_txt": "kaigiroku/2025-09-01_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2025-09-08_dai2gou.txt",
            "kaigiroku/2025-09-09_dai3gou.txt",
            "kaigiroku/2025-09-10_dai4gou.txt",
        ],
        "drafted_on": "2026-12-12",
        "ruby_fixes": [],
        # 順序表の会派名「未 来」の空白は、令和7年3月と同じく外す（松山篤夫）
        "notice_text_differences": [
            {"questioner": "榎隆司", "location": "2（大項目の題）", "kind": "字の違い", "detail": "文字版は「飛騨民俗村」、PDF は「飛驒民俗村」（驒）"},
            {"questioner": "益田大輔", "location": "1-⑤", "kind": "中黒", "detail": "文字版は全角の「・」（医療・介護）、PDF は半角の「･」"},
            {"questioner": "倉田博之", "location": "2-②", "kind": "空白", "detail": "PDF は「② 広島市長は」と番号のあとに半角の空白があり、文字版には無い"},
            {"questioner": "榎隆司", "location": "2", "kind": "字の違い", "detail": "大項目の題。PDF は「飛驒民俗村」、文字版は「飛騨民俗村」"},
        ],
    },
    "r7-12": {
        "year": 2025,  # 令和7年
        "raw_txt": "isshitsu2512.raw.txt",
        "pdf": "isshitsu2512.pdf",
        "out_json": "reiwa7-12-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/022/732/isshitsu2512.pdf",
        "session_slug": "reiwa7-12-teireikai",
        "title": "令和７年第６回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_121900sr.txt",
        "attendance_txt": "kaigiroku/2025-12-01_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2025-12-08_dai2gou.txt",
            "kaigiroku/2025-12-09_dai3gou.txt",
            "kaigiroku/2025-12-10_dai4gou.txt",
        ],
        "drafted_on": "2026-12-13",
        "ruby_fixes": [],
        # 順序表の会派名「未 来」の空白は、令和7年3月・9月と同じく外す（松山篤夫・車戸明良）
        # 倉田博之 1-①〜⑧ は、小項目の題の行のあとに、1行あけて本文の段落が続く形（PDF）。
        # 決まりどおり行をつなぐだけにした（「着工の遅れについて通常、…」。字は足さない）
        "notice_text_differences": [
            {"questioner": "松山篤夫", "location": "1-③", "kind": "かぎかっこ", "detail": "文字版は「インボイス制度（適格請求書等保存方式）」は、PDF は閉じのかぎかっこが無く「…保存方式）は、」"},
            {"questioner": "戸田柳平", "location": "2-①", "kind": "空白", "detail": "PDF は「５２．７％ が」と％のあとに半角の空白があり、文字版には無い"},
            {"questioner": "西本泰輝", "location": "1-④", "kind": "空白", "detail": "PDF は「国際観光都市 飛騨高山」と半角の空白があり、文字版には無い"},
            {"questioner": "倉田博之", "location": "1-①〜⑧", "kind": "段落", "detail": "どれも小項目の題（「着工の遅れについて」など）のあとに本文が続く。文字版は題と本文を改行で分け、本文の頭に全角の空白がある。PDF は題の行のあとに1行あけて本文"},
        ],
    },
    "r6-03": {
        "year": 2024,  # 令和6年
        "raw_txt": "202403ippannsitumon.raw.txt",
        "pdf": "202403ippannsitumon.pdf",
        "out_json": "reiwa6-03-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/019/108/202403ippannsitumon.pdf",
        "session_slug": "reiwa6-03-teireikai",
        "title": "令和６年第１回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_032600sr.txt",
        "attendance_txt": "kaigiroku/2024-03-01_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2024-03-08_dai2gou.txt",
            "kaigiroku/2024-03-11_dai3gou.txt",
            "kaigiroku/2024-03-12_dai4gou.txt",
        ],
        "drafted_on": "2026-12-17",
        "ruby_fixes": [],
        # 通告の PDF と文字版（tsuukoku_032600sr.txt）の違い。数と順は同じ。文言は PDF のとおり
        "notice_text_differences": [
            {"questioner": "倉田博之", "location": "3-④", "kind": "全角・半角", "detail": "PDF「４１．」→文字版「４１.」、PDF「３９．」→文字版「３９.」、PDF「６２．」→文字版「６２.」、PDF「２７．」→文字版「２７.」"},
            {"questioner": "倉田博之", "location": "3-⑤", "kind": "全角・半角", "detail": "PDF「約２，」→文字版「約２,」、PDF「約１，」→文字版「約１,」、PDF「４０，」→文字版「４０,」"},
        ],
    },
    "r6-06": {
        "year": 2024,  # 令和6年
        "raw_txt": "202406ippan.raw.txt",
        "pdf": "202406ippan.pdf",
        "out_json": "reiwa6-06-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/019/805/202406ippan.pdf",
        "session_slug": "reiwa6-06-teireikai",
        "title": "令和６年第３回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        # 通告書の文字版は、令和7年6月の tsuukoku_062000sr.txt と分けるため _r6 を付けた名前
        "tsuukoku_txt": "kaigiroku/tsuukoku_062000sr_r6.txt",
        "attendance_txt": "kaigiroku/2024-05-30_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2024-06-06_dai2gou.txt",
            "kaigiroku/2024-06-07_dai3gou.txt",
            "kaigiroku/2024-06-10_dai4gou.txt",
        ],
        "drafted_on": "2026-12-17",
        "ruby_fixes": [
            {"questioner": "松山篤夫", "location": "1-②", "base": "榑", "reading": "くれ", "extracted": "ではくれ榑葺", "fixed": "では榑葺"},
            {"questioner": "松山篤夫", "location": "1-②", "base": "榑", "reading": "くれ", "extracted": "陣屋くれ榑へぎ", "fixed": "陣屋榑へぎ"},
            {"questioner": "松山篤夫", "location": "1-②", "base": "榑", "reading": "くれ", "extracted": "きたくれ榑板", "fixed": "きた榑板"},
            {"questioner": "松山篤夫", "location": "1-②", "base": "榑", "reading": "くれ", "extracted": "「くれ榑へぎ」", "fixed": "「榑へぎ」"},
            {"questioner": "松山篤夫", "location": "1-③", "base": "榑", "reading": "くれ", "extracted": "「くれ榑葺き」", "fixed": "「榑葺き」"},
        ],
        # 順序表の会派は通告のまま（片野晶子・小井戸真人「無会派」、岩垣和彦・倉田博之「創政・改革クラブ」）
        # 通告の PDF と文字版（tsuukoku_062000sr_r6.txt）の違い。数と順は同じ。文言は PDF のとおり
        "notice_text_differences": [
            {"questioner": "戸田柳平", "location": "1-①", "kind": "全角・半角", "detail": "PDF「１８，」→文字版「１８,」、PDF「６３，」→文字版「６３,」、PDF「４２，」→文字版「４２,」、PDF「に１，」→文字版「に１,」、PDF「００，」→文字版「００,」"},
            {"questioner": "戸田柳平", "location": "2-③", "kind": "空白", "detail": "文字版は「での」のあとに「（全角の空白）」がある"},
            {"questioner": "石原正裕", "location": "1-②", "kind": "全角・半角", "detail": "PDF「に２，」→文字版「に２,」"},
            {"questioner": "西本泰輝", "location": "1-①", "kind": "空白", "detail": "PDF「計画（半角の空白）」の「（半角の空白）」が文字版に無い"},
            {"questioner": "西本泰輝", "location": "1-②", "kind": "全角・半角", "detail": "PDF「７４．」→文字版「７４.」、PDF「５８．」→文字版「５８.」、PDF「１３．」→文字版「１３.」"},
            {"questioner": "西本泰輝", "location": "1-④", "kind": "全角・半角", "detail": "PDF「は１，」→文字版「は１,」、PDF「の２．」→文字版「の２.」"},
            {"questioner": "西本泰輝", "location": "1-⑦", "kind": "全角・半角", "detail": "PDF「で６，」→文字版「で６,」、PDF「で６，」→文字版「で６,」、PDF「を５，」→文字版「を５,」"},
            {"questioner": "益田大輔", "location": "2-④", "kind": "字の違い", "detail": "PDF「Ｈ（Social（半角の空白）Determinants（半角の空白）of（半角の空白）Health（半角の空白）」→文字版「Ｈ（Ｓｏｃｉａｌ（全角の空白）Ｄｅｔｅｒｍｉｎａｎｔｓ（全角の空白）ｏｆ（全角の空白）Ｈｅａｌｔｈ」"},
            {"questioner": "益田大輔", "location": "3-②", "kind": "全角・半角", "detail": "PDF「が５．」→文字版「が５.」、PDF「ら６．」→文字版「ら６.」"},
            {"questioner": "益田大輔", "location": "3-③", "kind": "全角・半角", "detail": "PDF「が５．」→文字版「が５.」、PDF「４２．」→文字版「４２.」、PDF「が７．」→文字版「が７.」、PDF「が４．」→文字版「が４.」"},
            {"questioner": "倉田博之", "location": "1-①", "kind": "全角・半角", "detail": "PDF「額３，」→文字版「額３,」"},
            {"questioner": "倉田博之", "location": "2-②", "kind": "字の有無", "detail": "PDF「を行な」の「な」が文字版に無い"},
            {"questioner": "松山篤夫", "location": "1-②", "kind": "ふりがな", "detail": "文字版は「は榑」のあとに「(くれ)」がある、文字版は「屋榑」のあとに「(くれ)」がある、文字版は「た榑」のあとに「(くれ)」がある、文字版は「「榑」のあとに「(くれ)」がある"},
            {"questioner": "松山篤夫", "location": "1-③", "kind": "ふりがな", "detail": "文字版は「「榑」のあとに「(くれ)」がある"},
            {"questioner": "車戸明良", "location": "3-①", "kind": "全角・半角", "detail": "PDF「費１，」→文字版「費１,」"},
        ],
    },
    "r6-09": {
        "year": 2024,  # 令和6年
        "raw_txt": "202409ippan.raw.txt",
        "pdf": "202409ippan.pdf",
        "out_json": "reiwa6-09-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/020/441/202409ippan.pdf",
        "session_slug": "reiwa6-09-teireikai",
        "title": "令和６年第４回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_092600sr.txt",
        "attendance_txt": "kaigiroku/2024-09-02_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2024-09-09_dai2gou.txt",
            "kaigiroku/2024-09-10_dai3gou.txt",
            "kaigiroku/2024-09-11_dai4gou.txt",
        ],
        "drafted_on": "2026-12-16",
        "ruby_fixes": [
            {"questioner": "上嶋希代子", "location": "3-②", "base": "齟齬", "reading": "そご", "extracted": "「そご齟齬」", "fixed": "「齟齬」"},
            {"questioner": "松山篤夫", "location": "2-②", "base": "富富富", "reading": "ふふふ", "extracted": "「ふ富ふ富ふ富」", "fixed": "「富富富」"},
            {"questioner": "中村匠郎", "location": "2-①", "base": "×", "reading": "かける", "extracted": "産業かける×", "fixed": "産業×"},
        ],
        # 順序表の会派は通告のまま（片野晶子・小井戸真人「無会派」、岩垣和彦・倉田博之「創政・改革クラブ」）
        # 通告の PDF と文字版（tsuukoku_092600sr.txt）の違い。数と順は同じ。文言は PDF のとおり
        "notice_text_differences": [
            {"questioner": "丸山純平", "location": "2", "kind": "全角・半角", "detail": "大項目の題。PDF「定のＣｏ－Ｉｎｎｏｖａｔｉｏｎ」→文字版「定のCo-Innovation」、PDF「ｎ Ｕｎｉｖｅｒｓｉｔｙ」→文字版「ｎ University」"},
            {"questioner": "丸山純平", "location": "2-①", "kind": "全角・半角", "detail": "PDF「Ｃｏ－Ｉｎｎｏｖａｔｉｏｎ」→文字版「Co-Innovation」、PDF「ｎ Ｕｎｉｖｅｒｓｉｔｙ」→文字版「ｎ University」"},
            {"questioner": "丸山純平", "location": "2-②", "kind": "全角・半角", "detail": "PDF「Ｃｏ－Ｉｎｎｏｖａｔｉｏｎ」→文字版「Co-Innovation」、PDF「ｎ Ｕｎｉｖｅｒｓｉｔｙ」→文字版「ｎ University」"},
            {"questioner": "丸山純平", "location": "2-③", "kind": "全角・半角", "detail": "PDF「Ｃｏ－Ｉｎｎｏｖａｔｉｏｎ」→文字版「Co-Innovation」、PDF「ｎ Ｕｎｉｖｅｒｓｉｔｙ」→文字版「ｎ University」"},
            {"questioner": "益田大輔", "location": "1-①", "kind": "空白", "detail": "PDF「女性（半角の空白）」→文字版「女性（全角の空白）」"},
            {"questioner": "岩垣和彦", "location": "2-④", "kind": "字の違い", "detail": "PDF「こりう」→文字版「こり得」"},
            {"questioner": "倉田博之", "location": "1-③", "kind": "字の違い", "detail": "PDF「にも関」→文字版「にもかか」"},
            {"questioner": "倉田博之", "location": "1-④", "kind": "空白・字の違い", "detail": "PDF「疑い（半角の空白）」の「（半角の空白）」が文字版に無い、PDF「合の良」→文字版「合のよ」"},
            {"questioner": "倉田博之", "location": "1-⑤", "kind": "字の有無", "detail": "PDF「の引き」の「き」が文字版に無い"},
            {"questioner": "倉田博之", "location": "1-⑥", "kind": "字の違い", "detail": "PDF「れい事」→文字版「れいごと」、PDF「結果良」→文字版「結果よ」、PDF「全て良」→文字版「全てよ」"},
            {"questioner": "倉田博之", "location": "2-①", "kind": "字の有無・字の違い", "detail": "PDF「イディ」の「ィ」が文字版に無い、PDF「る、い」→文字版「る、言」"},
            {"questioner": "倉田博之", "location": "2-②", "kind": "字の有無", "detail": "PDF「の受け」の「け」が文字版に無い"},
            {"questioner": "片野晶子", "location": "1-③", "kind": "字の有無", "detail": "文字版は「また」のあとに「、」がある、PDF「た受け」の「け」が文字版に無い"},
            {"questioner": "片野晶子", "location": "3-②", "kind": "全角・半角・字の違い", "detail": "PDF「が６，」→文字版「が６,」、PDF「１１，」→文字版「１１,」、PDF「、７，」→文字版「、７,」、PDF「種にあ」→文字版「種に当」"},
            {"questioner": "片野晶子", "location": "3-⑥", "kind": "字の違い", "detail": "PDF「るにあ」→文字版「るに当」"},
            {"questioner": "小井戸真人", "location": "2-②", "kind": "字の違い", "detail": "PDF「定にあ」→文字版「定に当」"},
            {"questioner": "上嶋希代子", "location": "3-②", "kind": "ふりがな", "detail": "文字版は「齟齬」のあとに「(そご)」がある"},
            {"questioner": "松山篤夫", "location": "1-⑤", "kind": "字の違い", "detail": "PDF「子・マンガ」→文字版「子・漫画」、PDF「性はと」→文字版「性は取」"},
            {"questioner": "松山篤夫", "location": "2-②", "kind": "全角・半角・ふりがな・小数点・桁区切り", "detail": "PDF「６０．」→文字版「６０.」、PDF「１４．」→文字版「１４.」、PDF「４３．」→文字版「４３.」、文字版は「「富」のあとに「(ふ)」がある、文字版は「富富」のあとに「(ふ)」がある、文字版は「富富」のあとに「(ふ)」がある、PDF「９３・」→文字版「９３.」"},
            {"questioner": "松山篤夫", "location": "3-②", "kind": "空白・全角・半角", "detail": "PDF「の国（半角の空白）」→文字版「の国（全角の空白）」、PDF「飛騨Ａｒｔ」→文字版「飛騨Art」、PDF「ｔ Ｄｉｓｃｏｖｅｒｙ」→文字版「ｔ Discovery」"},
            {"questioner": "松山篤夫", "location": "3-⑥", "kind": "字の違い", "detail": "PDF「況をみ」→文字版「況を見」"},
            {"questioner": "中村匠郎", "location": "1-⑤", "kind": "字の違い", "detail": "PDF「し、すで」→文字版「し、既」、PDF「いる㋐」→文字版「いる（ア）」、PDF「ン、㋑」→文字版「ン、（イ）」、PDF「る、㋒」→文字版「る、（ウ）」"},
            {"questioner": "中村匠郎", "location": "1-⑥", "kind": "字の違い", "detail": "PDF「ール毎」→文字版「ールごと」"},
            {"questioner": "中村匠郎", "location": "2-①", "kind": "ふりがな", "detail": "PDF「業×（半角の空白）」→文字版「業×(かける)」"},
            {"questioner": "中村匠郎", "location": "3-①", "kind": "字の違い", "detail": "PDF「て、㋐」→文字版「て、（ア）」、PDF「ト、㋑」→文字版「ト、（イ）」、PDF「中、㋒」→文字版「中、（ウ）」"},
            {"questioner": "水野千惠子", "location": "1-①", "kind": "全角・半角", "detail": "PDF「約２，」→文字版「約２,」"},
            {"questioner": "水野千惠子", "location": "2-①", "kind": "字の違い", "detail": "PDF「生徒達」→文字版「生徒たち」"},
            {"questioner": "水野千惠子", "location": "3-③", "kind": "字の違い", "detail": "PDF「いくうえ」→文字版「いく上」"},
            {"questioner": "伊東寿充", "location": "1-②", "kind": "字の違い", "detail": "PDF「なりう」→文字版「なり得」"},
            {"questioner": "伊東寿充", "location": "1-③", "kind": "字の違い", "detail": "PDF「用の為」→文字版「用のため」"},
            {"questioner": "伊東寿充", "location": "1-④", "kind": "字の有無", "detail": "PDF「の受け」の「け」が文字版に無い"},
            {"questioner": "西田稔", "location": "1-②", "kind": "字の有無", "detail": "文字版は「ティ」のあとに「ー」がある"},
            {"questioner": "西田稔", "location": "2-②", "kind": "字の有無", "detail": "文字版は「かし」のあとに「、」がある"},
            {"questioner": "榎隆司", "location": "2-②", "kind": "字の有無", "detail": "PDF「の受け」の「け」が文字版に無い"},
            {"questioner": "榎隆司", "location": "4-①", "kind": "字の違い", "detail": "PDF「なる時」→文字版「なるとき」"},
        ],
    },
    "r6-12": {
        "year": 2024,  # 令和6年
        "raw_txt": "ippan2412-2.raw.txt",
        "pdf": "ippan2412-2.pdf",
        "out_json": "reiwa6-12-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/021/048/ippan2412-2.pdf",
        "session_slug": "reiwa6-12-teireikai",
        "title": "令和６年第５回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_122000sr.txt",
        "attendance_txt": "kaigiroku/2024-12-02_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2024-12-09_dai2gou.txt",
            "kaigiroku/2024-12-10_dai3gou.txt",
            "kaigiroku/2024-12-11_dai4gou.txt",
        ],
        "drafted_on": "2026-12-16",
        "ruby_fixes": [
            {"questioner": "倉田博之", "location": "1-①", "base": "趨勢", "reading": "すうせい", "extracted": "のすうせい趨勢の", "fixed": "の趨勢の"},
        ],
        # 順序表の会派は通告のまま（片野晶子「無会派」、倉田博之「創政・改革クラブ」）
        "notice_text_differences": [
            {"questioner": "倉田博之", "location": "1-①", "kind": "ふりがな", "detail": "文字版は「趨勢」に RUBY のタグで読み（すうせい）を付けている"},
            {"questioner": "松山篤夫", "location": "3-①", "kind": "字の違い", "detail": "文字版は「有機ふっ素化合物」、PDF は「有機フッ素化合物」"},
            {"questioner": "松山篤夫", "location": "3-②", "kind": "小数点", "detail": "文字版は小数点が半角の「.」（2か所）"},
            {"questioner": "車戸明良", "location": "2-①", "kind": "小数点・桁区切り", "detail": "文字版は「３７２万４,０００人」「１０.８％」と半角の「,」「.」"},
            {"questioner": "車戸明良", "location": "2-②", "kind": "字の違い", "detail": "文字版は「予想されるなか」、PDF は「予想される中」"},
            {"questioner": "平戸芳文", "location": "2-②", "kind": "読点", "detail": "文字版は「益々広がるなか、市として」と読点があり、PDF には無い"},
            {"questioner": "石原正裕", "location": "3", "kind": "字の違い", "detail": "大項目の題。文字版は「壁引上げ」、PDF は「壁引き上げ」"},
        ],
    },
    "r5-06": {
        "year": 2023,  # 令和5年（year を書かないと日付が違う年になる）
        "raw_txt": "202306sitsumon.raw.txt",
        "pdf": "202306sitsumon.pdf",
        "out_json": "reiwa5-06-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/018/181/202306sitsumon.pdf",
        "session_slug": "reiwa5-06-teireikai",
        "title": "令和５年第３回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_062200sr.txt",
        "attendance_txt": "kaigiroku/2023-06-01_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2023-06-08_dai2gou.txt",
            "kaigiroku/2023-06-09_dai3gou.txt",
            "kaigiroku/2023-06-12_dai4gou.txt",
        ],
        "drafted_on": "2026-12-18",
        "ruby_fixes": [
            {"questioner": "倉田博之", "location": "2-④", "base": "朧", "reading": "おぼろ", "extracted": "朧おぼろげ", "fixed": "朧げ"},
        ],
        "notice_text_differences": [
            {"questioner": "倉田博之", "location": "2-④", "kind": "読みのかっこ", "detail": "文字版は「朧(おぼろ)げ」と読みのかっこ。PDF のふりがなは ruby_fixes で外した"},
            {"questioner": "片野晶子", "location": "2-②", "kind": "小数点", "detail": "文字版は小数点が半角の「.」"},
            {"questioner": "松山篤夫", "location": "8-①", "kind": "字の違い", "detail": "PDF は「メッセ―ジ」（U+2015 の線）、文字版は「メッセージ」（長音）"},
            {"questioner": "西本泰輝", "location": "1-①", "kind": "小数点・桁区切り", "detail": "文字版は桁区切りの「,」と小数点の「.」が半角"},
            {"questioner": "西本泰輝", "location": "1-⑤", "kind": "数字・桁区切り", "detail": "PDF は「令和 3 年」と半角の数字と空白、文字版は全角の「令和３年」。文字版は桁区切りの「,」が半角（3か所）"},
            {"questioner": "西本泰輝", "location": "2-①", "kind": "空白", "detail": "丸数字のあとの空白の位置が、PDF と文字版で違う"},
        ],
    },
    "r5-09": {
        "year": 2023,  # 令和5年（year を書かないと日付が違う年になる）
        "raw_txt": "2023ippansitsumon1.raw.txt",
        "pdf": "2023ippansitsumon1.pdf",
        "out_json": "reiwa5-09-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/018/464/2023ippansitsumon1.pdf",
        "session_slug": "reiwa5-09-teireikai",
        "title": "令和５年第４回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_092600sr_r5.txt",
        "attendance_txt": "kaigiroku/2023-09-01_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2023-09-08_dai2gou.txt",
            "kaigiroku/2023-09-11_dai3gou.txt",
            "kaigiroku/2023-09-12_dai4gou.txt",
        ],
        "drafted_on": "2026-12-18",
        # 丸山純平 3 の大項目の番号は、PDF では半角の点「３.」（文字版は「３．」）。番号は外すので JSON には出ない
        "ruby_fixes": [
            {"questioner": "松山篤夫", "location": "1-③", "base": "敷衍", "reading": "ふえん", "extracted": "敷衍ふ え んして", "fixed": "敷衍して"},
            {"questioner": "松山篤夫", "location": "1-⑤", "base": "伽藍", "reading": "がらん", "extracted": "伽藍が ら ん跡", "fixed": "伽藍跡"},
            {"questioner": "松山篤夫", "location": "6", "base": "剥", "reading": "は", "extracted": "剥はぎ", "fixed": "剥ぎ"},
        ],
        # 通告の PDF と文字版（tsuukoku_092600sr_r5.txt）の違い。数と順は同じ。文言は PDF のとおり
        "notice_text_differences": [
            {"questioner": "松山篤夫", "location": "1-①", "kind": "空白", "detail": "「円空 旅して」の空白が、PDF は半角、文字版は全角"},
            {"questioner": "松山篤夫", "location": "1-③", "kind": "ふりがな", "detail": "文字版は「敷衍(ふえん)」と読みをかっこで付けている"},
            {"questioner": "松山篤夫", "location": "1-⑤", "kind": "ふりがな", "detail": "文字版は「伽藍(がらん)」と読みをかっこで付けている"},
            {"questioner": "松山篤夫", "location": "6", "kind": "ふりがな", "detail": "大項目の題。文字版は「剥(は)ぎ」と読みをかっこで付けている"},
            {"questioner": "中村匠郎", "location": "1-②", "kind": "桁区切り", "detail": "文字版は桁区切りが半角の「,」、PDF は全角の「，」（1か所）"},
            {"questioner": "平戸芳文", "location": "1-⑤", "kind": "桁区切り", "detail": "文字版は桁区切りが半角の「,」、PDF は全角の「，」（1か所）"},
            {"questioner": "平戸芳文", "location": "3", "kind": "字の違い", "detail": "大項目の題。文字版は「六厩」の「厩」が私用領域の字（U+E212。外字）で、表示では欠ける。PDF は「六厩」"},
            {"questioner": "平戸芳文", "location": "3-②", "kind": "字の違い", "detail": "文字版は「六厩」の「厩」が私用領域の字（U+E212。外字）で、表示では欠ける。PDF は「六厩」"},
            {"questioner": "西田稔", "location": "2", "kind": "かっこ", "detail": "大項目の題。PDF は「(ＰＩＳＡ…２０１８)」と半角のかっこ、文字版は全角の「（）」"},
            {"questioner": "岩垣和彦", "location": "1-②", "kind": "数字・空白・桁区切り", "detail": "PDF は「本年 7 月」「本年 8 月」と半角の数字で前後に半角の空白、文字版は全角の数字で空白なし。文字版は桁区切りが半角の「,」（1か所）"},
            {"questioner": "岩垣和彦", "location": "1-④", "kind": "数字・空白・小数点", "detail": "PDF は「 7 月時点」と半角の数字で前後に半角の空白、文字版は全角の数字で空白なし。文字版は小数点が半角の「.」（2か所）"},
        ],
    },
    "r5-12": {
        "year": 2023,  # 令和5年（year を書かないと日付が違う年になる）
        "raw_txt": "202312ippannsitumon1-1.raw.txt",
        "pdf": "202312ippannsitumon1-1.pdf",
        "out_json": "reiwa5-12-teireikai.questions.json",
        "source_url": "https://www.city.takayama.lg.jp/_res/projects/default_project/_page_/001/018/806/202312ippannsitumon1-1.pdf",
        "session_slug": "reiwa5-12-teireikai",
        "title": "令和５年第５回高山市議会定例会 一般質問",
        "footer_re": re.compile(r"^-\s*(\d+)\s*-$"),
        "tsuukoku_txt": "kaigiroku/tsuukoku_122100sr.txt",
        "attendance_txt": "kaigiroku/2023-12-01_dai1gou.txt",
        "speech_txts": [
            "kaigiroku/2023-12-08_dai2gou.txt",
            "kaigiroku/2023-12-11_dai3gou.txt",
            "kaigiroku/2023-12-12_dai4gou.txt",
        ],
        "drafted_on": "2026-12-18",
        "ruby_fixes": [
            {"questioner": "松山篤夫", "location": "3-①", "base": "笙", "reading": "しょう", "extracted": "笙しょうや", "fixed": "笙や"},
            {"questioner": "松山篤夫", "location": "3-①", "base": "篳篥", "reading": "ひちりき", "extracted": "篳篥ひちりきな", "fixed": "篳篥な"},
            {"questioner": "水野千惠子", "location": "2-①", "base": "有楽町", "reading": "うらまち", "extracted": "有楽町う ら ま ちに", "fixed": "有楽町に"},
        ],
        # 松山篤夫 4-① の文の中の「ア）〜カ）」は小項目の文のまま（「ア．」の形ではないので children にしない）
        # 通告の PDF と文字版（tsuukoku_122100sr.txt）の違い。数と順は同じ。文言は PDF のとおり
        "notice_text_differences": [
            {"questioner": "松山篤夫", "location": "3-①", "kind": "ふりがな", "detail": "文字版は「笙(しょう)」「篳篥(ひちりき)」と読みをかっこで付けている。PDF は「東儀氏は 笙や」と「笙」の前に半角の空白があり、文字版には無い"},
            {"questioner": "松山篤夫", "location": "4-①", "kind": "空白", "detail": "「イ）」〜「カ）」の前の空白が、PDF は半角、文字版は全角（5か所）"},
            {"questioner": "松山篤夫", "location": "5-①", "kind": "空白", "detail": "「ユーモア メガソーラー」の空白が、PDF は半角、文字版は全角"},
            {"questioner": "平戸芳文", "location": "1-②", "kind": "空白", "detail": "「をもち いつまでも」の空白が、PDF は半角、文字版は全角"},
            {"questioner": "水野千惠子", "location": "2-①", "kind": "ふりがな", "detail": "文字版は「有楽町(うらまち)」と読みをかっこで付けている"},
            {"questioner": "倉田博之", "location": "2-⑦", "kind": "空白", "detail": "PDF は「株式会社 結」と半角の空白があり、文字版には無い"},
        ],
    },
}

# PDF の1ページ目は順序表で、ページ先頭の番号は2ページ目から始まる。
# 順序表の「ページ」は印刷された番号なので、PDF のページ（#page=N）はそれに 1 を足したもの
PDF_PAGE_OFFSET = 1

FW = str.maketrans("０１２３４５６７８９", "0123456789")
FW_DIGITS = "０１２３４５６７８９"
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"

DATE_RE = re.compile(r"^([０-９]+)月([０-９]+)日（.）\s+")
# 会派名は空白を含むことがある（令和5年の「無 会 派」「未 来」）。ページの数字の前の空白までを会派名とする
ROW_RE = re.compile(r"^([０-９]+)．(.+?)\s*議員\s+(.+?)\s+([０-９]+)$")
HEADER_RE = re.compile(r"^【(.+?)議員】$")
TOPIC_RE = re.compile(r"^([０-９]+)．(.*)$")
# 番号のあとの点が半角の大項目（令和5年9月「３.インバウンドの対応について」）。点のすぐあとが数字なら小数なので当てない（「３.２％」）
TOPIC_HALF_RE = re.compile(r"^([０-９]+)\.(?![０-９0-9])(.*)$")
ITEM_RE = re.compile(r"^[①-⑳](.*)$")
SUB_RE = re.compile(r"^[ア-ン]．")
DECIMAL_RE = re.compile(r"^[０-９0-9]+[％%]")


def fail(msg: str) -> None:
    print(f"エラー: {msg}", file=sys.stderr)
    sys.exit(1)


def nospace(s: str) -> str:
    return re.sub(r"[ 　]", "", s)


def fw_number(n: int) -> str:
    return "".join(FW_DIGITS[int(c)] for c in str(n))


def read_seats(path: Path) -> dict[str, int]:
    """通告の文字版から、議員名 → 議席番号（全角数字を整数に）を読む。"""
    seats: dict[str, int] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = SEAT_RE.match(line)
        if m:
            seats[m.group(2)] = int(m.group(1).translate(FW))
    return seats


ATTEND_RE = re.compile(r"^　+([０-９]+)番　+(.+?)君$")
SPEECH_SEAT_RE = re.compile(r"^◆([０-９]+)番（(.+?)君）")


def read_member_list(lines: list[str], head: str) -> dict[str, int]:
    """会議録の「◯出席議員」「◯欠席議員」の一覧から、議員名 → 議席番号を読む（名前の空白は外す）。"""
    seats: dict[str, int] = {}
    starts = [i for i, l in enumerate(lines) if l.startswith(head)]
    if not starts:
        return seats
    for line in lines[starts[0] + 1 :]:
        m = ATTEND_RE.match(line)
        if not m:
            break
        seats[nospace(m.group(2))] = int(m.group(1).translate(FW))
    return seats


def read_attendance(path: Path) -> tuple[dict[str, int], set[str]]:
    """会議録 第1号の「◯出席議員」と「◯欠席議員」の一覧から、議員名 → 議席番号を読む。
    欠席した議員（令和7年3月の中村匠郎議員。2月26日は欠席で、一般質問の日は出席）も議席番号は一覧にある。
    返すのは（議員名 → 議席番号、欠席の議員名の集まり）。"""
    lines = path.read_bytes().decode("utf-8").split("\r\n")
    present = read_member_list(lines, "◯出席議員")
    if not present:
        fail(f"{path.name}: 出席議員の一覧から議席番号を読めません")
    absent = read_member_list(lines, "◯欠席議員")
    if set(present) & set(absent):
        fail(f"{path.name}: 出席と欠席の両方にいる議員: {sorted(set(present) & set(absent))}")
    return present | absent, set(absent)


def read_speech_seats(path: Path) -> dict[str, set[int]]:
    """会議録の発言の見出し（◆１５番（山腰恵一君））から、議員名 → 議席番号の集まりを読む。"""
    found: dict[str, set[int]] = {}
    for line in path.read_bytes().decode("utf-8").split("\r\n"):
        m = SPEECH_SEAT_RE.match(line)
        if m:
            found.setdefault(nospace(m.group(2)), set()).add(int(m.group(1).translate(FW)))
    return found


def read_lines(raw_txt: Path, footer_re: re.Pattern) -> list[str]:
    """取り出した文字を行に分け、空の行とページ先頭の番号を外す。

    ページ先頭の番号は、改ページ（\\f）の直後の行だけを見て外し、1 から続く番号であることを確かめる。
    それ以外の場所に番号だけの行があれば止める（本文を番号と取り違えないため）。
    """
    pages = raw_txt.read_text(encoding="utf-8").split("\f")
    lines: list[str] = []
    numbers: list[int] = []
    for pi, page in enumerate(pages):
        page_lines = [l.rstrip() for l in page.splitlines()]
        if pi > 0 and page_lines:
            m = footer_re.match(page_lines[0].strip())
            if m:
                numbers.append(int(m.group(1)))
                page_lines = page_lines[1:]
        for l in page_lines:
            if not l.strip():
                continue
            if footer_re.match(l.strip()):
                fail(f"ページ先頭でない所に番号だけの行があります: {l!r}")
            lines.append(l)
    if numbers != list(range(1, len(numbers) + 1)):
        fail(f"ページの番号が 1 から続いていません: {numbers}")
    return lines


def body_text(lines: list[str]) -> str:
    """本文（最初の議員の見出しから最後まで）を、見出しの行を除き、空白と改行を取ってつないだもの。"""
    start = next(i for i, l in enumerate(lines) if HEADER_RE.match(l.strip()))
    return re.sub(r"\s", "", "".join(l.strip() for l in lines[start:] if not HEADER_RE.match(l.strip())))


def parse_order(lines: list[str], year: int) -> list[dict]:
    """順序表（日付・順番・議員名・会派・ページ）を読む。年は会期の設定から。"""
    order_rows: list[dict] = []
    current_date: str | None = None
    for line in lines:
        s = line.strip()
        if HEADER_RE.match(s):
            break  # 本文に入った
        m = DATE_RE.match(s)
        if m:
            current_date = f"{year}-{int(m.group(1).translate(FW)):02d}-{int(m.group(2).translate(FW)):02d}"
            s = s[m.end():]
        r = ROW_RE.match(s)
        if r:
            if current_date is None:
                fail(f"日付の前に順序の行があります: {s}")
            page = int(r.group(4).translate(FW))
            order_rows.append(
                {
                    "date": current_date,
                    "order": int(r.group(1).translate(FW)),
                    "name": nospace(r.group(2)),
                    "party": nospace(r.group(3)),
                    "page": page,
                    "pdf_page": page + PDF_PAGE_OFFSET,
                }
            )
    return order_rows


def parse_bodies(lines: list[str]) -> dict[str, list[dict]]:
    """本文（議員ごとの大項目・小項目・ア イ ウ）を読む。"""
    bodies: dict[str, list[dict]] = {}
    name: str | None = None
    topic: dict | None = None
    last: str | None = None  # 続きの行をつなぐ先: "title" / "item" / "child"
    started = False
    for line in lines:
        s = line.strip()
        h = HEADER_RE.match(s)
        if h:
            started = True
            name = nospace(h.group(1))
            if name in bodies:
                fail(f"議員の見出しが重なっています: {name}")
            bodies[name] = []
            topic, last = None, None
            continue
        if not started:
            continue
        t = TOPIC_RE.match(s) or TOPIC_HALF_RE.match(s)
        # 大項目は、その議員の次の番号（１．２．…）のときだけ。折り返しの行頭が「６６．１％」のような数字のこともある（3月）。
        # 次の番号と同じ「３．２％」（令和6年9月）もあるので、「．」のあとが「数字＋％」の行は大項目にしない（小数として折り返しの続き）。
        # 題が数字で始まることはある（令和7年3月「１．１５歳以上の…」）ので、数字だけでは決めない
        if t and int(t.group(1).translate(FW)) == len(bodies[name]) + 1 and not DECIMAL_RE.match(t.group(2)):
            topic = {"title": t.group(2), "items": []}
            if t.re is TOPIC_HALF_RE:
                topic["_sep"] = "."  # 組み立て直しで元の点に戻すため。JSON に書く前に外す
            bodies[name].append(topic)
            last = "title"
            continue
        i = ITEM_RE.match(s)
        if i:
            if topic is None:
                fail(f"{name}: 大項目の前に小項目があります: {s}")
            topic["items"].append({"text": i.group(1), "children": []})
            last = "item"
            continue
        if SUB_RE.match(s):
            if topic is None or not topic["items"]:
                fail(f"{name}: 小項目の前にア・イ・ウがあります: {s}")
            topic["items"][-1]["children"].append(s)  # 番号（ア．）ごと持つ
            last = "child"
            continue
        # 折り返しの続き
        if topic is None or last is None:
            fail(f"{name}: つなぐ先の無い行があります: {s}")
        if last == "title":
            topic["title"] += s
        elif last == "item":
            topic["items"][-1]["text"] += s
        else:
            topic["items"][-1]["children"][-1] += s
    return bodies


def notice_norm(s: str) -> str:
    """文字版と比べるための形：互換の字をそろえ（NFKC。全角・半角の数字や記号が同じになる）、空白を外す"""
    return re.sub(r"\s", "", unicodedata.normalize("NFKC", s))


def read_notice_topics(path: Path) -> dict[str, list[dict]]:
    """通告の文字版（◯５番　坂下美千代議員 / １．題 / 　①小項目）から、議員ごとの大項目・小項目の文を読む。
    ふりがなのタグ（<RUBY><RB>趨勢</RB><RP>(</RP><RT>すうせい</RT>…）は、読みを外して漢字だけにする"""
    text = path.read_text(encoding="utf-8").replace("\r", "")
    text = re.sub(r"<RP>.*?</RP>|<RT>.*?</RT>", "", text, flags=re.S)
    text = re.sub(r"\s*<[^>]+>\s*", "", text)
    topics: dict[str, list[dict]] = {}
    cur = None
    for line in text.split("\n"):
        m = SEAT_RE.match(line)
        if m:
            cur = m.group(2)
            topics[cur] = []
            continue
        if cur is None or not line.strip():
            continue
        m = TOPIC_RE.match(line)
        if m and int(m.group(1).translate(FW)) == len(topics[cur]) + 1:
            topics[cur].append({"title": m.group(2), "items": []})
            continue
        m = ITEM_RE.match(line.lstrip("　 "))
        if m and topics[cur]:
            topics[cur][-1]["items"].append(m.group(1))
            continue
        if topics[cur]:
            if topics[cur][-1]["items"]:
                topics[cur][-1]["items"][-1] += line
            else:
                topics[cur][-1]["title"] += line
    return topics


def compare_notice_text(questions: list[dict], cfg: dict) -> list[str]:
    """取り出した文（ふりがなを外したあと）と通告の文字版を、小項目ごとに比べる（確かめるだけ。止めない）。
    全角・半角と空白の違いは数えない。残った違いは、ふりがなの混ざりか、文字版との字の違い。
    notice_text_differences に書いていない場所の違いは「書き留めていない」として出す"""
    notice = read_notice_topics(SOURCES_DIR / cfg["tsuukoku_txt"])
    for alias, real in cfg.get("tsuukoku_name_aliases", {}).items():
        if alias in notice:
            notice[real] = notice.pop(alias)
    listed = {(d["questioner"], d["location"]) for d in cfg["notice_text_differences"]}
    out: list[str] = []
    for q in questions:
        nt = notice.get(q["name"])
        if nt is None:
            out.append(f"{q['name']}：文字版に見つからない")
            continue
        if [len(t["items"]) for t in q["topics"]] != [len(t["items"]) for t in nt]:
            out.append(f"{q['name']}：大項目・小項目の数が文字版と違う")
            continue
        for ti, (a, b) in enumerate(zip(q["topics"], nt), 1):
            places = []
            if notice_norm(a["title"]) != notice_norm(b["title"]):
                places.append((str(ti), a["title"], b["title"]))
            for ii, (x, y) in enumerate(zip(a["items"], b["items"])):
                xt = x["text"] + "".join(x["children"])
                if notice_norm(xt) != notice_norm(y):
                    places.append((f"{ti}-{CIRCLED[ii]}", xt, y))
            for loc, x, y in places:
                mark = "" if any(n == q["name"] and (l == loc or l.startswith(loc.split("-")[0] + "-") and "〜" in l) for n, l in listed) else "（書き留めていない）"
                xs, ys = notice_norm(x), notice_norm(y)
                k = next((i for i in range(min(len(xs), len(ys))) if xs[i] != ys[i]), min(len(xs), len(ys)))
                out.append(f"{q['name']} {loc}{mark}：PDF「{xs[max(0, k - 6):k + 10]}」 / 文字版「{ys[max(0, k - 6):k + 10]}」")
    return out


def build(key: str) -> None:
    cfg = SESSIONS[key]
    raw_txt = SOURCES_DIR / cfg["raw_txt"]
    out_json = DATA_DIR / cfg["out_json"]
    ruby_fixes = cfg["ruby_fixes"]
    lines = read_lines(raw_txt, cfg["footer_re"])

    order_rows = parse_order(lines, cfg["year"])
    bodies = parse_bodies(lines)
    # 大項目の番号のあとの点（半角の「.」だったもの）。JSON には書かず、組み立て直しにだけ使う
    seps = {(n, ti): t.pop("_sep") for n, ts in bodies.items() for ti, t in enumerate(ts, 1) if "_sep" in t}

    # ふりがなを外す（location が「6-①」なら小項目の文、「6」なら大項目の題）
    for fix in ruby_fixes:
        topics = bodies.get(fix["questioner"])
        if topics is None:
            fail(f"ふりがな: 議員が見つかりません: {fix['questioner']}")
        ti, _, ii = fix["location"].partition("-")
        target, field = (topics[int(ti) - 1]["items"][CIRCLED.index(ii)], "text") if ii else (topics[int(ti) - 1], "title")
        if target[field].count(fix["extracted"]) != 1:
            fail(f"ふりがな: {fix['questioner']} {fix['location']} に「{fix['extracted']}」が1つだけありません")
        target[field] = target[field].replace(fix["extracted"], fix["fixed"])

    # 順序表と本文を突き合わせる
    if [r["name"] for r in order_rows] != list(bodies):
        fail(f"順序表と本文の議員の並びが違います: {[r['name'] for r in order_rows]} / {list(bodies)}")

    if cfg.get("attendance_txt"):
        # 議席番号は、会議録 第1号の出席議員の一覧から取る
        attendance, absent = read_attendance(SOURCES_DIR / cfg["attendance_txt"])
        names = [r["name"] for r in order_rows]
        missing = [n for n in names if n not in attendance]
        if missing:
            fail(f"出席議員の一覧にいない議員: {missing}")
        seats = {n: attendance[n] for n in names}
        # 通告の文字版（◯１５番　山腰恵一議員）と同じか
        tsuukoku_seats = read_seats(SOURCES_DIR / cfg["tsuukoku_txt"])
        for alias, real in cfg.get("tsuukoku_name_aliases", {}).items():
            if alias not in tsuukoku_seats or real in tsuukoku_seats:
                fail(f"文字版の名前の読み替え「{alias}」→「{real}」が当てはまりません")
            tsuukoku_seats[real] = tsuukoku_seats.pop(alias)
        if tsuukoku_seats != seats:
            fail(f"出席議員の一覧と通告の文字版で議席番号が違います: {seats} / {tsuukoku_seats}")
        # 会議録の発言の見出し（◆１５番（山腰恵一君））と同じか。質問した議員はどれかの日に見出しがあること
        speech_seats: dict[str, set[int]] = {}
        for rel in cfg["speech_txts"]:
            for who, nums in read_speech_seats(SOURCES_DIR / rel).items():
                speech_seats.setdefault(who, set()).update(nums)
        for who, nums in speech_seats.items():
            if who in attendance and nums != {attendance[who]}:
                fail(f"発言の見出しの議席番号が出席議員の一覧と違います: {who} {sorted(nums)} / {attendance[who]}")
            if who not in attendance:
                fail(f"発言の見出しの議員が出席議員の一覧にいません: {who}")
        no_speech = [n for n in names if n not in speech_seats]
        if no_speech:
            fail(f"発言の見出しが見つからない議員: {no_speech}")
        questions = [{**r, "seat": seats[r["name"]], "topics": bodies[r["name"]]} for r in order_rows]
    elif cfg["tsuukoku_txt"]:
        # 議席番号は、通告の文字版（◯１５番　山腰恵一議員）から取る
        tsuukoku_txt = SOURCES_DIR / cfg["tsuukoku_txt"]
        seats = read_seats(tsuukoku_txt)
        if sorted(seats) != sorted(r["name"] for r in order_rows):
            fail(f"文字版の議席番号と順序表の議員が合いません: {sorted(seats)}")
        questions = [{**r, "seat": seats[r["name"]], "topics": bodies[r["name"]]} for r in order_rows]
    else:
        questions = [{**r, "seat": None, "topics": bodies[r["name"]]} for r in order_rows]

    # 文字の一致の確認：外した番号とふりがなを戻して組み立て直し、PDF の文字と比べる
    rebuilt_parts = []
    for q in questions:
        for ti, t in enumerate(q["topics"], 1):
            title = t["title"]
            for fix in reversed(ruby_fixes):
                if fix["questioner"] == q["name"] and fix["location"] == str(ti):
                    if title.count(fix["fixed"]) != 1:
                        fail(f"ふりがなを戻せません: {fix['questioner']} {fix['location']}")
                    title = title.replace(fix["fixed"], fix["extracted"])
            rebuilt_parts.append(f"{fw_number(ti)}{seps.get((q['name'], ti), '．')}{title}")
            for ii, item in enumerate(t["items"]):
                text = item["text"]
                for fix in reversed(ruby_fixes):
                    if fix["questioner"] == q["name"] and fix["location"] == f"{ti}-{CIRCLED[ii]}":
                        if text.count(fix["fixed"]) != 1:
                            fail(f"ふりがなを戻せません: {fix['questioner']} {fix['location']}")
                        text = text.replace(fix["fixed"], fix["extracted"])
                rebuilt_parts.append(CIRCLED[ii] + text + "".join(item["children"]))
    rebuilt = re.sub(r"\s", "", "".join(rebuilt_parts))
    source = body_text(lines)
    if rebuilt != source:
        k = next((i for i in range(min(len(rebuilt), len(source))) if rebuilt[i] != source[i]), min(len(rebuilt), len(source)))
        fail(f"PDF の文字と一致しません（{k} 字目）: JSON側 {rebuilt[k-15:k+15]!r} / PDF側 {source[k-15:k+15]!r}")

    note = (
        f"高山市が公開している「{cfg['title']}」の通告（PDF）から、pdftotext（-raw）で取り出した文字をもとに作った。"
        "文言は一字も変えず、行の折り返し・ページ下の番号・大項目と小項目の番号（１．①）を外し、"
        "議員名の姓と名のあいだの空白を外しただけ。小項目の下の「ア．イ．ウ．」は番号ごと children に分けて持つ。"
        "本文に入り込んだふりがなを外した（_ruby_removed）。答弁・質問の方式・動画は含まない。"
        "page は順序表の印刷されたページ、pdf_page は PDF のページ（page + 1）。"
    )
    if not cfg["tsuukoku_txt"]:
        note += "議席番号（seat）は通告に無く、会議録もまだ無いため null。"

    data: dict = {
        "_note": note,
        "_ruby_removed": [
            {k: fix[k] for k in ("questioner", "location", "base", "reading")}
            | {
                "note": f"ふりがな「{fix['reading']}」"
                + ("と、そのあとの空白" if " " in fix["extracted"] else "")
                + f"を外した（取り出した文字は「{fix['extracted']}」）"
            }
            for fix in ruby_fixes
        ],
    }
    if cfg["tsuukoku_txt"]:
        data["_notice_text_differences"] = {
            "note": f"通告には PDF と文字版（takayama/sources/{cfg['tsuukoku_txt']}）がある。文言は PDF のとおりとし、文字版と違うところを次に記す。"
            + (
                f"議席番号（seat）は会議録 第1号（takayama/sources/{cfg['attendance_txt']}）の出席議員の一覧から取り、文字版の議席番号と、会議録の発言の見出し（◆○番）とも一致することを確かめた。"
                + "".join(f"{n}議員はこの日欠席で、欠席議員の一覧から取った。" for n in (r["name"] for r in order_rows) if n in absent)
                if cfg.get("attendance_txt")
                else "議席番号（seat）は文字版から取った。"
            ),
            "differences": cfg["notice_text_differences"],
        }
    data["_source_pdf"] = f"takayama/sources/{cfg['pdf']}"
    if cfg["tsuukoku_txt"]:
        data["_source_text"] = f"takayama/sources/{cfg['tsuukoku_txt']}"
    data |= {
        "_extracted_with": "pdftotext 4.06 -raw -enc UTF-8 / takayama/scripts/extract_questions_pdf.py",
        "_drafted_on": cfg["drafted_on"],
        "session_slug": cfg["session_slug"],
        "source_url": cfg["source_url"],
        "question_dates": sorted({r["date"] for r in order_rows}),
        "questions": questions,
    }
    out_json.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    n_topics = sum(len(q["topics"]) for q in questions)
    n_items = sum(len(t["items"]) for q in questions for t in q["topics"])
    n_children = sum(len(i["children"]) for q in questions for t in q["topics"] for i in t["items"])
    print(f"作りました: {out_json.relative_to(REPO_ROOT).as_posix()}")
    print(f"  議員 {len(questions)} 人 / 大項目 {n_topics} / 小項目 {n_items} / ア・イ・ウ {n_children}")
    print(f"  ふりがなを外した: {len(ruby_fixes)} 件")
    print(f"  PDF の文字と一致（番号とふりがなを戻して比較、{len(source)} 字）")
    if cfg["tsuukoku_txt"]:
        diffs = compare_notice_text(questions, cfg)
        print(f"  通告の文字版と比べた（全角・半角と空白は数えない）: 違う所 {len(diffs)}")
        for d in diffs:
            print(f"    {d}")


def main() -> None:
    keys = sys.argv[1:] or list(SESSIONS)
    for key in keys:
        if key not in SESSIONS:
            fail(f"会期の指定は {', '.join(SESSIONS)} のどれか: {key}")
        build(key)


if __name__ == "__main__":
    main()
