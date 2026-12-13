import type { Metadata, MetadataRoute } from "next";

/**
 * 高山市版: 検索エンジンに載せるかどうか（2026-12-13）
 *
 * 環境変数 NEXT_PUBLIC_SEARCH_INDEXING が "off" のときだけ「載せない」。
 * 無いとき・ほかの値のときは「載せる」。
 * NEXT_PUBLIC_ の値はビルドのときに埋め込まれるので、変えたらビルドし直す。
 */
export function isSearchIndexingEnabled(
  value: string | undefined = process.env.NEXT_PUBLIC_SEARCH_INDEXING
): boolean {
  return value !== "off";
}

/** robots.txt の中身。載せるときは全部を許し（/preview・/api は巡回しない）、サイトマップを書く。載せないときは全部を断る */
export function buildRobots(
  enabled: boolean,
  baseUrl: string
): MetadataRoute.Robots {
  if (!enabled) {
    return { rules: { userAgent: "*", disallow: "/" } };
  }
  const base = baseUrl.replace(/\/+$/, "");
  return {
    rules: { userAgent: "*", allow: "/", disallow: ["/preview", "/api"] },
    sitemap: `${base}/sitemap.xml`,
  };
}

/** layout.tsx のメタタグ（robots）。載せないときは noindex・nofollow */
export function buildRobotsMeta(enabled: boolean): Metadata["robots"] {
  if (!enabled) {
    return {
      index: false,
      follow: false,
      googleBot: { index: false, follow: false },
    };
  }
  return {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      "max-video-preview": -1,
      "max-image-preview": "large",
      "max-snippet": -1,
    },
  };
}
