-- 高山市版：公開側（web）を匿名の鍵（anon）で読むための、読むだけの決まり。
--
-- これまで public の表はすべて RLS 有効・決まり0で、web は service role（RLS を通り越す鍵）で読んでいた。
-- ここで、いま動いている機能が読む表にだけ「読むだけ」の決まりを作り、web を anon の鍵で動かせるようにする。
-- 書き込みの決まりは作らない。決まりを作らない表（プレビューの札、インタビュー、リアクション、有識者登録、
-- チャット、AI の設定、分析、記者会見、委員会議事録、委員会など）は、anon・authenticated では読めないまま。
-- admin（管理画面）と seed は service role のままなので、この決まりの影響を受けない。

-- 0. anon・authenticated から、public の表への書き込みの権限を外す（決まりが無くても、念のため）
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA public FROM anon, authenticated;

-- 1. 会期・タグ・会派（全部）
CREATE POLICY public_read ON public.council_sessions FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY public_read ON public.tags FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY public_read ON public.factions FOR SELECT TO anon, authenticated USING (true);

-- 2. 議案（公開と近日公開。テンプレートの作りのまま）
CREATE POLICY public_read ON public.bills FOR SELECT TO anon, authenticated
  USING (publish_status IN ('published', 'coming_soon'));

-- 3. 議案にぶら下がる表（親の議案が読めるものだけ）
CREATE POLICY public_read ON public.bill_contents FOR SELECT TO anon, authenticated
  USING (EXISTS (
    SELECT 1 FROM public.bills b
    WHERE b.id = bill_contents.bill_id
      AND b.publish_status IN ('published', 'coming_soon')
  ));
CREATE POLICY public_read ON public.bills_tags FOR SELECT TO anon, authenticated
  USING (EXISTS (
    SELECT 1 FROM public.bills b
    WHERE b.id = bills_tags.bill_id
      AND b.publish_status IN ('published', 'coming_soon')
  ));
CREATE POLICY public_read ON public.faction_stances FOR SELECT TO anon, authenticated
  USING (EXISTS (
    SELECT 1 FROM public.bills b
    WHERE b.id = faction_stances.bill_id
      AND b.publish_status IN ('published', 'coming_soon')
  ));

-- 委員会の審査は、親の議案が公開（published）のものだけ
CREATE POLICY public_read ON public.bill_committee_reviews FOR SELECT TO anon, authenticated
  USING (EXISTS (
    SELECT 1 FROM public.bills b
    WHERE b.id = bill_committee_reviews.bill_id
      AND b.publish_status = 'published'
  ));

-- 4. 一般質問（公開だけ。原文の2つの列 raw_text・answer_raw_text は、列ごと読ませない）
CREATE POLICY public_read ON public.general_questions FOR SELECT TO anon, authenticated
  USING (publish_status = 'published');
REVOKE SELECT ON public.general_questions FROM anon, authenticated;
GRANT SELECT (
  id, council_session_id, question_type, questioner_name, questioner_party,
  questioner_number, session_day, question_order, summary, topics,
  source_url, publish_status, created_at, updated_at, question_date, search_text
) ON public.general_questions TO anon, authenticated;

-- 5. ほかの表には決まりを作らない（anon・authenticated では読めないまま）
