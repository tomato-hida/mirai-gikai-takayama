"use client";

import { Search } from "lucide-react";
import type { Route } from "next";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { DesktopNav } from "@/components/layouts/navigation/desktop-nav";
import { siteConfig } from "@/config/site.config";
import { DifficultySelector } from "@/features/bill-difficulty/client/components/difficulty-selector";
import type { DifficultyLevelEnum } from "@/features/bill-difficulty/shared/types";
import type { CouncilSession } from "@/features/council-sessions/shared/types";
import { InterviewHeaderActions } from "@/features/interview-session/client/components/interview-header-actions";
import {
  isInterviewPage,
  shouldShowDifficultySelector,
} from "@/lib/page-layout-utils";
import { routes } from "@/lib/routes";
import { HamburgerMenu } from "./hamburger-menu";
import {
  filterSessionsWithQuestions,
  selectSessionBar,
} from "./session-bar-mode";
import { SessionBillsBar } from "./session-bills-bar";

interface HeaderClientProps {
  difficultyLevel: DifficultyLevelEnum;
  sessions: CouncilSession[];
  /** 高山市版: 公開の一般質問が1件以上ある会期の id（DB から） */
  questionSessionIds: string[];
  /** 高山市版: 委員会の審査が1件以上ある会期の id（DB から） */
  committeeSessionIds: string[];
}

export function HeaderClient({
  difficultyLevel,
  sessions,
  questionSessionIds,
  committeeSessionIds,
}: HeaderClientProps) {
  const pathname = usePathname();
  const isArchiveLayout = siteConfig.homeLayout === "archive";
  const showDifficultySelector = shouldShowDifficultySelector(pathname);
  const showInterviewActions = isInterviewPage(pathname);
  // 高山市版: ヘッダーの2段目（会期ごとの議案一覧への入口）に並べる会期。新しい順
  const sessionsWithSlug = sessions.filter(
    (s): s is CouncilSession & { slug: string } => !!s.slug
  );
  const showSessionBar =
    siteConfig.features.bills && sessionsWithSlug.length > 0;
  // 高山市版: 一般質問・委員会の一覧のページでは、2段目をその段にする（session-bar-mode.ts）
  const sessionBar = selectSessionBar(
    pathname,
    sessionsWithSlug,
    questionSessionIds,
    siteConfig.features.generalQuestions,
    committeeSessionIds
  );
  // 高山市版: 委員会の審査が1件も無いときは、メニューに「委員会」を出さない
  const hasCommitteeReviews = committeeSessionIds.length > 0;
  // 3本線の中の「一般質問」の欄に並べる会期（一般質問が入っている会期、新しい順）
  const questionSessions = siteConfig.features.generalQuestions
    ? filterSessionsWithQuestions(sessionsWithSlug, questionSessionIds)
    : [];

  return (
    <header className="px-3 fixed top-4 left-0 right-0 z-40 max-w-[1440px] mx-auto">
      <div className="rounded-2xl bg-white shadow-sm mx-auto px-3 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center gap-2 h-16">
          {/* Logo / Site Title */}
          {/* 高山市版: 横並びのメニューはサイト名のすぐ右に置く（右側の補助ナビの幅がページで違っても動かないように） */}
          <div className="flex items-center gap-6">
            <Link
              href={routes.home()}
              className="flex items-center space-x-2"
              aria-label="ホーム"
            >
              {siteConfig.features.showTeamMiraiSection && (
                <Image
                  src="/img/logo.svg"
                  alt={siteConfig.siteName}
                  width={42}
                  height={36}
                />
              )}
              <div
                className={
                  isArchiveLayout
                    ? "text-sm sm:text-base font-bold whitespace-nowrap"
                    : // 高山市版: スマホの幅（md 未満）では字を小さくし、1行に収める。md 以上は前のまま
                      "text-base font-bold whitespace-nowrap md:text-xl md:whitespace-normal"
                }
              >
                {siteConfig.siteName}
              </div>
            </Link>
            {/* 高山市版: homeLayout に関係なく、PC（pc: 1000px 以上）では横並びのメニューを出す */}
            <DesktopNav dynamic={{ hasCommitteeReviews }} />
          </div>

          {/* Navigation */}
          {/* 高山市版: スマホの幅（md 未満）では、ボタンの間を詰め、外の余白を px-3 にして1行に収める。md 以上は前のまま */}
          <nav
            className="flex items-center space-x-1 md:space-x-2"
            aria-label="補助ナビゲーション"
          >
            {showDifficultySelector && (
              <DifficultySelector currentLevel={difficultyLevel} />
            )}
            {showInterviewActions && <InterviewHeaderActions />}
            {siteConfig.features.search && (
              <Link
                href={routes.search() as Route}
                aria-label="検索"
                className="p-2 text-mirai-text-muted hover:text-mirai-text transition-colors"
              >
                <Search className="size-5" />
              </Link>
            )}
            <div className="pc:hidden">
              <HamburgerMenu
                sessions={sessions}
                questionSessions={questionSessions}
                hasCommitteeReviews={hasCommitteeReviews}
              />
            </div>
          </nav>
        </div>
        {showSessionBar && (
          <SessionBillsBar
            sessions={sessionBar.sessions}
            pathname={pathname}
            mode={sessionBar.mode}
          />
        )}
      </div>
    </header>
  );
}
