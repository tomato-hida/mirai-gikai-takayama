"use client";

import "./globals.css";
import { ReadErrorView } from "@/components/read-error/read-error-view";
import { siteConfig } from "@/config/site.config";

/**
 * 高山市版: いちばん外の誤りの画面（2026-12-19。運用 第2段階）。
 * ページの見出し（generateMetadata）の読み取りが投げたときなどは、枠（layout）ごとここになる（番号は 500）。
 */
export default function GlobalError({
  error,
}: {
  error: Error & { digest?: string };
}) {
  return (
    <html lang="ja">
      <body>
        <p className="px-4 pt-6 text-center font-bold">{siteConfig.siteName}</p>
        <ReadErrorView error={error} />
      </body>
    </html>
  );
}
