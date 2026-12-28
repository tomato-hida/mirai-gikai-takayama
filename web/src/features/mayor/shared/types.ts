/** 高山市版: 市長の答弁のページ（/mayor）の型。中身は convert_sessions.py の build_mayor_index が作る */

export type MayorQuestion = {
  /** 一般質問の id（seed の id と同じ） */
  id: string;
  date: string;
  order: number;
  questioner: string;
  /** 市長の答弁がある大項目だけ */
  topics: {
    title: string;
    /** re：再質問への答弁。others：同じ問いに、市長のほかの人も続けて答えている */
    answers: { summary: string; re: boolean; others: boolean }[];
  }[];
};

/** 委員会の問い1つと、その問いへの市長の答弁（問いの字は議案のページと同じ） */
export type MayorCommitteeExchange = {
  questioner: string;
  questioner_title: "委員" | "副委員長" | "委員長";
  question: string;
  question_is_quote: boolean;
  /** 2つ以上あっても、問いは1回だけ出す */
  answers: string[];
  /** 同じ問いに、市長のほかの人も答えている */
  others: boolean;
  /** 連合審査会だけ：問いをした委員の委員会 */
  questioner_committee?: string;
  /** 一括審査で、どの議案についての問いかの札があるものだけ */
  about_bills?: { bills: string[]; labels: Record<string, string> };
};

export type MayorReview = {
  committee: string;
  /** 審査の日 */
  dates: string[];
  /** 一括審査は、まとまりの議案を全部 */
  bills: { id: string; number: string; name: string }[];
  exchanges: MayorCommitteeExchange[];
};

export type MayorSession = {
  slug: string;
  /** loaded：答弁が入っている／pending：通告だけ／none：通告が無い */
  question_state: "loaded" | "pending" | "none";
  question_answers: number;
  /** loaded：付託された議案の審査が全部入っている／partial：一部だけ／pending：まだ／none：付託された議案が無い */
  committee_state: "loaded" | "partial" | "pending" | "none";
  referred_bills: number;
  reviewed_bills: number;
  committee_answers: number;
  questions: MayorQuestion[];
  reviews: MayorReview[];
};

export type MayorData = {
  /** 会期の新しい順 */
  sessions: MayorSession[];
};
