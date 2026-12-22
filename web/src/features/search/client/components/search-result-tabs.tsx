"use client";

import {
  ChevronDown,
  FileText,
  MessageSquare,
  Search,
  Users,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { siteConfig } from "@/config/site.config";
import { BillNumber } from "@/features/bills/client/components/bill-list/bill-number";
import { CommitteeQuestionBadge } from "@/features/bills/client/components/bill-list/committee-question-badge";
import { routes } from "@/lib/routes";
import type {
  BillSearchResult,
  CommitteeSearchResult,
  QuestionSearchResult,
  SearchResultGroup,
  SearchResults,
  SearchTab,
} from "../../shared/types/search-types";
import { SEARCH_QUERY_TOO_LONG_MESSAGE } from "../../shared/utils/search-query-limit";
import {
  hasTooManySearchTerms,
  TOO_MANY_SEARCH_TERMS_MESSAGE,
} from "../../shared/utils/split-search-terms";

const TAB_LABELS: Record<SearchTab, string> = {
  all: "すべて",
  bills: "議案",
  questions: "一般質問",
  committees: "委員会",
};

const isArchiveLayout = siteConfig.homeLayout === "archive";
const SECTION_LIMIT = isArchiveLayout ? 4 : 3;
const RESULT_LIST_CLASS = isArchiveLayout
  ? "grid gap-3 pc:grid-cols-2"
  : "flex flex-col gap-3";
const RESULT_CARD_CLASS = isArchiveLayout
  ? "flex h-full flex-col border border-mirai-border rounded-xl p-4 bg-white hover:bg-archive-surface-tint transition-colors"
  : "block border border-mirai-border rounded-lg p-4 bg-white hover:bg-mirai-surface transition-colors";

function BillCard({ bill }: { bill: BillSearchResult }) {
  return (
    <Link href={routes.billDetail(bill.id)} className={RESULT_CARD_CLASS}>
      <div className="flex items-center gap-2 mb-1">
        <FileText className="size-4 text-mirai-text-muted shrink-0" />
        <span className="text-xs text-mirai-text-muted">
          議案 · {bill.session}
        </span>
        <BillNumber billNumber={bill.billNumber} />
      </div>
      {/* 高山市版: 委員会の審査がある議案だけ、行の下に札 */}
      {bill.committeeQuestionCount !== undefined && (
        <div className="mb-1">
          <CommitteeQuestionBadge count={bill.committeeQuestionCount} />
        </div>
      )}
      <p className="font-medium text-mirai-text text-sm leading-snug mb-2">
        {bill.title}
      </p>
      <p className="text-xs text-mirai-text-secondary line-clamp-2 mb-3">
        {bill.summary}
      </p>
      {bill.tags.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {bill.tags.map((tag) => (
            <Badge key={tag} variant="muted" className="text-xs">
              #{tag}
            </Badge>
          ))}
        </div>
      )}
    </Link>
  );
}

function QuestionCard({ question }: { question: QuestionSearchResult }) {
  return (
    <Link
      href={routes.questionDetail(question.id)}
      className={RESULT_CARD_CLASS}
    >
      <div className="flex items-center gap-2 mb-1">
        <MessageSquare className="size-4 text-mirai-text-muted shrink-0" />
        <span className="text-xs text-mirai-text-muted">
          一般質問 · {question.questioner} · {question.session}
        </span>
      </div>
      {question.topics.length > 0 && (
        <p className="font-medium text-mirai-text text-sm leading-snug mb-2">
          {question.topics[0]}
          {question.topics.length > 1 && (
            <span className="text-mirai-text-muted font-normal">
              {" "}
              他{question.topics.length - 1}件
            </span>
          )}
        </p>
      )}
      {question.summary && (
        <p className="text-xs text-mirai-text-secondary line-clamp-2">
          {question.summary}
        </p>
      )}
    </Link>
  );
}

function CommitteeCard({ committee }: { committee: CommitteeSearchResult }) {
  return (
    <Link
      href={routes.committeeMeeting(committee.committeeSlug, committee.id)}
      className={RESULT_CARD_CLASS}
    >
      <div className="flex items-center gap-2 mb-1">
        <Users className="size-4 text-mirai-text-muted shrink-0" />
        <span className="text-xs text-mirai-text-muted">
          委員会 · {committee.committeeName}
        </span>
      </div>
      <p className="font-medium text-mirai-text text-sm leading-snug mb-2">
        {committee.title}
      </p>
      {committee.summary && (
        <p className="text-xs text-mirai-text-secondary line-clamp-2 mb-2">
          {committee.summary}
        </p>
      )}
      {committee.matchedTopics.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {committee.matchedTopics.slice(0, 3).map((topic) => (
            <Badge key={topic} variant="muted" className="text-xs">
              {topic}
            </Badge>
          ))}
        </div>
      )}
    </Link>
  );
}

function ResultSection<T>({
  title,
  group: { total, items },
  renderCard,
}: {
  title: string;
  group: SearchResultGroup<T>;
  renderCard: (item: T, i: number) => React.ReactNode;
}) {
  const rest = items.slice(SECTION_LIMIT);
  // 高山市版: 上限を超えて当たったときは、当たった件数と出している件数を書く
  const isCut = total > items.length;

  return (
    <section>
      <h2 className="text-sm font-semibold text-mirai-text-secondary mb-3">
        {title}
        <span className="ml-2 text-mirai-text-muted font-normal">
          {isCut ? `${total}件のうち${items.length}件` : `${items.length}件`}
        </span>
      </h2>
      {isCut && (
        <p className="-mt-2 mb-3 text-xs text-mirai-text-muted">
          {`${total}件当たりました。ここに出しているのは${items.length}件です。空白で区切って言葉を足すと絞れます。`}
        </p>
      )}
      <div className={RESULT_LIST_CLASS}>
        {items.slice(0, SECTION_LIMIT).map((item, i) => renderCard(item, i))}
      </div>
      {/* 高山市版: 残りのカードもはじめから HTML に入れて畳んでおく（スクリプトを動かさない AI にも読めて、
          スクリプトなしでも開ける）。開いたあとはボタンを出さない */}
      {rest.length > 0 && (
        <details className="group/rest mt-3">
          <Button
            asChild
            variant="ghost"
            size="sm"
            className="w-full text-mirai-text-muted border border-mirai-border group-open/rest:hidden [&::-webkit-details-marker]:hidden"
          >
            <summary>
              <ChevronDown className="size-4 mr-1" />
              残り{rest.length}件を表示
            </summary>
          </Button>
          <div className={RESULT_LIST_CLASS}>
            {rest.map((item, i) => renderCard(item, SECTION_LIMIT + i))}
          </div>
        </details>
      )}
    </section>
  );
}

type Props = {
  query: string;
  results: SearchResults | null;
  /** 高山市版: 検索の言葉が上限を超えた（検索していない） */
  tooLong?: boolean;
};

export function SearchResultTabs({ query, results, tooLong = false }: Props) {
  const [tab, setTab] = useState<SearchTab>("all");

  // 高山市版: 長すぎる言葉は、言葉が無いときと同じ場所に案内を出す
  if (tooLong) {
    return (
      <div className="text-center py-16 text-mirai-text-muted">
        <Search className="size-10 mx-auto mb-3 opacity-30" />
        <p className="text-sm">{SEARCH_QUERY_TOO_LONG_MESSAGE}</p>
      </div>
    );
  }

  if (!query || !results) {
    return (
      <div className="text-center py-16 text-mirai-text-muted">
        <Search className="size-10 mx-auto mb-3 opacity-30" />
        <p className="text-sm">キーワードを入力すると検索結果が表示されます</p>
      </div>
    );
  }

  const { bills, questions, committees } = results;
  const totalCount = bills.total + questions.total + committees.total;
  // 高山市版: 6つ目からの言葉は使っていない
  const tooManyTerms = hasTooManySearchTerms(query);

  if (totalCount === 0) {
    return (
      <div className="text-center py-16 text-mirai-text-muted">
        <p className="text-sm font-medium text-mirai-text mb-1">
          「{query}」に一致する結果はありませんでした
        </p>
        <p className="text-xs">別のキーワードで試してみてください</p>
        {tooManyTerms && (
          <p className="mt-1 text-xs">{TOO_MANY_SEARCH_TERMS_MESSAGE}</p>
        )}
      </div>
    );
  }

  const tabs: { key: SearchTab; count: number }[] = [
    { key: "all", count: totalCount },
    ...(siteConfig.features.bills
      ? [{ key: "bills" as const, count: bills.total }]
      : []),
    ...(siteConfig.features.generalQuestions
      ? [{ key: "questions" as const, count: questions.total }]
      : []),
    ...(siteConfig.features.committeeMinutes
      ? [{ key: "committees" as const, count: committees.total }]
      : []),
  ];

  return (
    <div>
      <p className="text-xs text-mirai-text-muted mb-4">
        「{query}」の検索結果 全{totalCount}件
        {tooManyTerms && (
          <span className="block">{TOO_MANY_SEARCH_TERMS_MESSAGE}</span>
        )}
      </p>

      <div className="flex gap-2 mb-6 flex-wrap">
        {tabs.map(({ key, count }) => (
          <Button
            key={key}
            variant="ghost"
            size="sm"
            onClick={() => setTab(key)}
            className={[
              "rounded-full px-4 border transition-colors",
              tab === key
                ? "bg-mirai-text text-white border-mirai-text hover:bg-mirai-text hover:text-white"
                : "bg-white text-mirai-text-secondary border-mirai-border hover:bg-mirai-surface",
            ].join(" ")}
          >
            {TAB_LABELS[key]}
            <span
              className={[
                "ml-1 text-xs",
                tab === key ? "text-white/70" : "text-mirai-text-muted",
              ].join(" ")}
            >
              {count}
            </span>
          </Button>
        ))}
      </div>

      <div className="flex flex-col gap-8">
        {(tab === "all" || tab === "bills") && bills.total > 0 && (
          <ResultSection
            title="議案"
            group={bills}
            renderCard={(bill) => <BillCard key={bill.id} bill={bill} />}
          />
        )}
        {(tab === "all" || tab === "questions") && questions.total > 0 && (
          <ResultSection
            title="一般質問"
            group={questions}
            renderCard={(q) => <QuestionCard key={q.id} question={q} />}
          />
        )}
        {(tab === "all" || tab === "committees") && committees.total > 0 && (
          <ResultSection
            title="委員会"
            group={committees}
            renderCard={(c) => <CommitteeCard key={c.id} committee={c} />}
          />
        )}
        {((tab === "bills" && bills.total === 0) ||
          (tab === "questions" && questions.total === 0) ||
          (tab === "committees" && committees.total === 0)) && (
          <p className="text-center py-10 text-sm text-mirai-text-muted">
            {TAB_LABELS[tab]}に一致する結果はありませんでした。
          </p>
        )}
      </div>
    </div>
  );
}
