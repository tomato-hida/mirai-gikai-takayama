import type { MetadataRoute } from "next";
import { routes } from "@/lib/routes";

/**
 * 高山市版: サイトマップに入れるページを組み立てる（DB は読まない。テストできるように分けてある）
 *
 * 入れるもの：ホーム、会期の一覧、会期ごとの議案の一覧・一般質問・委員会の一覧（その会期に中身があるものだけ）、
 * 議案の詳細、一般質問の詳細、議員の一覧と議員のページ（URL は氏名を符号化した形）、市長の答弁（会期の一覧と会期ごと）、「AI で読む方へ」、よくあるご質問、利用規約、プライバシーポリシー。
 * 入れないもの：/preview、/dev、/api、検索、切ってある機能のページ（/committees、/press-conferences、/report など）、
 * ほかのページへ移るだけの URL（/bills、/questions、/committee-reviews）。
 * published でない議案・一般質問は入れない（呼ぶ側で読むときにも絞る。ここでもう一度絞る）。
 */

export type SitemapSession = {
  id: string;
  slug: string | null;
  updated_at: string;
};
export type SitemapBill = {
  id: string;
  council_session_id: string | null;
  publish_status: string;
  updated_at: string;
};
export type SitemapBillContent = { bill_id: string; updated_at: string };
export type SitemapQuestion = {
  id: string;
  council_session_id: string;
  publish_status: string;
  updated_at: string;
};
export type SitemapCommitteeReview = { bill_id: string; updated_at: string };

export type SitemapInput = {
  /** 本番の URL（env.webUrl）。末尾の / は外す */
  baseUrl: string;
  /** データの最終更新日（「AI で読む方へ」と同じ出し方。日本時間の年月日）。DB に無いページの日付に使う */
  lastUpdated: { year: number; month: number; day: number } | null;
  sessions: SitemapSession[];
  bills: SitemapBill[];
  billContents: SitemapBillContent[];
  questions: SitemapQuestion[];
  committeeReviews: SitemapCommitteeReview[];
  /** 議員の氏名（議席番号の順。2026-12-19、議員 第1段階）。URL は氏名を符号化した形で入れる */
  memberNames?: string[];
  /** 市長の答弁のページがある会期の slug（新しい順。2026-12-29）。DB に無い会期は入れない */
  mayorSlugs?: string[];
};

const pad = (n: number) => String(n).padStart(2, "0");

/** 時刻の並びから、いちばん新しいもの（無ければ undefined） */
function latest(times: (string | undefined)[]): string | undefined {
  let best: string | undefined;
  let bestTime = Number.NEGATIVE_INFINITY;
  for (const t of times) {
    if (!t) continue;
    const v = new Date(t).getTime();
    if (!Number.isNaN(v) && v > bestTime) {
      bestTime = v;
      best = t;
    }
  }
  return best;
}

export function buildSitemap(input: SitemapInput): MetadataRoute.Sitemap {
  const base = input.baseUrl.replace(/\/+$/, "");
  const url = (path: string) => (path === "/" ? `${base}/` : `${base}${path}`);
  const siteDate = input.lastUpdated
    ? `${input.lastUpdated.year}-${pad(input.lastUpdated.month)}-${pad(input.lastUpdated.day)}`
    : undefined;
  const withDate = (path: string, lastModified: string | undefined) =>
    lastModified ? { url: url(path), lastModified } : { url: url(path) };

  const bills = input.bills.filter((b) => b.publish_status === "published");
  const billIds = new Set(bills.map((b) => b.id));
  const questions = input.questions.filter(
    (q) => q.publish_status === "published"
  );

  // 議案ごとの日付：議案・議案の中身・委員会の審査の updated_at のいちばん新しいもの
  const billTimes = new Map<string, string[]>();
  for (const b of bills) billTimes.set(b.id, [b.updated_at]);
  for (const c of input.billContents)
    billTimes.get(c.bill_id)?.push(c.updated_at);
  const reviews = input.committeeReviews.filter((r) => billIds.has(r.bill_id));
  for (const r of reviews) billTimes.get(r.bill_id)?.push(r.updated_at);
  const billDate = (id: string) => latest(billTimes.get(id) ?? []);

  const sessionOfBill = new Map(bills.map((b) => [b.id, b.council_session_id]));

  const entries: MetadataRoute.Sitemap = [
    withDate(routes.home(), siteDate),
    withDate(routes.sessions(), siteDate),
  ];

  for (const s of input.sessions) {
    if (!s.slug) continue;
    const sBills = bills.filter((b) => b.council_session_id === s.id);
    const sQuestions = questions.filter((q) => q.council_session_id === s.id);
    const sReviews = reviews.filter(
      (r) => sessionOfBill.get(r.bill_id) === s.id
    );
    if (sBills.length > 0) {
      entries.push(
        withDate(
          routes.sessionBills(s.slug),
          latest([s.updated_at, ...sBills.map((b) => billDate(b.id))])
        )
      );
    }
    if (sQuestions.length > 0) {
      entries.push(
        withDate(
          routes.sessionQuestions(s.slug),
          latest([s.updated_at, ...sQuestions.map((q) => q.updated_at)])
        )
      );
    }
    if (sReviews.length > 0) {
      entries.push(
        withDate(
          routes.sessionCommitteeReviews(s.slug),
          latest([s.updated_at, ...sReviews.map((r) => r.updated_at)])
        )
      );
    }
  }

  for (const b of bills) {
    entries.push(withDate(routes.billDetail(b.id), billDate(b.id)));
  }
  for (const q of questions) {
    entries.push(withDate(routes.questionDetail(q.id), q.updated_at));
  }

  const memberNames = input.memberNames ?? [];
  if (memberNames.length > 0) {
    entries.push(withDate(routes.members(), siteDate));
    for (const name of memberNames) {
      entries.push(
        withDate(routes.memberDetail(encodeURIComponent(name)), siteDate)
      );
    }
  }

  const slugs = new Set(input.sessions.map((s) => s.slug));
  const mayorSlugs = (input.mayorSlugs ?? []).filter((x) => slugs.has(x));
  if (mayorSlugs.length > 0) {
    entries.push(withDate(routes.mayor(), siteDate));
    for (const slug of mayorSlugs) {
      entries.push(withDate(routes.mayorSession(slug), siteDate));
    }
  }

  entries.push(
    withDate(routes.forAiReaders(), siteDate),
    withDate(routes.faq(), siteDate),
    withDate(routes.terms(), siteDate),
    withDate(routes.privacy(), siteDate)
  );
  return entries;
}
