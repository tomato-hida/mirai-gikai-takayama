import type { MetadataRoute } from "next";
import { env } from "@/lib/env";
import { buildRobots, isSearchIndexingEnabled } from "@/lib/search-indexing";

// 高山市版: 検索エンジンに載せるかどうかは NEXT_PUBLIC_SEARCH_INDEXING（"off" のときだけ載せない）
export default function robots(): MetadataRoute.Robots {
  return buildRobots(isSearchIndexingEnabled(), env.webUrl);
}
