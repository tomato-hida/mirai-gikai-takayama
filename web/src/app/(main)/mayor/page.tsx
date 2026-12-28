import type { Metadata, Route } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Container } from "@/components/layouts/container";
import { siteConfig } from "@/config/site.config";
import { getAllCouncilSessions } from "@/features/council-sessions/server/loaders/get-all-council-sessions";
import { mayorData } from "@/features/mayor/server/mayor-answers.generated";
import {
  committeeLine,
  hasMayorPage,
  MAYOR_NOTES,
  MAYOR_TITLE,
  mayorIntro,
  missingLines,
  nameSessions,
  questionLine,
} from "@/features/mayor/shared/mayor";
import { routes } from "@/lib/routes";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: `${MAYOR_TITLE} | ${siteConfig.siteName}`,
  description:
    "一般質問と、委員会での議案の審査で、市長が答えた答弁の要約を、会期ごとに並べています。",
};

const H2 = "font-bold text-lg text-mirai-text";

/**
 * 高山市版: 市長の答弁の、会期の一覧（新しい順）。氏名は出さない（役職だけ）。
 * 答弁の無い会期も並べ、確かめた0と、まだ入っていないものを、別の字で出す
 */
export default async function MayorPage() {
  if (!siteConfig.features.bills || !siteConfig.features.generalQuestions) {
    notFound();
  }
  const sessions = nameSessions(mayorData, await getAllCouncilSessions());

  return (
    <Container className="py-8">
      <div className="mb-6">
        <h1 className="font-rounded text-2xl font-bold text-mirai-text pc:text-3xl">
          {MAYOR_TITLE}
        </h1>
        {mayorIntro(sessions).map((line) => (
          <p key={line} className="mt-2 text-sm text-mirai-text-secondary">
            {line}
          </p>
        ))}
      </div>

      <div className="flex flex-col gap-6">
        <section className="rounded-[28px] bg-white p-5 pc:p-8">
          <h2 className={H2}>入っていないもの</h2>
          <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-mirai-text">
            {missingLines(sessions).map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </section>

        <section className="rounded-[28px] bg-white p-5 pc:p-8">
          <h2 className={H2}>会期の一覧</h2>
          <ul className="mt-3 divide-y divide-mirai-border">
            {sessions.map((s) => (
              <li key={s.slug} className="py-3">
                <h3 className="font-bold text-mirai-text">
                  {hasMayorPage(s) ? (
                    <Link
                      href={routes.mayorSession(s.slug) as Route}
                      className="underline underline-offset-2 hover:text-primary-accent"
                    >
                      {s.name}
                    </Link>
                  ) : (
                    s.name
                  )}
                </h3>
                <p className="mt-1 text-sm text-mirai-text">
                  {questionLine(s)}
                </p>
                <p className="text-sm text-mirai-text">{committeeLine(s)}</p>
              </li>
            ))}
          </ul>
        </section>

        <ul className="flex flex-col gap-1 px-2">
          {MAYOR_NOTES.map((n) => (
            <li key={n} className="text-xs text-mirai-text-secondary">
              ・{n}
            </li>
          ))}
        </ul>
      </div>
    </Container>
  );
}
