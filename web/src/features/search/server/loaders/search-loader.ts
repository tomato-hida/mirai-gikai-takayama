import "server-only";
import { siteConfig } from "@/config/site.config";
import type {
  SearchResultGroup,
  SearchResults,
} from "../../shared/types/search-types";
import { isSearchQueryTooLong } from "../../shared/utils/search-query-limit";
import {
  searchBills,
  searchCommittees,
  searchGeneralQuestions,
} from "../repositories/search-repository";

const noResults = (): SearchResultGroup<never> => ({ total: 0, items: [] });

export async function loadSearchResults(query: string): Promise<SearchResults> {
  // 高山市版: 長すぎる言葉では DB に問い合わせない（画面の側でも止めている）
  if (isSearchQueryTooLong(query)) {
    return {
      bills: noResults(),
      questions: noResults(),
      committees: noResults(),
    };
  }
  const [bills, questions, committees] = await Promise.all([
    siteConfig.features.bills ? searchBills(query) : noResults(),
    siteConfig.features.generalQuestions
      ? searchGeneralQuestions(query)
      : noResults(),
    siteConfig.features.committeeMinutes ? searchCommittees(query) : [],
  ]);
  return {
    bills,
    questions,
    committees: { total: committees.length, items: committees },
  };
}
