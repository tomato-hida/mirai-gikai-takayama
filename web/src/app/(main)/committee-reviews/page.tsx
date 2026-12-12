import { notFound, redirect } from "next/navigation";
import { siteConfig } from "@/config/site.config";
import { getLatestSessionWithCommitteeReviews } from "@/features/bill-committee-review/server/loaders/get-latest-session-with-committee-reviews";
import { routes } from "@/lib/routes";

export const dynamic = "force-dynamic";

/**
 * 高山市版: 委員会の審査が入っている最新の会期の、委員会の一覧へ移る。
 * 1件も無いときは 404（メニューにも「委員会」を出さない）。
 */
export default async function CommitteeReviewsPage() {
  if (!siteConfig.features.bills) {
    notFound();
  }

  const sessionSlug = await getLatestSessionWithCommitteeReviews();
  if (!sessionSlug) {
    notFound();
  }

  redirect(routes.sessionCommitteeReviews(sessionSlug));
}
