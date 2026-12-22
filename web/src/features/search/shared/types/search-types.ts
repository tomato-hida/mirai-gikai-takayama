export type SearchTab = "all" | "bills" | "questions" | "committees";

export type BillSearchResult = {
  id: string;
  /** 議案番号（例: 「議第75号」）。未設定は空文字 */
  billNumber: string;
  title: string;
  summary: string | null;
  session: string;
  publishedAt: string | null;
  tags: string[];
  /** 高山市版: 委員会の質疑の数（委員会の審査がある議案だけ。カードの札に使う） */
  committeeQuestionCount?: number;
};

export type QuestionSearchResult = {
  id: string;
  questioner: string;
  topics: string[];
  summary: string | null;
  session: string;
};

export type CommitteeSearchResult = {
  id: string;
  committeeName: string;
  committeeSlug: string;
  title: string;
  summary: string | null;
  meetingDate: string;
  matchedTopics: string[];
};

/** 高山市版: 当たった件数の全部（total）と、そのうち画面に出すもの（items） */
export type SearchResultGroup<T> = {
  total: number;
  items: T[];
};

export type SearchResults = {
  bills: SearchResultGroup<BillSearchResult>;
  questions: SearchResultGroup<QuestionSearchResult>;
  committees: SearchResultGroup<CommitteeSearchResult>;
};
