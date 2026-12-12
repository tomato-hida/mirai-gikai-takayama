-- ============================================================
-- 高山市版: 一般質問の検索だけに使う文（search_text）
-- ============================================================
-- 答弁の原文（answer_raw_text。答弁した職員の氏名を含む）は DB に入れないことにした（2026-12-09）。
-- 列 answer_raw_text は残し、中身は入れない（null）。
-- 代わりに、検索だけに使う文を、委員会の審査（bill_committee_reviews.search_text）と同じ形で持つ。
-- 中身は convert_sessions.py が作る：議員名・大項目の題名・通告の小項目の文・答弁の要約を改行でつないだもの。
-- 会議録の原文と、答弁した人の氏名は入れない。verify_seed.py が組み立て直して確かめる。
-- 画面には出さない（取る列に入れない）。

ALTER TABLE public.general_questions
  ADD COLUMN search_text text NOT NULL DEFAULT '';
