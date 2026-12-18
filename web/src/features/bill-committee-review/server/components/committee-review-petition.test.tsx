// @vitest-environment jsdom
/**
 * 請願の審査（令和5年6月の福祉文教 請願第1号）と委員長の問い（令和5年6月の総務環境 議第55号）の画面のテスト
 * （2026-12-18、令和5年 第11段階）。データは作りもの。請願者の名前は持たない（形で持てない）
 */
import "@testing-library/jest-dom/vitest";
import { render } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import type {
  CommitteeExchange,
  CommitteePetition,
  CommitteeReviewRecord,
} from "../../shared/types";
import {
  buildCommitteeReviewView,
  joinReiwaDates,
  PETITION_HEARING_NOTE,
} from "../../shared/utils/build-committee-review-view";
import { CommitteeReviewSection } from "./committee-review-section";

const P = "請願者（参考人）";
const I = "紹介議員";

function shinsaExchange(no: number): CommitteeExchange {
  return {
    no,
    questioner: "益田大輔",
    questioner_title: "委員",
    points: [],
    question: `審査の問い${no}`,
    question_is_quote: false,
    answers: [
      { role: I, speaker: "坂下美千代", summary: `紹介議員の答え${no}` },
    ],
    untouched: null,
  };
}

function petition(): CommitteePetition {
  return {
    result: "不採択",
    introducers: ["坂下美千代"],
    hearing: {
      date: "2023-06-14",
      opening: ["初めに、請願を議題とします。", "参考人招致を実施いたします。"],
      explanation: { role: P, summary: "説明の要約" },
      exchanges: [
        {
          no: 1,
          questioner: "倉田博之",
          questioner_title: "委員",
          question: "招致の問い1",
          answers: [{ role: P, summary: "請願者の答え1" }],
        },
        {
          no: 2,
          questioner: "倉田博之",
          questioner_title: "委員",
          question: "招致の問い2",
          answers: [
            {
              role: I,
              speaker: "坂下美千代",
              summary: "紹介議員の答え（招致）",
            },
          ],
        },
        {
          no: 3,
          questioner: "小井戸真人",
          questioner_title: "委員",
          question: "招致の問い3",
          answers: [{ role: P, summary: "請願者の答え3" }],
        },
      ],
      unanswered: [{ speaker: "益田大輔", speaker_is_member: true }],
      closing: ["以上で参考人招致を終了します。"],
    },
    ronten_more_statements: [
      { no: 1, speaker: "山腰恵一", summary: "2回目の発言1" },
    ],
    opening: ["本件については、請願文書表のとおりです。"],
    unanswered: [
      { speaker: "益田大輔", speaker_is_member: true },
      { speaker: "山腰恵一", speaker_is_member: true },
    ],
    close: "御質疑は尽きたようですので、以上で質疑を終わります。",
  };
}

function record(withPetition = true): CommitteeReviewRecord {
  return {
    committee_name: "福祉文教委員会",
    ronten_date: "2023-06-06",
    shinsa_dates: ["2023-06-16"],
    review: {
      joint_bills: ["請願第1号"],
      honkaigi_shitsugi: null,
      ronten_sources: ["1回目の言葉。", "2回目の言葉。"],
      ronten_rounds: [
        {
          date: "2023-06-06",
          bills: ["請願第1号"],
          honkaigi_shitsugi: null,
          sources: ["1回目の言葉。"],
        },
        {
          date: "2023-06-14",
          bills: ["請願第1号"],
          honkaigi_shitsugi: null,
          sources: ["2回目の言葉。"],
        },
      ],
      discussion: {
        held: true,
        quotes: ["委員間討議を行います。"],
        statements: [{ no: 1, speaker: "榎隆司", summary: "討議1" }],
        closing: "委員間討議を終了します。",
      },
      results: [
        "請願第１号を採択すべきものと決するに賛成の委員の起立を求めます。",
        "〔賛成者起立〕",
        "起立が少数ということで、請願第１号は不採択とすべきものと決しました。",
      ],
      result_kinds: ["不採択"],
      points: [],
      exchanges: [1, 2, 3].map(shinsaExchange),
      ...(withPetition ? { petition: petition() } : {}),
    },
  };
}

describe("請願の審査の画面", () => {
  it("頭のまとめの行：論点整理2回・参考人招致の数・審査・質疑（答えの無い問いを含む）・討議・結果。本会議の質疑の行は無い", () => {
    const v = buildCommitteeReviewView(record());
    expect(v.summaryLines).toEqual([
      "福祉文教委員会",
      "論点整理：2回（令和5年6月6日・14日）",
      "参考人招致：令和5年6月14日（請願者への問い 2、紹介議員への問い 1）",
      "審査：令和5年6月16日",
      "質疑：5問（答えたのは紹介議員）",
      "委員間討議：あり",
      "結果：不採択",
    ]);
  });

  it("塊は記録の日の順。採決の行は委員長の言葉を「」で、〔〕の行は字のまま", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[record()]} />
    );
    const text = container.textContent ?? "";
    const order = [
      "論点整理（令和5年6月6日）",
      "参考人招致（令和5年6月14日）",
      PETITION_HEARING_NOTE,
      "委員長：「初めに、請願を議題とします。」「参考人招致を実施いたします。」",
      "請願者（参考人）の説明の要約",
      "答えの無い発言",
      "委員長：「以上で参考人招致を終了します。」",
      "2回目の論点整理（令和5年6月14日）",
      "委員長：「2回目の言葉。」",
      "紹介議員への質疑（令和5年6月16日）",
      "質疑と答えの要約（記録の順）　5問",
      "答えの無い問い",
      "委員長：「御質疑は尽きたようですので、以上で質疑を終わります。」",
      "委員間討議の発言の要約",
      "採決",
      "「請願第１号を採択すべきものと決するに賛成の委員の起立を求めます。」",
    ];
    let at = -1;
    for (const x of order) {
      const i = text.indexOf(x, at + 1);
      expect(i, x).toBeGreaterThan(at);
      at = i;
    }
    expect(text).toContain("〔賛成者起立〕");
    expect(text).not.toContain("「〔賛成者起立〕」");
    expect(text).not.toContain("本会議の質疑");
  });

  it("答えの札：請願者は「請願者（参考人）」、紹介議員は「紹介議員　坂下美千代委員」。理事者の答弁と形で見分ける", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[record()]} />
    );
    const tones = container.querySelectorAll('[data-answer-tone="petition"]');
    // 招致の3つと審査の3つ
    expect(tones).toHaveLength(6);
    const labels = [...tones].map((x) => x.querySelector("p")?.textContent);
    expect(labels.filter((x) => x === P)).toHaveLength(2);
    expect(labels.filter((x) => x === `${I}　坂下美千代委員`)).toHaveLength(4);
    // 理事者の答弁の形（data-answer-tone の無い吹き出し）は無い
    expect(container.innerHTML).toContain("border-dashed");
  });

  it("請願の審査でない審査の HTML は、petition の項目を持たないとき前の形のまま（請願の札も点線も無い）", () => {
    const html = renderToStaticMarkup(
      <CommitteeReviewSection reviews={[record(false)]} />
    );
    expect(html).not.toContain("data-answer-tone");
    expect(html).not.toContain("参考人招致");
    expect(html).toContain("審査：令和5年6月16日");
  });

  it("日付を並べる：同じ年と月は2つ目から省く", () => {
    expect(joinReiwaDates(["2023-06-06", "2023-06-14"])).toBe(
      "令和5年6月6日・14日"
    );
    expect(joinReiwaDates(["2023-06-30", "2023-07-03"])).toBe(
      "令和5年6月30日・7月3日"
    );
  });
});

describe("委員長の問い（副委員長が進行している間に委員長が問いをした所）", () => {
  it("話し手の札は「車戸明良委員長」", () => {
    const r: CommitteeReviewRecord = {
      committee_name: "総務環境委員会",
      ronten_date: "2023-06-06",
      shinsa_dates: ["2023-06-16"],
      review: {
        joint_bills: ["議第55号"],
        honkaigi_shitsugi: null,
        ronten_sources: ["まとめ"],
        discussion: { held: false, quotes: [], statements: [], closing: null },
        results: [],
        points: [],
        exchanges: [
          {
            no: 1,
            questioner: "車戸明良",
            questioner_title: "委員長",
            points: [],
            question: "委員長の問い",
            question_is_quote: false,
            answers: [{ role: "総務課長", summary: "答弁" }],
            untouched: null,
          },
        ],
      },
    };
    const { container } = render(<CommitteeReviewSection reviews={[r]} />);
    expect(container.textContent).toContain("車戸明良委員長");
    expect(container.querySelector("[data-answer-tone]")).toBeNull();
  });
});
