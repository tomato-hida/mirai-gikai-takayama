import { ChevronLeft, ChevronRight } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Container } from "@/components/layouts/container";
import { siteConfig } from "@/config/site.config";
import { getCouncilSessionBySlug } from "@/features/council-sessions/server/loaders/get-council-session-by-slug";
import { SessionTopicsView } from "@/features/general-questions/server/components/session-topics-view";
import { getGeneralQuestionsBySession } from "@/features/general-questions/server/loaders/get-general-questions-by-session";
import { sessionHasAnswers } from "@/features/general-questions/shared/utils/answer-status";
import { sessionQuestionsHeading } from "@/features/general-questions/shared/utils/question-type-label";
import { routes } from "@/lib/routes";

type Props = {
  params: Promise<{ slug: string }>;
};

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  if (!siteConfig.features.generalQuestions) {
    return { title: "ページが見つかりません" };
  }

  const { slug } = await params;
  const session = await getCouncilSessionBySlug(slug);

  if (!session) {
    return { title: "定例会が見つかりません" };
  }

  // 高山市版: 代表質問が1件も無い会期は「一般質問」とだけ書く
  const questions = await getGeneralQuestionsBySession(session.id);
  const heading = sessionQuestionsHeading(questions);

  return {
    title: `${session.name}の${heading} | ${siteConfig.siteName}`,
    // 高山市版: 答弁は会議録をもとにした要約であることを伝える。答弁が1つも無い会期は「通告だけ」の文
    description: sessionHasAnswers(questions)
      ? `${session.name}で行われた${heading}の一覧です。通告された質問の項目と、会議録をもとにした答弁の要約を掲載しています。`
      : `${session.name}で行われた${heading}の一覧です。答弁は、会議録が公開されたあとに掲載します。`,
  };
}

export default async function SessionQuestionsPage({ params }: Props) {
  if (!siteConfig.features.generalQuestions) {
    notFound();
  }

  const { slug } = await params;
  const session = await getCouncilSessionBySlug(slug);

  if (!session) {
    notFound();
  }

  const questions = await getGeneralQuestionsBySession(session.id);
  const heading = sessionQuestionsHeading(questions);

  return (
    <Container className="py-8">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <Link
          href={routes.home()}
          className="inline-flex items-center gap-1 text-sm text-mirai-text-secondary hover:text-mirai-text"
        >
          <ChevronLeft className="w-4 h-4" />
          トップに戻る
        </Link>
        <Link
          href={routes.sessions()}
          className="inline-flex items-center gap-1 text-sm text-mirai-text-secondary hover:text-mirai-text"
        >
          過去の定例会一覧
          <ChevronRight className="w-4 h-4" />
        </Link>
      </div>
      <div className="mb-6">
        <h1 className="font-rounded text-2xl font-bold text-mirai-text pc:text-3xl">
          {session.name}の{heading}
        </h1>
        <p className="mt-2 text-sm text-mirai-text-secondary">
          {/* 高山市版: 答弁は会議録をもとにした要約であることを説明する。答弁が1つも無い会期は「通告だけ」の文 */}
          {sessionHasAnswers(questions)
            ? "議員が何を問い、市がどう答えたか。通告された質問の項目と答弁の要約を、議員ごと、分野ごとに見られます。答弁は要約です。正確な発言は公式会議録をご確認ください。"
            : "議員が通告した質問の項目を、議員ごと、分野ごとに見られます。答弁は、会議録が公開されたあとに掲載します。"}
        </p>
      </div>
      <SessionTopicsView questions={questions} />
    </Container>
  );
}
