import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Container } from "@/components/layouts/container";
import { siteConfig } from "@/config/site.config";
import { CommitteeReviewList } from "@/features/bill-committee-review/server/components/committee-review-list";
import { getCommitteeReviewListBySession } from "@/features/bill-committee-review/server/loaders/get-committee-review-list-by-session";
import {
  buildCommitteeReviewList,
  COMMITTEE_REVIEW_LIST_NOTES,
} from "@/features/bill-committee-review/shared/utils/build-committee-review-list";
import { getCouncilSessionBySlug } from "@/features/council-sessions/server/loaders/get-council-session-by-slug";

type Props = {
  params: Promise<{ slug: string }>;
};

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  if (!siteConfig.features.bills) {
    return { title: "ページが見つかりません" };
  }
  const { slug } = await params;
  const session = await getCouncilSessionBySlug(slug);
  if (!session) {
    return { title: "定例会が見つかりません" };
  }
  return {
    title: `${session.name}の委員会の審査 | ${siteConfig.siteName}`,
    description: COMMITTEE_REVIEW_LIST_NOTES[0],
  };
}

/**
 * 高山市版: 会期ごとの委員会の審査の一覧（議案のページの「委員会の審査」への入口）。
 * 数の列とやさしい版の見出しだけを読む（review の JSON は引かない）。
 * 委員会の審査が1件も無い会期は 404。
 */
export default async function SessionCommitteeReviewsPage({ params }: Props) {
  if (!siteConfig.features.bills) {
    notFound();
  }

  const { slug } = await params;
  const session = await getCouncilSessionBySlug(slug);
  if (!session) {
    notFound();
  }

  const records = await getCommitteeReviewListBySession(session.id);
  if (records.length === 0) {
    notFound();
  }
  const groups = buildCommitteeReviewList(records);

  return (
    <Container className="py-8">
      <div className="mb-8">
        <h1 className="font-rounded text-2xl font-bold text-mirai-text pc:text-3xl">
          委員会の審査
        </h1>
        <p className="mt-1 text-base font-medium text-mirai-text">
          {session.name}
        </p>
        <div className="mt-4 space-y-1 text-sm leading-relaxed text-mirai-text-secondary">
          {COMMITTEE_REVIEW_LIST_NOTES.map((note) => (
            <p key={note}>{note}</p>
          ))}
        </div>
      </div>
      <CommitteeReviewList groups={groups} />
    </Container>
  );
}
