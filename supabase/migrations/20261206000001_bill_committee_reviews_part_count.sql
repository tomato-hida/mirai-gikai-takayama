-- ============================================================
-- 高山市版: 委員会の審査の区切りの数
-- ============================================================
-- 予算決算特別委員会の当初予算（3月の議第28号）は、委員長が述べた審査の方法のとおり、款ごとに区切って質疑が行われた。
-- その議案の review（jsonb）は、ほかの議案の形に、method（審査の方法の委員長の言葉）と
-- parts[]（{no, label, date, explainers[], exchange_count, questioners[]}）を足し、
-- exchanges[] のやり取りに part（区切りの no）と part_no（区切りの中の番号）を持つ（no は議案を通した番号）。
-- 委員会の一覧は review を引かずに列だけを読むので、区切りの数を列に持つ（区切りが無い議案は 0）。

ALTER TABLE public.bill_committee_reviews
  ADD COLUMN part_count integer NOT NULL DEFAULT 0;
