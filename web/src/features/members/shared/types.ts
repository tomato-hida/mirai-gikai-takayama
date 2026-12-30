/**
 * 高山市版: 議員のページの生成物（members-data.generated.ts）の形。
 * 生成するのは takayama/scripts/convert_sessions.py（もとは takayama/data/members/members.json と委員会の審査）
 */

/** 会派（一般質問の通告の順序表の字）。sessions は、その会派で通告のある会期の slug（古い順）。通告の無い会期は入らない */
export type MemberParty = { party: string; sessions: string[] };

/** 議長・副議長だった期間（from は選挙の日、until は次の選挙の日。いまの人は null） */
export type MemberPresiding = {
  role: "議長" | "副議長";
  from: string;
  until: string | null;
};

/** 常任委員会の所属（正副委員長の報告の年ごと）。role は委員長・副委員長のとき */
export type MemberCommittee = {
  from: string;
  until: string | null;
  committee: string;
  role: "委員長" | "副委員長" | null;
};

/**
 * 委員会での問い（議案ごと。一括審査はまとまりで1つ）。
 * questions は、その議案でその議員がした問いの数（サイトの質疑の数と同じ数え方）。
 * hearing_questions は、請願の参考人招致での問いの数（質疑の数に入らない別の数）。
 * discussion は、委員間討議で発言したか。問いが0（questions・hearing_questions とも0）でも、委員間討議で発言した議案は入る
 */
export type MemberReview = {
  session: string;
  committee: string;
  bills: { id: string; number: string }[];
  questions: number;
  hearing_questions: number;
  discussion: boolean;
};

export type MemberEntry = {
  seat: number;
  name: string;
  /** 辞職の日（任期の途中で辞職した議員だけ。ほかは null）。理由は持たない */
  resigned_on: string | null;
  /** いまの会派（市の会派別名簿の字。party_roster の日の時点）。辞職した議員は null */
  party: string | null;
  /** 通告のときの会派（会期ごと） */
  parties: MemberParty[];
  presiding: MemberPresiding[];
  committees: MemberCommittee[];
  /** 会期の新しい順 → 委員会の順 → 議案番号の順 */
  reviews: MemberReview[];
};

/** いまの会派の出典：市の会派別名簿（PDF の写しは持たない。出典はリンク） */
export type MemberPartyRoster = {
  title: string;
  /** 名簿の「現在」の日（YYYY-MM-DD） */
  as_of: string;
  /** 名簿を置いてある市のページ */
  page_url: string;
  pdf_url: string;
};

export type MembersData = {
  term_label: string;
  party_roster: MemberPartyRoster;
  /** 議長だった期間に、その議員がした一般質問の数（変換が数える）。0 のときだけ断り書きの案B を出す */
  chair_general_questions: number;
  /** 委員会の審査が索引に入っている会期の slug（新しい順） */
  covered_sessions: string[];
  /** 問いの合計（会期ごとの質疑の数の合計と同じ） */
  exchange_total: number;
  /** 議席番号の順 */
  members: MemberEntry[];
};

/** DB から読む会期（公開側の会期の読み取りの形の一部） */
export type MemberSessionRow = {
  id: string;
  slug: string | null;
  name: string;
  start_date: string;
};

/** DB から読む一般質問（軽い列だけ。topics は読まない） */
export type MemberQuestionRow = {
  id: string;
  council_session_id: string;
  question_date: string | null;
  question_order: number;
  session_day: number;
  summary: string | null;
  questioner_party: string | null;
};

/** DB から読む議案（公開中のものだけ） */
export type MemberBillRow = {
  id: string;
  bill_number: string;
  name: string;
  council_session_id: string | null;
};
