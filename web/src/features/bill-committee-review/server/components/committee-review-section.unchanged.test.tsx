// @vitest-environment jsdom
/**
 * 討議をするかを起立で決めた所（proposal）・同じ日の理事者への言葉（conveyed）・話し手の肩書（speaker_title）を足す前と後で、
 * それを持たない審査の HTML が一字も変わらないことのテスト（2026-12-18、令和5年 第7段階 F）。
 * スナップショット（__snapshots__）は、足す前のコード（HEAD の committee-review-section.tsx・build-committee-review-view.ts・types.ts）で
 * 書いたもの。このテストのデータには、新しい項目を入れない。
 */
import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type {
  CommitteeExchange,
  CommitteeReviewRecord,
} from "../../shared/types";
import { CommitteeReviewSection } from "./committee-review-section";

function exchange(no: number): CommitteeExchange {
  return {
    no,
    questioner: no === 2 ? "西本泰輝" : "水野千惠子",
    questioner_title: no === 2 ? "副委員長" : "委員",
    points: no === 1 ? [1] : [],
    question: `問い${no}`,
    question_is_quote: false,
    answers: [{ role: "総務課長", summary: `答弁${no}` }],
    untouched:
      no === 1 ? { asked: ["はいか"], answered: ["考えている"] } : null,
    ...(no === 3
      ? { chair: [{ position: "before" as const, text: "委員長の言葉。" }] }
      : {}),
  };
}

function base(): CommitteeReviewRecord {
  return {
    committee_name: "福祉文教委員会",
    ronten_date: "2023-09-06",
    shinsa_dates: ["2023-09-15"],
    review: {
      joint_bills: ["議第84号"],
      honkaigi_shitsugi: "本会議における質疑はありませんでした。",
      ronten_sources: ["まとめ"],
      discussion: {
        held: true,
        quotes: ["それでは、これより委員間討議を行います。"],
        // 前からの会期の委員間討議（副委員長の発言でも speaker_title を持たない）
        statements: [
          { no: 1, speaker: "坂下美千代", summary: "討議1" },
          { chair: true, text: "討議の委員長の言葉。" },
          { no: 2, speaker: "水野千惠子", summary: "討議2" },
          { no: 3, speaker: "倉田博之", summary: "討議3" },
        ],
        closing: "御意見は尽きたようですので、委員間討議を終了します。",
      },
      results: ["起立により採決します。", "起立多数です。"],
      after: [],
      points: [
        {
          no: 1,
          text: "論点A",
          missing: null,
          count: 1,
          questioners: ["水野千惠子"],
          related: [],
        },
      ],
      other: { count: 2, questioners: ["西本泰輝", "水野千惠子"] },
      exchanges: [1, 2, 3].map(exchange),
    },
  };
}

/** 令和6年3月の議第39号の形（翌日の言葉あり。理事者への言葉・肩書は無い） */
function withAfterVote39(): CommitteeReviewRecord {
  const r = base();
  r.review.after_vote = {
    announced: ["採決の後、改めて協議を行います。"],
    opening: "決議についてを議題とします。",
    statements: [
      { no: 1, speaker: "倉田博之", speaker_is_member: true, summary: "発言1" },
      { chair: true, text: "委員長の言葉。" },
      {
        no: 2,
        speaker: "議会事務局長",
        speaker_is_member: false,
        summary: "発言2",
      },
      {
        no: 3,
        speaker: "水野千惠子",
        speaker_is_member: true,
        summary: "発言3",
      },
    ],
    decided: ["よろしいでしょうか。", "〔「異議なし」と呼ぶ者あり〕"],
    next_day: {
      date: "2024-03-22",
      words: [
        { role: "委員長", text: "申し上げます。" },
        { role: "市長", text: "取り組んでまいります。" },
      ],
    },
  };
  return r;
}

/** 委員間討議をしなかった議案（「省略します」の言葉。討議の塊は出ない） */
function notHeld(): CommitteeReviewRecord {
  const r = base();
  r.review.discussion = {
    held: false,
    quotes: ["申出がないようですので、委員間討議を省略します。"],
    statements: [],
    closing: null,
  };
  return r;
}

describe("新しい項目を持たない審査の HTML は、足す前と一字も同じ", () => {
  it.each([
    ["委員間討議あり", base],
    ["採決のあとの協議（議第39号の形）", withAfterVote39],
    ["委員間討議なし", notHeld],
  ])("%s", (_, make) => {
    const { container } = render(
      <CommitteeReviewSection reviews={[make()]} billNumber="議第84号" />
    );
    expect(container.innerHTML).toMatchSnapshot();
  });
});
