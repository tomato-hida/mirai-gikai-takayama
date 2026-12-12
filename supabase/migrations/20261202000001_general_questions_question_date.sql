-- ============================================================
-- 高山市版: 一般質問に、質問した日（日付）を持たせる
-- ============================================================
-- 答弁の要約の「今月」「昨年」「本年」が、いつを基準にした言葉かが分かるように、
-- 詳細ページと会期の画面のカードに質問の日付を出す。値は通告（questions.json）の date。
-- 無ければ null（これまでのデータはそのまま）。

ALTER TABLE public.general_questions
  ADD COLUMN question_date date;

COMMENT ON COLUMN public.general_questions.question_date IS
  '質問した日（高山市版）。会期の何日目か（session_day）とは別に、暦の日付で持つ';
