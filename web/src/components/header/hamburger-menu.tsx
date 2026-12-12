"use client";

import { Menu } from "lucide-react";
import type { Route } from "next";
import Link from "next/link";
import { buildPcNavItems } from "@/components/layouts/navigation/nav-items";
import { Button } from "@/components/ui/button";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { siteConfig } from "@/config/site.config";
import type { CouncilSession } from "@/features/council-sessions/shared/types";
import { routes } from "@/lib/routes";
import { planMenuSessions } from "./session-bar-plan";

interface HamburgerMenuProps {
  sessions: CouncilSession[];
  /** 高山市版: 一般質問が入っている会期（新しい順） */
  questionSessions: CouncilSession[];
  /** 高山市版: 委員会の審査が1件以上あるか（あればメニューに「委員会」） */
  hasCommitteeReviews?: boolean;
}

export function HamburgerMenu({
  sessions,
  questionSessions,
  hasCommitteeReviews = false,
}: HamburgerMenuProps) {
  const isArchiveLayout = siteConfig.homeLayout === "archive";
  const sessionsWithSlug = sessions.filter((s) => s.slug);
  // 高山市版: 3本線の中の議案一覧は新しい順に3つまで。残りは会期の一覧へ
  const menuPlan = planMenuSessions(sessionsWithSlug.length);
  // 高山市版: 「一般質問」の欄も同じ決まり（新しい順に3つまで、残りは会期の一覧へ）
  const questionSessionsWithSlug = questionSessions.filter((s) => s.slug);
  const questionMenuPlan = planMenuSessions(questionSessionsWithSlug.length);
  const navItems = buildPcNavItems(
    siteConfig.features,
    siteConfig.executiveTitle,
    { hasCommitteeReviews }
  );

  return (
    <Popover>
      <PopoverTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          className="h-10 w-10"
          aria-label="メニューを開く"
        >
          <Menu className="h-5 w-5" />
        </Button>
      </PopoverTrigger>
      {/* 高山市版: 低い画面でもはみ出さないよう、高さを画面の残りまでにして中を縦に送る */}
      <PopoverContent
        className="w-56 max-h-[calc(var(--radix-popover-content-available-height)-16px)] overflow-y-auto"
        align="end"
      >
        <div className="flex flex-col gap-3">
          {navItems.length > 1 && (
            // 高山市版: PC ではヘッダーに横並びのメニューがあるので、homeLayout に関係なく隠す
            <ul className="flex flex-col divide-y divide-mirai-border pc:hidden">
              {navItems.map((item) => (
                <li key={item.href}>
                  <Link
                    href={item.href as Route}
                    className="block px-1 py-2 text-sm font-medium text-mirai-text hover:text-primary-accent transition-colors"
                  >
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          )}

          {!isArchiveLayout &&
            siteConfig.features.bills &&
            sessionsWithSlug.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-mirai-text-muted mb-1">
                  議案一覧
                </p>
                <ul className="flex flex-col gap-1">
                  {sessionsWithSlug.slice(0, menuPlan.shown).map((session) => (
                    <li key={session.id}>
                      <Link
                        href={routes.sessionBills(session.slug ?? "") as Route}
                        className="block text-sm py-1 hover:underline"
                      >
                        {session.name}の議案一覧
                      </Link>
                    </li>
                  ))}
                  {menuPlan.rest > 0 && (
                    <li>
                      <Link
                        href={routes.sessions() as Route}
                        className="block text-sm py-1 hover:underline"
                      >
                        ほか{menuPlan.rest}件の会期を見る
                      </Link>
                    </li>
                  )}
                </ul>
              </div>
            )}

          {!isArchiveLayout &&
            siteConfig.features.generalQuestions &&
            questionSessionsWithSlug.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-mirai-text-muted mb-1">
                  一般質問
                </p>
                <ul className="flex flex-col gap-1">
                  {questionSessionsWithSlug
                    .slice(0, questionMenuPlan.shown)
                    .map((session) => (
                      <li key={session.id}>
                        <Link
                          href={
                            routes.sessionQuestions(session.slug ?? "") as Route
                          }
                          className="block text-sm py-1 hover:underline"
                        >
                          {session.name}の一般質問
                        </Link>
                      </li>
                    ))}
                  {questionMenuPlan.rest > 0 && (
                    <li>
                      <Link
                        href={routes.sessions() as Route}
                        className="block text-sm py-1 hover:underline"
                      >
                        ほか{questionMenuPlan.rest}件の会期を見る
                      </Link>
                    </li>
                  )}
                </ul>
              </div>
            )}
        </div>
      </PopoverContent>
    </Popover>
  );
}
