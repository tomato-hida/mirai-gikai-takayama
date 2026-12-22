"use client";

import type { Route } from "next";
import Link from "next/link";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import type { CouncilSession } from "@/features/council-sessions/shared/types";
import { routes } from "@/lib/routes";
import { cn } from "@/lib/utils";
import {
  planSessionBar,
  SESSION_BAR_BREAKPOINTS,
  type SessionBarBreakpoint,
} from "./session-bar-plan";
import type { SessionBarMode } from "./session-bar-mode";

/**
 * 高山市版: ヘッダーの2段目。会期ごとの議案一覧への入口を、新しい順に横に並べる
 * （ブックマークバーの形）。pc:（1000px）以上でだけ出す。
 * 並べる数は幅の区切りごとに決め（session-bar-plan.ts）、超える分は「ほか○件 ▾」にまとめる。
 * 一般質問のページでは、一般質問が入っている会期だけを並べ、押した先を一般質問にする。
 * 委員会の審査の一覧のページでは、委員会の審査が入っている会期だけを並べ、押した先を委員会の一覧にする
 * （どの段にするかは session-bar-mode.ts）。
 */

type Props = {
  /** 新しい順に並んだ、slug のある会期 */
  sessions: (CouncilSession & { slug: string })[];
  pathname: string;
  /** 議案の段か、一般質問の段か、委員会の段か */
  mode: SessionBarMode;
};

const MODE_TEXT: Record<
  SessionBarMode,
  { heading: string; ariaLabel: string; href: (slug: string) => string }
> = {
  bills: {
    heading: "議案",
    ariaLabel: "会期ごとの議案一覧",
    href: routes.sessionBills,
  },
  questions: {
    heading: "一般質問",
    ariaLabel: "会期ごとの一般質問",
    href: routes.sessionQuestions,
  },
  committees: {
    heading: "委員会",
    ariaLabel: "会期ごとの委員会の審査",
    href: routes.sessionCommitteeReviews,
  },
};

// Tailwind はクラス名をそのまま探すので、組み立てずに書いておく
const SHOW_AT: Record<SessionBarBreakpoint, string> = {
  pc: "pc:block",
  pcm: "pcm:block",
  pcl: "pcl:block",
};
const HIDE_AT: Record<SessionBarBreakpoint, string> = {
  pc: "pc:hidden",
  pcm: "pcm:hidden",
  pcl: "pcl:hidden",
};
// 「ほか○件」は、その幅の区切りの間だけ出す
const MORE_ONLY_AT: Record<SessionBarBreakpoint, string> = {
  pc: "hidden pc:block pcm:hidden",
  pcm: "hidden pcm:block pcl:hidden",
  pcl: "hidden pcl:block",
};

const pillClass = (isActive: boolean) =>
  cn(
    "block rounded-full px-4 py-2.5 text-sm whitespace-nowrap transition-colors",
    isActive
      ? "bg-archive-pill-bg text-archive-pill-text font-medium"
      : "text-mirai-text hover:bg-archive-surface-tint"
  );

/** /sessions/<slug>/ 以下のページなら、その slug を返す */
export function getCurrentSessionSlug(pathname: string): string | null {
  const match = pathname.match(/^\/sessions\/([^/]+)(?:\/|$)/);
  return match ? decodeURIComponent(match[1]) : null;
}

export function SessionBillsBar({ sessions, pathname, mode }: Props) {
  const { heading, ariaLabel, href } = MODE_TEXT[mode];
  const currentSlug = getCurrentSessionSlug(pathname);
  const plans = Object.fromEntries(
    SESSION_BAR_BREAKPOINTS.map((bp) => [
      bp,
      planSessionBar(sessions.length, bp),
    ])
  ) as Record<SessionBarBreakpoint, ReturnType<typeof planSessionBar>>;

  return (
    <nav
      className="hidden pc:flex items-center gap-4 h-12 border-t border-mirai-border"
      aria-label={ariaLabel}
    >
      <span className="text-sm font-bold whitespace-nowrap">{heading}</span>
      <ul className="flex items-center gap-1">
        {sessions.map((session, index) => {
          const isActive = session.slug === currentSlug;
          return (
            <li
              key={session.id}
              className={cn(
                "hidden",
                SESSION_BAR_BREAKPOINTS.map((bp) =>
                  index < plans[bp].shown ? SHOW_AT[bp] : HIDE_AT[bp]
                )
              )}
            >
              <Link
                href={href(session.slug) as Route}
                aria-current={isActive ? "page" : undefined}
                className={pillClass(isActive)}
              >
                {session.name}
              </Link>
            </li>
          );
        })}
        {SESSION_BAR_BREAKPOINTS.map((bp) => {
          const { shown, rest } = plans[bp];
          if (rest === 0) return null;
          return (
            <li key={`more-${bp}`} className={MORE_ONLY_AT[bp]}>
              <Popover>
                <PopoverTrigger asChild>
                  <button type="button" className={pillClass(false)}>
                    ほか{rest}件 ▾
                  </button>
                </PopoverTrigger>
                {/* 会期が増えても画面からはみ出さないよう、高さを画面の残りまでにする。
                    会期の並びだけを中で送り、「会期の一覧」はいつも下に見せる */}
                <PopoverContent
                  className="flex w-auto max-h-[calc(var(--radix-popover-content-available-height)-16px)] flex-col p-2"
                  align="start"
                >
                  <ul className="flex min-h-0 flex-col gap-1 overflow-y-auto">
                    {sessions.slice(shown).map((session) => {
                      const isActive = session.slug === currentSlug;
                      return (
                        <li key={session.id}>
                          <Link
                            href={href(session.slug) as Route}
                            aria-current={isActive ? "page" : undefined}
                            className={pillClass(isActive)}
                          >
                            {session.name}
                          </Link>
                        </li>
                      );
                    })}
                  </ul>
                  <div className="mt-1 shrink-0 border-t border-mirai-border pt-1">
                    <Link
                      href={routes.sessions() as Route}
                      className="block px-4 py-2.5 text-sm text-mirai-text hover:underline"
                    >
                      会期の一覧
                    </Link>
                  </div>
                </PopoverContent>
              </Popover>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
