// フォントは Fontsource のパッケージから読み、同じサイトから配る（2026-12-04）。
// next/font/google はビルドと pnpm dev のたびに Google へ取りに行くのでやめた。
// CSS 変数（--font-geist-sans・--font-geist-mono）は globals.css の :root で定める。
import "@fontsource-variable/geist/wght.css";
import "@fontsource-variable/geist-mono/wght.css";
import type { Metadata } from "next";
import NextTopLoader from "nextjs-toploader";
import type { ReactNode } from "react";
import "./globals.css";
import { Toaster } from "@/components/ui/sonner";
import { siteConfig } from "@/config/site.config";

const isDev = process.env.NODE_ENV === "development";

export const metadata: Metadata = {
  title: `${siteConfig.siteName} Admin`,
  description: `${siteConfig.siteName}の管理者向けダッシュボード`,
  icons: {
    icon: isDev
      ? "/icons/pwa/icon_dev_192_v3.png"
      : "/icons/pwa/icon_android_192.png",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: ReactNode;
}>) {
  return (
    <html lang="ja">
      <body className="antialiased">
        <NextTopLoader
          color="#3b82f6"
          initialPosition={0.08}
          crawlSpeed={200}
          height={3}
          crawl={true}
          showSpinner={false}
          easing="ease"
          speed={200}
        />
        {children}
        <Toaster />
      </body>
    </html>
  );
}
