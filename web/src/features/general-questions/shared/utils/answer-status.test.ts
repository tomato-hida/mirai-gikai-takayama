import { describe, expect, it } from "vitest";
import type { GeneralQuestionExchange, GeneralQuestionTopic } from "../types";
import { questionHasAnswers, sessionHasAnswers } from "./answer-status";

function topic(
  answerSummary: string,
  exchanges?: GeneralQuestionExchange[]
): GeneralQuestionTopic {
  return {
    title: "大項目",
    question_summary: "小項目",
    answer_summary: answerSummary,
    answerer_role: "",
    answerer_name: "",
    exchanges,
  };
}

const noticeOnly = { topics: [topic(""), topic("")] };
const withSummary = { topics: [topic(""), topic("答弁の要約")] };
const withExchange = {
  topics: [
    topic("", [
      { question: "小項目1", status: "empty", note: null, answers: [] },
      {
        question: "小項目2",
        status: "answered",
        note: null,
        answers: [
          { answerer_role: "市長", answer_summary: "答弁", kind: "main" },
        ],
      },
    ]),
  ],
};

describe("questionHasAnswers", () => {
  it("答弁が0件なら false（通告だけ）", () => {
    expect(questionHasAnswers(noticeOnly)).toBe(false);
    expect(questionHasAnswers({ topics: [] })).toBe(false);
  });

  it("小項目のやり取りがあっても、答弁が空なら false", () => {
    expect(
      questionHasAnswers({
        topics: [
          topic("", [
            { question: "小項目", status: "empty", note: null, answers: [] },
          ]),
        ],
      })
    ).toBe(false);
  });

  it("空白だけの答弁の要約は答弁に数えない", () => {
    expect(questionHasAnswers({ topics: [topic("　 ")] })).toBe(false);
  });

  it("大項目の答弁の要約が1件以上あれば true", () => {
    expect(questionHasAnswers(withSummary)).toBe(true);
  });

  it("小項目ごとの答弁が1件以上あれば true", () => {
    expect(questionHasAnswers(withExchange)).toBe(true);
  });
});

describe("sessionHasAnswers", () => {
  it("どの質問にも答弁が無ければ false", () => {
    expect(sessionHasAnswers([noticeOnly, noticeOnly])).toBe(false);
    expect(sessionHasAnswers([])).toBe(false);
  });

  it("答弁のある質問が1つでもあれば true", () => {
    expect(sessionHasAnswers([withSummary, withExchange])).toBe(true);
  });

  it("会期の中で混ざっているとき、会期は true、質問ごとには別々に判定する", () => {
    const questions = [noticeOnly, withExchange, noticeOnly];
    expect(sessionHasAnswers(questions)).toBe(true);
    expect(questions.map(questionHasAnswers)).toEqual([false, true, false]);
  });
});
