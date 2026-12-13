import type { MetadataRoute } from "next";
import { loadSitemapInput } from "@/features/sitemap/server/load-sitemap-input";
import { buildSitemap } from "@/features/sitemap/shared/build-sitemap";

// 高山市版: もとの URL は本番の URL（NEXT_PUBLIC_WEB_URL。env.webUrl）だけ。VERCEL_URL は使わない。
// ビルドのときに DB を読まないよう、開くたびに作る（/llms.txt と同じ）
export const dynamic = "force-dynamic";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  return buildSitemap(await loadSitemapInput());
}
