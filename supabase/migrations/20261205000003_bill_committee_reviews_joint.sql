-- ============================================================
-- 高山市版: 委員会の審査の一括審査と、委員間討議の発言の数
-- ============================================================
-- 行は議案ごとに1つのまま。一括審査のまとまり（議第17号・議第18号など）は、
-- 同じ review と同じ数を、まとまりのそれぞれの議案の行に入れる。
-- review（jsonb）は {joint_bills, honkaigi_shitsugi, ronten_sources[], discussion{held, quotes[], statements[], closing},
-- results[], points[], other（論点が無い議案は持たない）, exchanges[]} の形になる（convert_sessions.py）。

ALTER TABLE public.bill_committee_reviews
  -- 一括審査のまとまりの鍵（議案番号を「・」でつないだもの）。1件だけの議案は null
  ADD COLUMN joint_key text,
  -- 委員間討議の発言の数（討議が無い議案は 0）
  ADD COLUMN discussion_statement_count integer NOT NULL DEFAULT 0;

CREATE INDEX bill_committee_reviews_joint_key_idx
  ON public.bill_committee_reviews USING btree (joint_key);
