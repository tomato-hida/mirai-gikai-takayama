import { ChevronLeft } from "lucide-react";
import type { Metadata, Route } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ExternalTextLink } from "@/components/external-text-link";
import { Container } from "@/components/layouts/container";
import { siteConfig } from "@/config/site.config";
import { COMMITTEE_REVIEW_ANCHOR } from "@/features/bill-committee-review/server/components/committee-review-section";
import { getSessionIdsWithCommitteeReviews } from "@/features/bill-committee-review/server/loaders/get-session-ids-with-committee-reviews";
import { getAllCouncilSessions } from "@/features/council-sessions/server/loaders/get-all-council-sessions";
import { getMemberPageRows } from "@/features/members/server/loaders/get-member-page-rows";
import {
  buildMemberPage,
  committeePeriodLabel,
  DISCUSSION_MARK,
  discussionOnlyLabel,
  findMember,
  JOINT_MARK,
  memberNotes,
  missingReviewNote,
  partyLabel,
  reiwaDate,
  periodLabel,
  resignedLabel,
} from "@/features/members/shared/members";
import { membersData } from "@/features/members/shared/members-data.generated";
import { routes } from "@/lib/routes";

type Props = {
  params: Promise<{ name: string }>;
};

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const member = findMember(membersData, (await params).name);
  if (!member) return { title: "ページが見つかりません" };
  return {
    title: `${member.name} 議員 | ${siteConfig.siteName}`,
    description: `${member.name} 議員の、一般質問と、委員会で問いをした議案の一覧です。`,
  };
}

const H2 = "font-bold text-lg text-mirai-text";
const H3 = "font-bold text-mirai-text";
const SMALL = "text-xs text-mirai-text-secondary";
/** リンクだと見て分かる見た目（サイトのほかの文のリンクと同じ：下線。押せる所に乗ると色） */
const LINK_TEXT =
  "underline underline-offset-2 group-hover:text-primary-accent";

/**
 * 高山市版: 議員のページ。頭（議席・会派・役・所属）、一般質問、委員会での問い、断り書き。
 * 畳まない（AI が1回で読めるよう、字は全部 HTML に入れる）。氏名が表に無ければ 404
 */
export default async function MemberPage({ params }: Props) {
  const member = findMember(membersData, (await params).name);
  if (!member) notFound();

  const [sessions, reviewSessionIds, rows] = await Promise.all([
    getAllCouncilSessions(),
    getSessionIdsWithCommitteeReviews(),
    getMemberPageRows(member.name),
  ]);
  const view = buildMemberPage(membersData, member, {
    sessions,
    questions: rows.questions,
    bills: rows.bills,
    reviewSessionIds,
  });

  return (
    <Container className="py-8">
      <div className="mb-4">
        <Link
          href={routes.members() as Route}
          className="inline-flex items-center gap-1 text-sm text-mirai-text-secondary hover:text-mirai-text"
        >
          <ChevronLeft className="w-4 h-4" />
          議員の一覧に戻る
        </Link>
      </div>

      <div className="mb-6">
        <h1 className="font-rounded text-2xl font-bold text-mirai-text pc:text-3xl">
          {member.name} 議員
        </h1>
        {member.resigned_on && (
          <p className="mt-1 text-sm text-mirai-text-secondary">
            {resignedLabel(member.resigned_on)}
          </p>
        )}
        <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm text-mirai-text">
          <dt className="text-mirai-text-secondary">議席番号</dt>
          <dd>{member.seat}番</dd>
          {member.party && (
            <>
              <dt className="text-mirai-text-secondary">会派</dt>
              <dd>
                {member.party}（
                <ExternalTextLink
                  href={membersData.party_roster.page_url}
                  className="underline underline-offset-2"
                >
                  市の会派別名簿
                </ExternalTextLink>
                、{reiwaDate(membersData.party_roster.as_of)}現在）
              </dd>
            </>
          )}
          {view.parties.length > 0 && (
            <>
              <dt className="text-mirai-text-secondary">通告のときの会派</dt>
              <dd>{view.parties.map(partyLabel).join("、")}</dd>
            </>
          )}
          {member.presiding.map((p) => (
            <PresidingRow key={`${p.role}-${p.from}`} p={p} />
          ))}
          {member.committees.length > 0 && (
            <>
              <dt className="text-mirai-text-secondary">常任委員会</dt>
              <dd>
                <ul>
                  {member.committees.map((c) => (
                    <li key={c.from}>
                      {committeePeriodLabel(c, member.resigned_on)}：
                      {c.committee}
                      {c.role ? `（${c.role}）` : ""}
                    </li>
                  ))}
                </ul>
              </dd>
            </>
          )}
        </dl>
      </div>

      <div className="flex flex-col gap-6">
        <section className="rounded-[28px] bg-white p-5 pc:p-8">
          <h2 className={H2}>一般質問 {view.questionCount}回</h2>
          <div className="mt-4 flex flex-col gap-5">
            {view.questionSessions.map((s) => (
              <div key={s.sessionName}>
                <h3 className={H3}>{s.sessionName}</h3>
                <ul className="mt-2 flex flex-col gap-3">
                  {s.items.map((q) => (
                    <li key={q.id}>
                      <Link
                        href={routes.questionDetail(q.id) as Route}
                        className="group block"
                      >
                        <span className={`block ${SMALL}`}>{q.dateLabel}</span>
                        <ul
                          className={`list-disc pl-5 text-sm text-mirai-text ${LINK_TEXT}`}
                        >
                          {q.titles.map((t) => (
                            <li key={t}>{t}</li>
                          ))}
                        </ul>
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-[28px] bg-white p-5 pc:p-8">
          <h2 className={H2}>委員会での問い</h2>
          <p className="mt-1 text-sm text-mirai-text">
            問いをした議案 {view.reviewBillCount}件（問い{" "}
            {view.reviewQuestionCount}）
            {discussionOnlyLabel(view.reviewDiscussionOnlyBillCount) && (
              <span className={`ml-2 ${SMALL}`}>
                {discussionOnlyLabel(view.reviewDiscussionOnlyBillCount)}
              </span>
            )}
          </p>
          <div className="mt-4 flex flex-col gap-5">
            {view.reviewSessions.map((s) => (
              <div key={s.sessionName}>
                <h3 className={H3}>{s.sessionName}</h3>
                {s.committees.map((c) => (
                  <div key={c.name} className="mt-2">
                    <h4 className="text-sm font-semibold text-mirai-text-secondary">
                      {c.name}
                    </h4>
                    <ul className="mt-1 flex flex-col gap-2">
                      {c.rows.map((r) => (
                        <li
                          key={r.bills.map((b) => b.id).join(",")}
                          className="text-sm text-mirai-text"
                        >
                          {r.bills.map((b) => (
                            <Link
                              key={b.id}
                              href={
                                `${routes.billDetail(b.id)}#${COMMITTEE_REVIEW_ANCHOR}` as Route
                              }
                              className="group block"
                            >
                              <span className={SMALL}>{b.number}</span>{" "}
                              <span className={LINK_TEXT}>{b.name}</span>
                            </Link>
                          ))}
                          <span className={`block ${SMALL}`}>
                            問い {r.questions}
                            {r.hearingQuestions > 0 &&
                              `　参考人招致での問い ${r.hearingQuestions}`}
                            {r.joint && `　${JOINT_MARK}`}
                            {r.discussion && `　${DISCUSSION_MARK}`}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            ))}
            {view.missingReviewSessions.map((name) => (
              <p key={name} className={SMALL}>
                {missingReviewNote(name)}
              </p>
            ))}
          </div>
        </section>

        <ul className="flex flex-col gap-1 px-2">
          {memberNotes(membersData).map((n) => (
            <li key={n} className={SMALL}>
              ・{n}
            </li>
          ))}
        </ul>
      </div>
    </Container>
  );
}

function PresidingRow({
  p,
}: {
  p: (typeof membersData.members)[number]["presiding"][number];
}) {
  return (
    <>
      <dt className="text-mirai-text-secondary">{p.role}</dt>
      <dd>{periodLabel(p.from, p.until, true)}</dd>
    </>
  );
}
