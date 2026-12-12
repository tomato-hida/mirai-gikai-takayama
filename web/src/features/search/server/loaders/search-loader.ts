import "server-only";
import { siteConfig } from "@/config/site.config";
import type { SearchResults } from "../../shared/types/search-types";
import { isSearchQueryTooLong } from "../../shared/utils/search-query-limit";
import {
  searchBills,
  searchCommittees,
  searchGeneralQuestions,
} from "../repositories/search-repository";

export async function loadSearchResults(query: string): Promise<SearchResults> {
  // 高山市版: 長すぎる言葉では DB に問い合わせない（画面の側でも止めている）
  if (isSearchQueryTooLong(query)) {
    return { bills: [], questions: [], committees: [] };
  }
  const [bills, questions, committees] = await Promise.all([
    siteConfig.features.bills ? searchBills(query) : Promise.resolve([]),
    siteConfig.features.generalQuestions
      ? searchGeneralQuestions(query)
      : Promise.resolve([]),
    siteConfig.features.committeeMinutes
      ? searchCommittees(query)
      : Promise.resolve([]),
  ]);
  return { bills, questions, committees };
}
