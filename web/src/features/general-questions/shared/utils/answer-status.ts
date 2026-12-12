import type { GeneralQuestionTopic } from "../types";

/**
 * 高山市版: 答弁が入っているかの判定。
 * 会議録が公開される前の会期は通告（質問の項目）だけを入れるので、
 * 答弁が1つも無いものは「通告だけ」の文言に切り替える。
 */

type QuestionWithTopics = {
  topics: ReadonlyArray<
    Pick<GeneralQuestionTopic, "answer_summary" | "exchanges">
  >;
};

/** その質問に答弁が1つでも入っているか（大項目の答弁の要約、または小項目ごとの答弁） */
export function questionHasAnswers(question: QuestionWithTopics): boolean {
  return question.topics.some(
    (t) =>
      (t.answer_summary ?? "").trim() !== "" ||
      (t.exchanges ?? []).some((ex) => ex.answers.length > 0)
  );
}

/** その会期の質問のどれかに答弁が1つでも入っているか */
export function sessionHasAnswers(
  questions: ReadonlyArray<QuestionWithTopics>
): boolean {
  return questions.some(questionHasAnswers);
}
