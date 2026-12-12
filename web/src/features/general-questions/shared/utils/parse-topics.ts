import type {
  GeneralQuestionAnswer,
  GeneralQuestionExchange,
  GeneralQuestionTopic,
} from "../types";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function toStringOrEmpty(value: unknown): string {
  return typeof value === "string" ? value : "";
}

const EXCHANGE_STATUSES: GeneralQuestionExchange["status"][] = [
  "answered",
  "empty",
  "combined",
];

/**
 * 小項目ごとの「質問→答弁」（exchanges）を検証して正規化する（高山市版で追加）。
 * question が空の要素、answer_summary が空の答弁は除外する。
 */
export function parseExchanges(raw: unknown): GeneralQuestionExchange[] {
  if (!Array.isArray(raw)) return [];
  const result: GeneralQuestionExchange[] = [];
  for (const item of raw) {
    if (!isRecord(item) || typeof item.question !== "string") continue;
    const question = item.question.trim();
    if (question.length === 0) continue;
    const status = EXCHANGE_STATUSES.includes(
      item.status as GeneralQuestionExchange["status"]
    )
      ? (item.status as GeneralQuestionExchange["status"])
      : "answered";
    const answers: GeneralQuestionAnswer[] = [];
    if (Array.isArray(item.answers)) {
      for (const a of item.answers) {
        if (!isRecord(a)) continue;
        const summary = toStringOrEmpty(a.answer_summary).trim();
        if (summary.length === 0) continue;
        answers.push({
          answerer_role: toStringOrEmpty(a.answerer_role),
          answer_summary: summary,
          kind: a.kind === "re" ? "re" : "main",
        });
      }
    }
    result.push({
      question,
      status,
      note: typeof item.note === "string" ? item.note : null,
      answers,
    });
  }
  return result;
}

/**
 * `general_questions.topics` (jsonb) を取得境界で検証し、
 * `GeneralQuestionTopic[]` に正規化する。
 *
 * DB 側には要素の形状を縛る CHECK 制約が無いため、`null` や
 * `title` が空・非文字列の不正要素を除外して描画時の TypeError を防ぐ。
 */
export function parseGeneralQuestionTopics(
  raw: unknown
): GeneralQuestionTopic[] {
  if (!Array.isArray(raw)) return [];

  const result: GeneralQuestionTopic[] = [];

  for (const item of raw) {
    if (!isRecord(item) || typeof item.title !== "string") {
      continue;
    }
    const title = item.title.trim();
    if (title.length === 0) {
      continue;
    }

    const topic: GeneralQuestionTopic = {
      title,
      question_summary: toStringOrEmpty(item.question_summary),
      answer_summary: toStringOrEmpty(item.answer_summary),
      answerer_role: toStringOrEmpty(item.answerer_role),
      answerer_name: toStringOrEmpty(item.answerer_name),
    };

    if (typeof item.block_summary === "string") {
      topic.block_summary = item.block_summary;
    } else if (item.block_summary === null) {
      topic.block_summary = null;
    }

    // 高山市版: 小項目ごとの質問と答弁。中身のあるときだけ持たせる
    const exchanges = parseExchanges(item.exchanges);
    if (exchanges.length > 0) {
      topic.exchanges = exchanges;
    }

    result.push(topic);
  }

  return result;
}
