-- ============================================================
-- 高山市版: 委員会の審査の数と、委員会の順
-- ============================================================
-- 委員会の一覧（/sessions/<slug>/committee-reviews）と議案のカードの札は、
-- review（jsonb）を引かずに、この列だけを読む。
-- 数は convert_sessions.py が review から数えて入れ、verify_seed.py が数え直して確かめる。

ALTER TABLE public.bill_committee_reviews
  -- やり取り（委員の問いと、それへの答弁の組）の数
  ADD COLUMN exchange_count integer NOT NULL DEFAULT 0,
  -- 論点の数
  ADD COLUMN point_count integer NOT NULL DEFAULT 0,
  -- 質疑が0の論点（「質疑は記録に見当たらない」）の数
  ADD COLUMN no_question_point_count integer NOT NULL DEFAULT 0,
  -- untouched（「はい・いいえでは答えていない」）があるやり取りの数
  ADD COLUMN untouched_count integer NOT NULL DEFAULT 0,
  -- 委員会の順（総務環境 1、福祉文教 2、産業建設 3、予算決算特別 4、ほか 9）
  ADD COLUMN committee_order integer NOT NULL DEFAULT 9;
