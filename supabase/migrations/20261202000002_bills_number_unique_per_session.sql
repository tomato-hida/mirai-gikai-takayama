-- ============================================================
-- 高山市版: 議案番号の一意を「会期と番号の組」にする
-- ============================================================
-- 高山市の議案番号は暦年ごとに1から振り直すため、年をまたぐと同じ番号
-- （例: 令和7年と令和8年の「認第１号」）が出る。DB 全体での一意をやめ、
-- 会期（council_session_id）と議案番号の組で一意にする。
-- 空文字（未設定）を除く条件は、もとのインデックスと同じ。

DROP INDEX IF EXISTS public.bills_bill_number_unique;

CREATE UNIQUE INDEX bills_session_bill_number_unique
  ON public.bills USING btree (council_session_id, bill_number)
  WHERE (bill_number <> ''::text);
