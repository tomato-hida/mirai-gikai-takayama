-- ============================================================
-- 高山市版: 議案ごとの委員会の審査（論点と、質疑・答弁の要約）
-- ============================================================
-- 議案の詳細ページの「委員会の審査」の欄に出す。
-- テンプレートの委員会の機能（committee_meetings・committee_meeting_topics）とは別の表で、
-- 発言の全文と原文は持たない（委員会記録の要約だけ）。理事者は役職だけで、氏名は入れない。
-- 中身は takayama/committee/<会期>.committee.json から convert_sessions.py で作る。

CREATE TABLE public.bill_committee_reviews (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  bill_id uuid NOT NULL REFERENCES public.bills(id) ON DELETE CASCADE,
  committee_name text NOT NULL,
  -- 論点整理の日（無ければ null）
  ronten_date date,
  -- 審査の日（1つの議案が2日以上にまたがることがある）
  shinsa_dates date[] NOT NULL DEFAULT '{}'::date[],
  -- {honkaigi_shitsugi, discussion, result, points[], other, exchanges[]}
  review jsonb NOT NULL DEFAULT '{}'::jsonb,
  -- 検索だけに使う文（論点・問い・答弁の要約など。画面には出さない）
  search_text text NOT NULL DEFAULT '',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),

  UNIQUE (bill_id, committee_name)
);

CREATE INDEX bill_committee_reviews_bill_id_idx
  ON public.bill_committee_reviews USING btree (bill_id);

CREATE TRIGGER update_bill_committee_reviews_updated_at
  BEFORE UPDATE ON public.bill_committee_reviews
  FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

ALTER TABLE public.bill_committee_reviews ENABLE ROW LEVEL SECURITY;
