import type { QuestionType } from "../types";

const QUESTION_TYPE_LABELS: Record<QuestionType, string> = {
  general: "一般質問",
  representative: "代表質問",
};

/** 質問種別の表示ラベル。未知の値が来ても一般質問として扱う */
export function questionTypeLabel(questionType: string | null): string {
  if (questionType === "representative") {
    return QUESTION_TYPE_LABELS.representative;
  }
  return QUESTION_TYPE_LABELS.general;
}

/** 「代表質問・第5日・1番目」のようなカード用のメタ表記 */
export function questionMetaLabel(
  questionType: string | null,
  sessionDay: number,
  questionOrder: number
): string {
  return `${questionTypeLabel(questionType)}・第${sessionDay}日・${questionOrder}番目`;
}

/**
 * 高山市版: 会期の質問のページの見出しに使う呼び名。
 * 代表質問が1件でもあれば「代表質問・一般質問」、無ければ「一般質問」。
 */
export function sessionQuestionsHeading(
  questions: ReadonlyArray<{ question_type: string | null }>
): string {
  return questions.some((q) => q.question_type === "representative")
    ? "代表質問・一般質問"
    : "一般質問";
}
