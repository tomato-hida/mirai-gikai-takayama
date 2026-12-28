import { ChevronLeft } from "lucide-react";
import type { Metadata, Route } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import {
  ChatBubbleAnswer,
  ChatBubbleQuestion,
} from "@/components/chat/chat-bubbles";
import { Container } from "@/components/layouts/container";
import { siteConfig } from "@/config/site.config";
import { COMMITTEE_REVIEW_ANCHOR } from "@/features/bill-committee-review/server/components/committee-review-section";
import { getAllCouncilSessions } from "@/features/council-sessions/server/loaders/get-all-council-sessions";
import { mayorData } from "@/features/mayor/server/mayor-answers.generated";
import {
  answerLabel,
  committeeLine,
  committeeQuestion,
  exchangeBillId,
  hasMayorPage,
  MAYOR_NOTES,
  MAYOR_TITLE,
  type NamedMayorSession,
  nameSessions,
  OTHER_ANSWERS_LINE,
  questionHeading,
  questionLine,
  reviewDatesLabel,
} from "@/features/mayor/shared/mayor";
import type {
  MayorCommitteeExchange,
  MayorQuestion,
} from "@/features/mayor/shared/types";
import { routes } from "@/lib/routes";

export const dynamic = "force-dynamic";

type Props = {
  params: Promise<{ slug: string }>;
};

async function findSession(slug: string): Promise<NamedMayorSession | null> {
  if (!siteConfig.features.bills || !siteConfig.features.generalQuestions) {
    return null;
  }
  const s = nameSessions(mayorData, await getAllCouncilSessions()).find(
    (x) => x.slug === slug
  );
  return s && hasMayorPage(s) ? s : null;
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const s = await findSession((await params).slug);
  if (!s) return { title: "ページが見つかりません" };
  return {
    title: `${MAYOR_TITLE}　${s.name} | ${siteConfig.siteName}`,
    description: `${s.name}の、一般質問と、委員会での議案の審査で、市長が答えた答弁の要約です。`,
  };
}

const H2 = "font-bold text-lg text-mirai-text";
const SMALL = "text-xs text-mirai-text-secondary";
const LINK = "underline underline-offset-2 hover:text-primary-accent";

/**
 * 高山市版: その会期の市長の答弁。一般質問は質問の順、委員会は委員会・議案番号の順。
 * 委員会は、もとの委員の問いを答弁の上に置く（議案のページと同じ吹き出し）。
 * 要約は索引の字のまま（畳まない。AI が1回で読めるよう、字は全部 HTML に入れる）。
 * 市長の答弁が無い会期・表に無い会期は 404
 */
export default async function MayorSessionPage({ params }: Props) {
  const s = await findSession((await params).slug);
  if (!s) notFound();

  return (
    <Container className="py-8">
      <div className="mb-4">
        <Link
          href={routes.mayor() as Route}
          className="inline-flex items-center gap-1 text-sm text-mirai-text-secondary hover:text-mirai-text"
        >
          <ChevronLeft className="w-4 h-4" />
          市長の答弁の、会期の一覧に戻る
        </Link>
      </div>

      <div className="mb-6">
        <h1 className="font-rounded text-2xl font-bold text-mirai-text pc:text-3xl">
          {MAYOR_TITLE}
          <span className="mt-1 block text-lg pc:text-xl">{s.name}</span>
        </h1>
        <p className="mt-2 text-sm text-mirai-text">{questionLine(s)}</p>
        <p className="text-sm text-mirai-text">{committeeLine(s)}</p>
      </div>

      <div className="flex flex-col gap-6">
        {s.questions.length > 0 && (
          <section className="rounded-[28px] bg-white p-5 pc:p-8">
            <h2 className={H2}>一般質問</h2>
            <div className="mt-4 flex flex-col gap-8">
              {s.questions.map((q) => (
                <div key={q.id}>
                  <h3 className="font-bold text-mirai-text">
                    <Link
                      href={routes.questionDetail(q.id) as Route}
                      className={LINK}
                    >
                      {questionHeading(q)}
                    </Link>
                  </h3>
                  {q.topics.map((t) => (
                    <div key={t.title} className="mt-3">
                      <h4 className="text-sm font-semibold text-mirai-text">
                        {t.title}
                      </h4>
                      <AnswerList
                        answers={t.answers}
                        href={routes.questionDetail(q.id)}
                      />
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </section>
        )}

        {s.reviews.length > 0 && (
          <section className="rounded-[28px] bg-white p-5 pc:p-8">
            <h2 className={H2}>委員会</h2>
            <div className="mt-4 flex flex-col gap-8">
              {s.reviews.map((r) => (
                <div key={`${r.committee}-${r.bills[0].id}`}>
                  <h3 className="font-bold text-mirai-text">
                    {r.bills.map((b) => (
                      <Link
                        key={b.id}
                        href={billReviewHref(b.id) as Route}
                        className={`block ${LINK}`}
                      >
                        {b.number}　{b.name}
                      </Link>
                    ))}
                  </h3>
                  <p className={`mt-1 ${SMALL}`}>
                    {r.committee}　{reviewDatesLabel(r.dates)}
                  </p>
                  <div className="mt-3 flex flex-col gap-6">
                    {r.exchanges.map((e) => (
                      <CommitteeExchange
                        key={`${e.questioner}-${e.question}`}
                        e={e}
                        href={billReviewHref(exchangeBillId(r.bills, e))}
                      />
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        <ul className="flex flex-col gap-1 px-2">
          {MAYOR_NOTES.map((n) => (
            <li key={n} className={SMALL}>
              ・{n}
            </li>
          ))}
        </ul>
      </div>
    </Container>
  );
}

function billReviewHref(billId: string): string {
  return `${routes.billDetail(billId)}#${COMMITTEE_REVIEW_ANCHOR}`;
}

function OtherAnswers({ href }: { href: string }) {
  return (
    <p className={`mt-1 ${SMALL}`} data-other-answers>
      <Link href={href as Route} className={LINK}>
        {OTHER_ANSWERS_LINE}
      </Link>
    </p>
  );
}

/** 委員の問い（右の吹き出し）と、市長の答弁（左の吹き出し） */
function CommitteeExchange({
  e,
  href,
}: {
  e: MayorCommitteeExchange;
  href: string;
}) {
  const q = committeeQuestion(e);
  return (
    <div className="flex flex-col gap-3" data-mayor-exchange>
      <ChatBubbleQuestion
        text={q.text}
        label={
          <>
            <span>{q.questioner}</span>
            {q.committee && (
              <span className="rounded-full border border-gray-400 px-2 py-0.5">
                {q.committee}
              </span>
            )}
            {q.about && (
              <span className="inline-block rounded-md border border-gray-300 px-2 py-0.5 leading-snug">
                {q.about}
              </span>
            )}
          </>
        }
      />
      {e.answers.map((a) => (
        <ChatBubbleAnswer key={a} text={a} role={answerLabel(false)} name="" />
      ))}
      {e.others && (
        <div className="pl-10">
          <OtherAnswers href={href} />
        </div>
      )}
    </div>
  );
}

/** 一般質問の、市長の答弁 */
function AnswerList({
  answers,
  href,
}: {
  answers: MayorQuestion["topics"][number]["answers"];
  href: string;
}) {
  return (
    <ul className="mt-2 flex flex-col gap-3">
      {answers.map((a) => (
        <li
          key={a.summary}
          className="border-l-2 border-mirai-border pl-3 text-sm leading-relaxed text-mirai-text"
        >
          <span className={`block ${SMALL}`}>{answerLabel(a.re)}</span>
          <p>{a.summary}</p>
          {a.others && <OtherAnswers href={href} />}
        </li>
      ))}
    </ul>
  );
}
