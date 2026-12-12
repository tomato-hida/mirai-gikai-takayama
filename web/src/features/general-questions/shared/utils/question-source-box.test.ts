import { describe, expect, it } from "vitest";
import {
  buildQuestionSourceBox,
  MINUTES_LINK_LABEL,
  NOTE_WITH_ANSWERS,
  NOTE_WITH_ANSWERS_NO_SOURCE,
  NOTE_WITHOUT_ANSWERS,
  NOTICE_LINK_LABEL,
} from "./question-source-box";

const base = {
  councilName: "高山市議会",
  sessionName: "令和8年第5回定例会（9月定例会）",
  sourceUrl: "https://www.city.takayama.lg.jp/notice.pdf#page=3",
  minutesSearchUrl: "https://ssp.kaigiroku.net/tenant/takayama/pg/index.html",
  councilBaseUrl: "https://www.city.takayama.lg.jp/gikai/index.html",
};

describe("buildQuestionSourceBox", () => {
  it("答弁があるとき：通告書と会議録の出典、リンク2つ", () => {
    const box = buildQuestionSourceBox({ ...base, hasAnswers: true });
    expect(box).toEqual({
      note: "質問の項目は、議会が公表した通告によります。答弁は、会議録をもとに、答弁した人が述べたことを要約したものです。正確な発言は、会議録で確かめてください。",
      sourceLine:
        "出典：高山市議会 令和8年第5回定例会（9月定例会） 一般質問通告書、会議録",
      links: [
        { href: base.sourceUrl, label: "一般質問通告書を見る" },
        { href: base.minutesSearchUrl, label: "会議録検索システムを見る" },
      ],
    });
  });

  it("答弁が無いとき：通告書だけの出典、リンク1つ", () => {
    const box = buildQuestionSourceBox({ ...base, hasAnswers: false });
    expect(box?.note).toBe(
      "質問の項目は、議会が公表した通告によります。答弁は、会議録が公開されたあとに掲載します。"
    );
    expect(box?.sourceLine).toBe(
      "出典：高山市議会 令和8年第5回定例会（9月定例会） 一般質問通告書"
    );
    expect(box?.links).toEqual([
      { href: base.sourceUrl, label: NOTICE_LINK_LABEL },
    ]);
  });

  it("会議録検索システムの URL が空なら、答弁があってもリンク2を出さない", () => {
    const box = buildQuestionSourceBox({
      ...base,
      hasAnswers: true,
      minutesSearchUrl: null,
    });
    expect(box?.note).toBe(NOTE_WITH_ANSWERS);
    expect(box?.sourceLine).toBe(
      "出典：高山市議会 令和8年第5回定例会（9月定例会） 一般質問通告書、会議録"
    );
    expect(box?.links.map((l) => l.label)).toEqual([NOTICE_LINK_LABEL]);
    expect(box?.links.map((l) => l.label)).not.toContain(MINUTES_LINK_LABEL);
  });

  it("出典の URL が無い質問は、前のまま（説明の文と公式サイトのリンクだけ）", () => {
    expect(
      buildQuestionSourceBox({ ...base, hasAnswers: true, sourceUrl: null })
    ).toEqual({
      note: NOTE_WITH_ANSWERS_NO_SOURCE,
      sourceLine: null,
      links: [
        { href: base.councilBaseUrl, label: "高山市議会 公式サイトを見る" },
      ],
    });
    expect(
      buildQuestionSourceBox({ ...base, hasAnswers: false, sourceUrl: null })
        ?.note
    ).toBe(NOTE_WITHOUT_ANSWERS);
  });

  it("出典の URL も公式サイトの URL も無ければ、枠を出さない", () => {
    expect(
      buildQuestionSourceBox({
        ...base,
        hasAnswers: true,
        sourceUrl: null,
        councilBaseUrl: null,
      })
    ).toBeNull();
  });
});
