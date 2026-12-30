import type { Route } from "next";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ExternalTextLink } from "@/components/external-text-link";
import { Container } from "@/components/layouts/container";
import { siteConfig } from "@/config/site.config";
import { getAllCouncilSessions } from "@/features/council-sessions/server/loaders/get-all-council-sessions";
import { getMemberQuestionCounts } from "@/features/members/server/loaders/get-member-question-counts";
import {
  buildMemberListRows,
  MEMBERS_TITLE,
  membersIntro,
  partyRosterNote,
  resignedLabel,
} from "@/features/members/shared/members";
import { membersData } from "@/features/members/shared/members-data.generated";
import { routes } from "@/lib/routes";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: `${MEMBERS_TITLE} | ${siteConfig.siteName}`,
  description: `${siteConfig.councilName}の、いまの任期に在職した議員の一覧です。議員ごとに、一般質問と委員会での問いを並べています。`,
};

/**
 * 高山市版: 議員の一覧。議席番号の順に、氏名・いまの会派（市の会派別名簿。辞職した議員は最後の通告のとき）・数を並べる（数で並べ替えない）
 */
export default async function MembersPage() {
  if (!siteConfig.features.bills && !siteConfig.features.generalQuestions) {
    notFound();
  }
  const [sessions, counts] = await Promise.all([
    getAllCouncilSessions(),
    getMemberQuestionCounts(),
  ]);
  const slugs = new Set(sessions.flatMap((s) => (s.slug ? [s.slug] : [])));
  const rows = buildMemberListRows(
    membersData,
    slugs,
    new Map(Object.entries(counts))
  );

  return (
    <Container className="py-8">
      <div className="mb-6">
        <h1 className="font-rounded text-2xl font-bold text-mirai-text pc:text-3xl">
          {MEMBERS_TITLE}
        </h1>
        <p className="mt-2 text-sm text-mirai-text-secondary">
          {membersIntro(
            rows.length,
            membersData.term_label,
            rows.filter((r) => r.resignedOn).length
          )}
        </p>
        <p className="mt-1 text-sm text-mirai-text-secondary">
          {partyRosterNote(
            membersData.party_roster,
            rows.some((r) => r.resignedOn)
          )}
          <ExternalTextLink
            href={membersData.party_roster.page_url}
            className="ml-1 underline underline-offset-2"
          >
            会派別名簿（高山市のサイト）
          </ExternalTextLink>
        </p>
      </div>
      <div className="rounded-[28px] bg-white p-3 pc:p-6">
        <ul className="divide-y divide-mirai-border">
          {rows.map((r) => (
            <li key={r.name}>
              <Link
                href={routes.memberDetail(r.name) as Route}
                className="flex flex-wrap items-baseline gap-x-4 gap-y-1 px-2 py-3 hover:bg-archive-surface-tint rounded-lg"
              >
                <span className="w-10 shrink-0 text-sm text-mirai-text-secondary">
                  {r.seat}番
                </span>
                <span className="min-w-[7em] font-bold text-mirai-text">
                  {r.name}
                  {r.resignedOn && (
                    <span className="ml-2 text-xs font-normal text-mirai-text-secondary">
                      {resignedLabel(r.resignedOn)}
                    </span>
                  )}
                  {r.role && (
                    <span className="ml-2 rounded border border-gray-300 px-1.5 text-xs font-normal text-mirai-text-secondary">
                      {r.role}
                    </span>
                  )}
                </span>
                <span className="min-w-[10em] text-sm text-mirai-text-secondary">
                  {r.party ?? ""}
                </span>
                <span className="text-sm text-mirai-text">
                  一般質問 {r.questionCount}回　委員会で問いをした議案{" "}
                  {r.reviewBillCount}件
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </Container>
  );
}
