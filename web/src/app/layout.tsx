// フォントは Fontsource のパッケージから読み、同じサイトから配る（2026-12-04）。
// next/font/google はビルドと pnpm dev のたびに Google へ取りに行き、時々落ちていた
// （Code Check の #45・#54）。小分け（unicode-range）はパッケージの CSS のまま。
// CSS 変数（--font-noto-sans-jp ほか）は globals.css の :root で定める。
import "@fontsource-variable/noto-sans-jp/wght.css";
import "@fontsource-variable/lexend-giga/wght.css";
// 見出し用の丸ゴシック（.font-rounded を付けた見出し等に限定）。weight は 700 のみ。
import "@fontsource/zen-maru-gothic/700.css";
import "./globals.css";
import type { Metadata, Viewport } from "next";
import NextTopLoader from "nextjs-toploader";
import type { ReactNode } from "react";
import { brandColors } from "@/config/brand";
import { siteConfig } from "@/config/site.config";
import { env } from "@/lib/env";
import {
  buildRobotsMeta,
  isSearchIndexingEnabled,
} from "@/lib/search-indexing";

const isDev = process.env.NODE_ENV === "development";
const ogImage = {
  url: "/ogp.jpg",
  width: 1200,
  height: 630,
  alt: `${siteConfig.siteName}のOGPイメージ`,
};

export const metadata: Metadata = {
  metadataBase: new URL(env.webUrl),
  title: siteConfig.siteName,
  description: siteConfig.siteDescription,
  keywords: [...siteConfig.keywords],
  icons: {
    icon: isDev
      ? "/icons/pwa/icon_dev_192_v3.png"
      : "/icons/pwa/icon_android_192.png",
    apple: "/icons/pwa/icon_ios.png",
  },
  manifest: "/manifest.json",
  openGraph: {
    title: siteConfig.siteName,
    description: siteConfig.siteDescription,
    images: [ogImage],
    siteName: siteConfig.siteName,
  },
  twitter: {
    card: "summary_large_image",
    title: siteConfig.siteName,
    description: siteConfig.siteDescription,
    images: [ogImage.url],
  },
  // 高山市版: NEXT_PUBLIC_SEARCH_INDEXING が "off" のときだけ noindex・nofollow（src/lib/search-indexing.ts）
  robots: buildRobotsMeta(isSearchIndexingEnabled()),
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
  /** globals.css の --primary と揃えること（FORK_GUIDELINES 4. カラーテーマの変更） */
  themeColor: "#7a4b32",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: ReactNode;
}>) {
  return (
    <html lang="ja">
      <body className="font-sans antialiased bg-mirai-surface-light">
        <NextTopLoader showSpinner={false} color={brandColors.primary} />
        {children}
      </body>
    </html>
  );
}
