/** 小項目への答弁の要約（高山市版で追加）。kind: re は通告にない再質問への答弁 */
export type GeneralQuestionAnswer = {
  answerer_role: string;
  answer_summary: string;
  kind: "main" | "re";
};

/**
 * 大項目の中の、小項目ごとの「質問→答弁」（高山市版で追加）。
 * status: empty は会議録に該当のやり取りが見当たらない小項目、
 * combined はほかの小項目の答弁でまとめて答えている小項目（note で案内）。
 */
export type GeneralQuestionExchange = {
  question: string;
  status: "answered" | "empty" | "combined";
  note: string | null;
  answers: GeneralQuestionAnswer[];
};

export type GeneralQuestionTopic = {
  title: string;
  question_summary: string;
  answer_summary: string;
  answerer_role: string;
  answerer_name: string;
  block_summary?: string | null;
  /** 小項目ごとの質問と答弁。無ければ従来どおり question_summary／answer_summary を出す */
  exchanges?: GeneralQuestionExchange[];
};

/** 代表質問（会派を代表して行う質問）と一般質問の別 */
export type QuestionType = "general" | "representative";

export type GeneralQuestion = {
  id: string;
  council_session_id: string;
  question_type: string;
  questioner_name: string;
  questioner_party: string | null;
  questioner_number: number | null;
  session_day: number;
  /** 質問した日（"2026-09-15"）。高山市版で追加。無いデータでは null か未設定 */
  question_date?: string | null;
  question_order: number;
  summary: string | null;
  topics: GeneralQuestionTopic[];
  source_url: string | null;
  publish_status: string;
  created_at: string;
  updated_at: string;
};
