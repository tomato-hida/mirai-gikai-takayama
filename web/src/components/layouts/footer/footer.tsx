"use client";

import type { Route } from "next";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { EXTERNAL_LINKS } from "@/config/external-links";
import { siteConfig } from "@/config/site.config";
import { isInterviewPage } from "@/lib/page-layout-utils";
import { routes } from "@/lib/routes";
import { policyLinks, primaryLinks } from "./footer.config";

/**
 * @param usagi 高山市版: フッターの波間からのぞく兎（サーバーで作って渡す。features/usagi）
 */
export function Footer({ usagi }: { usagi?: ReactNode }) {
  const pathname = usePathname();

  if (isInterviewPage(pathname)) {
    return null;
  }

  return (
    // 高山市版: 背景は青海波（globals.css の bg-seigaiha）。模様を重ねるため、前のグラデーション（bg-mirai-gradient）を1色の地に替えた
    <footer className="relative bg-seigaiha [--seigaiha-ground:#f6f2ea] [--wave:#cdd6e2] text-slate-900">
      <div className="mx-auto flex w-full max-w-[500px] flex-col items-center px-6 py-14 pb-20 text-center">
        {siteConfig.features.showTeamMiraiSection && <FooterLogoSection />}
        <FooterSiteNotice />
        <FooterPrimaryLinks />
        <FooterPolicies />
        {!siteConfig.features.showTeamMiraiSection && <FooterDisclaimer />}
        <FooterAttribution />
      </div>
      {usagi}
    </footer>
  );
}

function FooterLogoSection() {
  return (
    <div className="flex flex-col items-center text-center mb-9">
      <Link
        href={routes.home()}
        aria-label={`${siteConfig.siteName} トップページ`}
      >
        <Image
          src="/img/logo.svg"
          alt={siteConfig.siteName}
          width={150}
          height={128}
          className="h-auto"
        />
      </Link>
    </div>
  );
}

/**
 * 高山市版: どのページにも出す注意書き。リンクの並びより上に、画面に見える形で出す。
 * 文言を変えるときは、「AI で読む方へ」（features/ai-readers）と食い違わないようにすること。
 */
function FooterSiteNotice() {
  return (
    <div className="mb-7 flex flex-col gap-1 text-center text-[12px] leading-relaxed text-slate-700">
      {/* 1文を1行に。幅の広い画面では途中で折り返さない長さ。md 未満で1〜2文字だけ落ちる2つの文は、句の切れ目で折る */}
      <p>
        {"このサイトは、高山市・高山市議会の"}
        <br className="md:hidden" />
        {"公式サイトではありません。"}
      </p>
      <p>{"個人が公表資料から作ったまとめです。"}</p>
      <p>{"答弁は要約で、「可決」の札は認定・同意を含みます。"}</p>
      <p>
        {"正確な内容は、各ページの出典にある"}
        <br className="md:hidden" />
        {"市の資料で確かめてください。"}
      </p>
      <p>
        {"くわしくは「"}
        <Link
          href={routes.forAiReaders() as Route}
          className="underline underline-offset-2 transition-colors hover:text-slate-900"
        >
          AI で読む方へ
        </Link>
        {"」。"}
      </p>
    </div>
  );
}

function FooterPrimaryLinks() {
  return (
    <nav aria-label="主要リンク" className="w-full mb-5">
      <ul
        className="
      flex flex-col items-center gap-3 text-[14px] font-semibold text-slate-800
      md:flex-row md:justify-center md:gap-5
      "
      >
        {primaryLinks.map((link) => (
          <li key={link.label}>
            <Link
              href={link.href as Route}
              target={link.external ? "_blank" : undefined}
              rel={link.external ? "noreferrer" : undefined}
              className="transition-colors hover:text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
            >
              {link.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

function FooterPolicies() {
  return (
    <div className="flex flex-col items-center text-[12px] font-semibold text-slate-800 mb-5">
      <ul className="flex flex-wrap justify-center gap-x-2 gap-y-1">
        {policyLinks.map((policy, index) => (
          <li key={policy.label} className="flex items-center gap-2">
            <Link
              href={policy.href as Route}
              target={policy.external ? "_blank" : undefined}
              rel={policy.external ? "noreferrer" : undefined}
              className="transition-colors hover:text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
            >
              {policy.label}
            </Link>
            {index < policyLinks.length - 1 ? <span>｜</span> : null}
          </li>
        ))}
      </ul>
    </div>
  );
}

/**
 * 非公式運営時の免責表示。
 * 本家サービスとの混同を防ぐため、FORK_GUIDELINES で表示が required とされている文言。
 * 運営者の立場（議員・会派等の利益相反）を開示する場合は siteConfig.operator.disclosure に設定する。
 * @see FORK_GUIDELINES.md 5. 免責文言の表示
 */
function FooterDisclaimer() {
  return (
    <div className="mt-1 mb-3 flex flex-col gap-1 text-center text-[11px] text-slate-500">
      <p>これは政党チームみらいが運営しているものではありません</p>
      {siteConfig.additionalDisclaimers.map((text) => (
        <p key={text}>{text}</p>
      ))}
      {siteConfig.operator.disclosure && (
        <p>{siteConfig.operator.disclosure}</p>
      )}
    </div>
  );
}

/**
 * ソフトウェアの出典表示（高山市版で追加）。
 * 本家と地方議会版テンプレートの両方のリポジトリへリンクする。
 */
function FooterAttribution() {
  const linkClassName =
    "underline underline-offset-2 transition-colors hover:text-slate-900";
  return (
    <div className="flex flex-col gap-1 text-center text-[11px] leading-relaxed text-slate-600">
      {/* 「と」のあとで必ず改行する（幅の狭い画面では、それぞれの行の中で折れてもよい） */}
      <p>
        本サイトのソフトウェアは、チームみらいが公開する『みらい議会』（AGPL-3.0）と
        <br />
        その地方議会版テンプレートをもとにしています
      </p>
      <p className="flex flex-wrap justify-center gap-x-3">
        <a
          href={EXTERNAL_LINKS.UPSTREAM_REPO}
          target="_blank"
          rel="noreferrer"
          className={linkClassName}
        >
          みらい議会（team-mirai/mirai-gikai）
        </a>
        <a
          href={EXTERNAL_LINKS.TEMPLATE_REPO}
          target="_blank"
          rel="noreferrer"
          className={linkClassName}
        >
          地方議会版テンプレート（bakumon-mirai/local-mirai-gikai）
        </a>
      </p>
    </div>
  );
}
