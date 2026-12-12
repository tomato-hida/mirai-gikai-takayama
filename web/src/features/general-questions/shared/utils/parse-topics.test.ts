import { describe, expect, it } from "vitest";
import { parseExchanges, parseGeneralQuestionTopics } from "./parse-topics";

describe("parseGeneralQuestionTopics", () => {
  it("正常なトピック配列をそのまま変換する", () => {
    const raw = [
      {
        title: "防災対策の強化",
        question_summary: "避難所の備蓄状況について質問",
        answer_summary: "今年度中に備蓄を拡充する",
        answerer_role: "市長",
        answerer_name: "山田太郎",
        block_summary: "備蓄を段階的に拡充予定",
      },
    ];

    expect(parseGeneralQuestionTopics(raw)).toEqual(raw);
  });

  it("配列以外の入力は空配列を返す", () => {
    expect(parseGeneralQuestionTopics(null)).toEqual([]);
    expect(parseGeneralQuestionTopics(undefined)).toEqual([]);
    expect(parseGeneralQuestionTopics("invalid")).toEqual([]);
    expect(parseGeneralQuestionTopics({ title: "not-array" })).toEqual([]);
  });

  it("null・プリミティブ・title欠損などの不正要素を除外し正常要素だけ残す", () => {
    const raw = [
      null,
      undefined,
      "string-item",
      123,
      [],
      {},
      { title: 123 },
      { title: "   " },
      {
        title: "子育て支援",
        question_summary: "保育所の待機児童対策",
        answer_summary: "定員を増やす方針",
        answerer_role: "福祉部長",
        answerer_name: "佐藤花子",
      },
    ];

    expect(parseGeneralQuestionTopics(raw)).toEqual([
      {
        title: "子育て支援",
        question_summary: "保育所の待機児童対策",
        answer_summary: "定員を増やす方針",
        answerer_role: "福祉部長",
        answerer_name: "佐藤花子",
      },
    ]);
  });

  it("文字列フィールドが欠損または非文字列なら空文字にフォールバックする", () => {
    const raw = [
      {
        title: "交通インフラ",
        question_summary: null,
        answer_summary: 42,
        answerer_role: undefined,
        answerer_name: ["配列"],
        block_summary: null,
      },
    ];

    expect(parseGeneralQuestionTopics(raw)).toEqual([
      {
        title: "交通インフラ",
        question_summary: "",
        answer_summary: "",
        answerer_role: "",
        answerer_name: "",
        block_summary: null,
      },
    ]);
  });

  it("block_summary が文字列でも null でもない場合は省略する", () => {
    const raw = [
      {
        title: "環境政策",
        block_summary: 999,
      },
    ];

    const parsed = parseGeneralQuestionTopics(raw);
    expect(parsed).toHaveLength(1);
    expect("block_summary" in parsed[0]).toBe(false);
  });
});

// 高山市版: 小項目ごとの質問と答弁（exchanges）
describe("parseExchanges", () => {
  it("正常な exchanges をそのまま変換する", () => {
    const raw = [
      {
        question: "市における死亡者数の推移をどのように見込んでいるのか",
        status: "answered",
        note: null,
        answers: [
          {
            answerer_role: "市民福祉部長",
            answer_summary: "横ばいの状態が続くと見込んでいる。",
            kind: "main",
          },
          {
            answerer_role: "市長",
            answer_summary: "引き続き連携していく。",
            kind: "re",
          },
        ],
      },
    ];
    expect(parseExchanges(raw)).toEqual(raw);
  });

  it("配列以外は空配列", () => {
    expect(parseExchanges(null)).toEqual([]);
    expect(parseExchanges({ question: "x" })).toEqual([]);
  });

  it("question が空の要素と、answer_summary が空の答弁を除外する", () => {
    const raw = [
      { question: "  ", answers: [] },
      {
        question: "質問",
        answers: [
          { answerer_role: "市長", answer_summary: "  " },
          { answerer_role: "市長", answer_summary: "答えた。" },
        ],
      },
    ];
    expect(parseExchanges(raw)).toEqual([
      {
        question: "質問",
        status: "answered",
        note: null,
        answers: [
          { answerer_role: "市長", answer_summary: "答えた。", kind: "main" },
        ],
      },
    ]);
  });

  it("不明な status は answered、不明な kind は main にする", () => {
    const result = parseExchanges([
      {
        question: "質問",
        status: "unknown",
        answers: [
          { answerer_role: "市長", answer_summary: "答えた。", kind: "x" },
        ],
      },
    ]);
    expect(result[0].status).toBe("answered");
    expect(result[0].answers[0].kind).toBe("main");
  });

  it("empty・combined の小項目は答弁が無くても note とともに残す", () => {
    const result = parseExchanges([
      {
        question: "質問",
        status: "empty",
        note: "会議録に該当のやり取りが見当たりません。",
        answers: [],
      },
    ]);
    expect(result).toEqual([
      {
        question: "質問",
        status: "empty",
        note: "会議録に該当のやり取りが見当たりません。",
        answers: [],
      },
    ]);
  });
});

describe("parseGeneralQuestionTopics と exchanges", () => {
  it("exchanges があれば topic に付け、無ければ付けない", () => {
    const base = {
      title: "多死社会を見据えた市の役割について",
      question_summary: "q",
      answer_summary: "",
      answerer_role: "",
      answerer_name: "",
    };
    const withEx = parseGeneralQuestionTopics([
      {
        ...base,
        exchanges: [{ question: "質問", status: "answered", answers: [] }],
      },
    ]);
    expect(withEx[0].exchanges).toHaveLength(1);
    const without = parseGeneralQuestionTopics([base]);
    expect(without[0]).not.toHaveProperty("exchanges");
  });
});
