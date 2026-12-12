import { ChevronLeft } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { Container } from "@/components/layouts/container";
import { siteConfig } from "@/config/site.config";
import { SearchForm } from "@/features/search/client/components/search-form";
import { SearchResultTabs } from "@/features/search/client/components/search-result-tabs";
import { loadSearchResults } from "@/features/search/server/loaders/search-loader";
import { isSearchQueryTooLong } from "@/features/search/shared/utils/search-query-limit";
import { UsagiImage } from "@/features/usagi/shared/components/usagi-image";
import { isUsagiQuery } from "@/features/usagi/shared/usagi";
import { routes } from "@/lib/routes";

export const metadata: Metadata = {
  title: `検索 | ${siteConfig.siteName}`,
};

type Props = {
  searchParams: Promise<{ q?: string }>;
};

export default async function SearchPage({ searchParams }: Props) {
  if (!siteConfig.features.search) {
    notFound();
  }

  const { q } = await searchParams;
  const query = q?.trim() ?? "";
  // 高山市版: 長すぎる言葉は検索せず、案内を出す（DB への問い合わせが失敗して 500 になるのを防ぐ）
  const tooLong = isSearchQueryTooLong(query);
  const results = query && !tooLong ? await loadSearchResults(query) : null;
  const isArchiveLayout = siteConfig.homeLayout === "archive";
  // 高山市版: 兎にまつわる言葉のときだけ、結果の上に真向兎を出す（結果そのものは変えない）
  const showUsagi = isUsagiQuery(query);

  return (
    <Container className={isArchiveLayout ? "py-8" : "py-10"}>
      {isArchiveLayout && (
        <div className="mb-4">
          <Link
            href={routes.home()}
            className="inline-flex items-center gap-1 text-sm text-mirai-text-secondary hover:text-mirai-text"
          >
            <ChevronLeft className="w-4 h-4" />
            トップに戻る
          </Link>
        </div>
      )}
      <h1
        className={
          isArchiveLayout
            ? "font-rounded text-2xl font-bold text-mirai-text pc:text-3xl mb-6"
            : "text-2xl font-bold text-mirai-text mb-6"
        }
      >
        検索
      </h1>
      <Suspense>
        <SearchForm />
      </Suspense>
      <div className="mt-8">
        {showUsagi && (
          <div className="mb-6 flex justify-center">
            <UsagiImage size="large" className="h-auto w-[200px]" />
          </div>
        )}
        <SearchResultTabs
          key={query}
          query={query}
          results={results}
          tooLong={tooLong}
        />
      </div>
    </Container>
  );
}
