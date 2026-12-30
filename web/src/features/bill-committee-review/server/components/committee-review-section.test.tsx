// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type {
  CommitteeExchange,
  CommitteeReviewRecord,
} from "../../shared/types";
import {
  COLLAPSE_LABEL,
  CommitteeReviewSection,
  EXPAND_LABEL,
  MINUTES_LINK_LABEL,
} from "./committee-review-section";

function exchange(no: number): CommitteeExchange {
  return {
    no,
    questioner: "水野千惠子",
    questioner_title: "委員",
    points: [],
    question: `問い${no}`,
    question_is_quote: false,
    answers: [{ role: "総務課長", summary: `答弁${no}` }],
    untouched:
      no === 1 ? { asked: ["はいか"], answered: ["考えている"] } : null,
  };
}

function record(n: number, statements = 0): CommitteeReviewRecord {
  return {
    committee_name: "総務環境委員会",
    ronten_date: "2026-03-03",
    shinsa_dates: ["2026-03-11"],
    review: {
      joint_bills: ["議第3号"],
      honkaigi_shitsugi: null,
      ronten_sources: ["まとめ"],
      discussion: {
        held: statements > 0,
        quotes: [],
        statements: Array.from({ length: statements }, (_, i) => ({
          no: i + 1,
          speaker: "坂下美千代",
          summary: `討議${i + 1}`,
        })),
        closing: statements > 0 ? "以上で、委員間討議を終結します。" : null,
      },
      results: [],
      points: [],
      exchanges: Array.from({ length: n }, (_, i) => exchange(i + 1)),
    },
  };
}

describe("CommitteeReviewSection の質疑の一覧", () => {
  it("<details> を使わず、閉じた状態でも問いと答弁を全部描く", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[record(3)]} />
    );
    expect(container.querySelector("details")).toBeNull();
    expect(container.querySelector("summary")).toBeNull();
    for (const no of [1, 2, 3]) {
      expect(screen.getByText(`問い${no}`)).toBeInTheDocument();
      expect(screen.getByText(`答弁${no}`)).toBeInTheDocument();
    }
    expect(screen.getByText("問い：「はいか」")).toBeInTheDocument();
    expect(screen.getByText("答弁：「考えている」")).toBeInTheDocument();
    // 見出しは押せる見出しではなく、ただの文
    const heading = screen.getByText("質疑と答弁の要約（記録の順）　3問", {
      normalizer: (t) => t,
    });
    expect(heading.tagName).toBe("P");
  });

  it("3問以上は、高さを抑え、下に開け閉めのボタン（チェックボックスとラベル）", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[record(3)]} />
    );
    const box = container.querySelector("input[type=checkbox]");
    expect(box).not.toBeNull();
    const list = box?.nextElementSibling;
    expect(list?.className).toContain("max-h-[600px]");
    expect(list?.className).toContain("overflow-hidden");
    // 使ってはいけない隠し方を使っていない
    expect(list?.className).not.toMatch(
      /(^|\s)(hidden|invisible)(\s|$)|content-visibility/
    );
    expect(container.querySelector("[hidden]")).toBeNull();
    const label = container.querySelector(`label[for="${box?.id}"]`);
    expect(label).not.toBeNull();
    expect(screen.getByText(EXPAND_LABEL).className).toContain(
      "group-has-checked:hidden"
    );
    expect(screen.getByText(COLLAPSE_LABEL).className).toMatch(
      /^hidden group-has-checked:inline/
    );
  });

  it("2問以下は、高さを抑えず、ボタンも出さない", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[record(2)]} />
    );
    expect(container.querySelector("input[type=checkbox]")).toBeNull();
    expect(container.querySelector("label")).toBeNull();
    expect(container.innerHTML).not.toContain("max-h-[600px]");
    expect(screen.queryByText(EXPAND_LABEL)).toBeNull();
  });

  it("1つ目の委員会の欄に id=committee-review", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[record(3)]} />
    );
    expect(container.querySelector("#committee-review")).not.toBeNull();
  });

  it("論点が無い議案は論点の表を出さず、委員長のまとめは出す", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[record(1)]} />
    );
    expect(container.querySelector("table")).toBeNull();
    expect(screen.getByText("論点整理での委員長のまとめ")).toBeInTheDocument();
    expect(screen.getByText("「まとめ」")).toBeInTheDocument();
    expect(screen.queryByText("論点のほか")).toBeNull();
  });

  it("委員間討議は、質疑とは別に開け閉めする（3つ以上）", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[record(3, 3)]} />
    );
    const boxes = container.querySelectorAll("input[type=checkbox]");
    expect(boxes).toHaveLength(2);
    expect(boxes[0].id).not.toBe(boxes[1].id);
    expect(
      screen.getByText("委員間討議の発言の要約（記録の順）　3", {
        normalizer: (t) => t,
      })
    ).toBeInTheDocument();
    expect(screen.getAllByText("坂下美千代委員")).toHaveLength(3);
    expect(screen.getByText("討議3")).toBeInTheDocument();
    expect(
      screen.getByText("「以上で、委員間討議を終結します。」")
    ).toBeInTheDocument();
  });

  it("委員間討議の中の委員長の言葉は、記録の順に、番号を付けずにただの行で出す", () => {
    const r = record(0, 2);
    r.review.discussion.statements.splice(1, 0, {
      chair: true,
      text: "論点にはならないと思いますので。",
    });
    const { container } = render(<CommitteeReviewSection reviews={[r]} />);
    // 見出しの数は委員の発言だけ
    expect(
      screen.getByText("委員間討議の発言の要約（記録の順）　2", {
        normalizer: (t) => t,
      })
    ).toBeInTheDocument();
    const line = screen.getByText(
      "委員長：「論点にはならないと思いますので。」"
    );
    expect(line.tagName).toBe("P");
    expect(line.className).not.toMatch(/font-semibold|border|bg-/);
    // 記録の順：討議1 → 委員長 → 討議2
    const text = container.textContent ?? "";
    const a = text.indexOf("討議1");
    const b = text.indexOf("委員長：「論点にはならないと思いますので。」");
    const c = text.indexOf("討議2");
    expect(a).toBeLessThan(b);
    expect(b).toBeLessThan(c);
  });

  it("委員間討議が無い議案は、討議の欄を出さない", () => {
    render(<CommitteeReviewSection reviews={[record(3)]} />);
    expect(screen.queryByText(/委員間討議の発言の要約/)).toBeNull();
  });

  it("質疑が0問の議案は、2行だけを出し、畳む部品を付けない", () => {
    const r = record(0);
    r.review.no_question =
      "それでは、御質疑はないようですので、以上で質疑を終わります。";
    const { container } = render(<CommitteeReviewSection reviews={[r]} />);
    expect(
      screen.getByText("質疑と答弁の要約（記録の順）　0問", {
        normalizer: (t) => t,
      })
    ).toBeInTheDocument();
    expect(
      screen.getByText("委員の質疑は、記録にありません。")
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "委員長：「それでは、御質疑はないようですので、以上で質疑を終わります。」"
      )
    ).toBeInTheDocument();
    expect(container.querySelector("input[type=checkbox]")).toBeNull();
    expect(screen.queryByText(EXPAND_LABEL)).toBeNull();
  });

  it("質疑がある議案には、0問の2行を出さない", () => {
    render(<CommitteeReviewSection reviews={[record(2)]} />);
    expect(screen.queryByText("委員の質疑は、記録にありません。")).toBeNull();
  });

  it("論点整理の回が無い委員会は、注記2文で、委員長のまとめと論点の表と論点の札を出さない", () => {
    const r = record(3);
    r.committee_name = "予算決算特別委員会";
    r.ronten_date = null;
    r.review.ronten_sources = [];
    r.review.has_ronten = false;
    const { container } = render(<CommitteeReviewSection reviews={[r]} />);
    expect(
      screen.getByText(
        "この委員会は、論点整理の回の記録が見当たらないので、論点は載せていません。質疑を記録の順に並べています。"
      )
    ).toBeInTheDocument();
    expect(screen.queryByText(/どの問いをどの論点に当てたか/)).toBeNull();
    expect(screen.queryByText("論点整理での委員長のまとめ")).toBeNull();
    expect(container.querySelector("table")).toBeNull();
    expect(screen.queryByText(/^論点/)).toBeNull();
    expect(screen.getByText("問い3")).toBeInTheDocument();
  });
});

describe("CommitteeReviewSection の委員長の言葉（chair）", () => {
  it("before は問いの上、during は問いの下・答弁の上に、ただの行で出す", () => {
    const r = record(1);
    r.review.exchanges[0] = {
      ...exchange(1),
      chair: [
        { position: "before", text: "前の言葉。" },
        { position: "during", text: "途中の言葉。" },
      ],
    };
    const { container } = render(<CommitteeReviewSection reviews={[r]} />);
    const before = screen.getByText("委員長（問いの前に）：「前の言葉。」");
    const during = screen.getByText("委員長（問いの途中で）：「途中の言葉。」");
    const question = screen.getByText("問い1");
    const answer = screen.getByText("答弁1");
    const follows = (a: Element, b: Element) =>
      Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
    expect(follows(before, question)).toBe(true);
    expect(follows(question, during)).toBe(true);
    expect(follows(during, answer)).toBe(true);
    expect(before.tagName).toBe("P");
    expect(during.tagName).toBe("P");
    expect(container.textContent).toContain("委員長（問いの前に）");
  });

  it("chair が無いやり取りには、委員長の行を出さない", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[record(2)]} />
    );
    expect(container.textContent).not.toContain("委員長（問いの");
  });
});

describe("CommitteeReviewSection の審査の区切り（3月の議第28号の形）", () => {
  function partEx(
    no: number,
    part: number,
    partNo: number,
    extra: Partial<CommitteeExchange> = {}
  ): CommitteeExchange {
    return {
      ...exchange(no),
      untouched: null,
      part,
      part_no: partNo,
      ...extra,
    };
  }
  const rec28: CommitteeReviewRecord = {
    committee_name: "予算決算特別委員会",
    ronten_date: null,
    shinsa_dates: ["2026-03-16", "2026-03-17"],
    review: {
      joint_bills: ["議第28号"],
      honkaigi_shitsugi: null,
      ronten_sources: [],
      discussion: {
        held: true,
        quotes: ["委員間討議を行います。"],
        statements: [
          { no: 1, speaker: "上嶋希代子", summary: "討議の要約" },
          { chair: true, text: "２点の理由ということでよろしいですか。" },
        ],
        closing: "委員間討議を終結します。",
      },
      results: ["起立多数です。"],
      points: [],
      exchanges: [
        partEx(1, 1, 1),
        partEx(2, 1, 2),
        partEx(3, 1, 3, {
          chair: [{ position: "after", text: "款が違いますので。" }],
        }),
        partEx(4, 9, 1),
      ],
      has_ronten: false,
      method: "審査の方法の全文",
      parts: [
        {
          no: 1,
          label: "第８款消防費",
          date: "2026-03-16",
          explainers: ["消防長"],
          exchange_count: 3,
          questioners: ["水野千惠子"],
        },
        {
          no: 9,
          label: "一般会計全般",
          date: "2026-03-17",
          explainers: [],
          exchange_count: 1,
          questioners: ["水野千惠子"],
        },
      ],
    },
  };

  it("審査の方法の行、区切りの表（説明なし・表の下の1行）、表の名前から区切りの見出しへ飛ぶ", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[rec28]} billNumber="議第28号" />
    );
    expect(
      screen.getByText("委員長が述べた審査の方法：「審査の方法の全文」")
    ).toBeInTheDocument();
    const heads = [...container.querySelectorAll("thead th")].map(
      (th) => th.textContent
    );
    expect(heads).toEqual([
      "審査の区切り",
      "審査の日",
      "説明した人",
      "質疑",
      "尋ねた委員",
    ]);
    expect(screen.getByText("説明なし")).toBeInTheDocument();
    expect(
      screen.getByText("理事者の説明は要約していません。")
    ).toBeInTheDocument();
    // 審査の日は途中で折らない
    for (const td of container.querySelectorAll(
      'td[data-label="審査の日："]'
    )) {
      expect(td.className).toContain("whitespace-nowrap");
    }
    for (const no of [1, 9]) {
      const a = container.querySelector(
        `a[href="#committee-review-part-${no}"]`
      );
      expect(a).not.toBeNull();
      const target = container.querySelector(`#committee-review-part-${no}`);
      expect(target?.tagName).toBe("P");
    }
    expect(
      container.querySelector("#committee-review-part-1")?.textContent
    ).toBe("議第28号　区切り1　第８款消防費（令和8年3月16日）　3問");
    // 日付と問いの数は途中で折らない
    expect(
      [
        ...container.querySelectorAll(
          "#committee-review-part-1 .whitespace-nowrap"
        ),
      ].map((x) => x.textContent)
    ).toEqual(["令和8年3月16日", "3問"]);
  });

  it("区切りごとに畳む（3問以上は閉じた高さ 240px）。閉じたままでも全部の文字を描き、番号は区切りの中の番号", () => {
    const { container } = render(<CommitteeReviewSection reviews={[rec28]} />);
    expect(container.querySelector("details")).toBeNull();
    const toggles = container.querySelectorAll('input[type="checkbox"]');
    // 区切り1（3問）と委員間討議（2つは畳まないので無い）。区切り9は1問なので畳まない
    expect(toggles).toHaveLength(1);
    const body = toggles[0].nextElementSibling as HTMLElement;
    expect(body.className).toContain("max-h-[240px]");
    expect(body.className).not.toContain("max-h-[600px]");
    for (const no of [1, 2, 3, 4]) {
      expect(screen.getByText(`問い${no}`)).toBeInTheDocument();
      expect(screen.getByText(`答弁${no}`)).toBeInTheDocument();
    }
    // 問いの札の番号：区切り1は 1・2・3、区切り9は 1（議案を通した番号 4 は出さない）
    expect(container.textContent).toContain("3水野千惠子委員");
    expect(container.textContent).not.toContain("4水野千惠子委員");
  });

  it("答弁のあとの委員長の言葉は、そのやり取りの答弁の下に出す", () => {
    render(<CommitteeReviewSection reviews={[rec28]} />);
    const after = screen.getByText(
      "委員長（答弁のあとに）：「款が違いますので。」"
    );
    const answer = screen.getByText("答弁3");
    expect(
      answer.compareDocumentPosition(after) & Node.DOCUMENT_POSITION_FOLLOWING
    ).toBeTruthy();
    const nextQuestion = screen.getByText("問い4");
    expect(
      after.compareDocumentPosition(nextQuestion) &
        Node.DOCUMENT_POSITION_FOLLOWING
    ).toBeTruthy();
  });
});

describe("CommitteeReviewSection の令和7年9月の形（答弁の前・答弁の途中の委員長の言葉）", () => {
  it("答弁の前の言葉は問いと最初の答弁のあいだ、答弁の途中の言葉は1つ目と2つ目の答弁のあいだに出す", () => {
    const r = record(1);
    r.review.exchanges = [
      {
        ...exchange(1),
        answers: [
          { role: "総務課長", summary: "答弁A" },
          { role: "総務課長", summary: "答弁B" },
        ],
        chair: [
          { position: "before_answer", text: "前の言葉です。" },
          { position: "between", after_answer: 1, text: "途中の言葉です。" },
        ],
      },
    ];
    render(<CommitteeReviewSection reviews={[r]} />);
    const order = [
      screen.getByText("問い1"),
      screen.getByText("委員長（答弁の前に）：「前の言葉です。」"),
      screen.getByText("答弁A"),
      screen.getByText("委員長（答弁の途中で）：「途中の言葉です。」"),
      screen.getByText("答弁B"),
    ];
    for (let i = 0; i + 1 < order.length; i++) {
      expect(
        order[i].compareDocumentPosition(order[i + 1]) &
          Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy();
    }
  });
});

describe("CommitteeReviewSection の令和7年12月の形（別の日の委員会での答弁）", () => {
  it("date のある答弁だけ、答弁の上に「令和…の委員会での答弁」を出す", () => {
    const r = record(1);
    r.review.exchanges = [
      {
        ...exchange(1),
        answers: [
          { role: "総務課長", summary: "答弁A" },
          { role: "総務課長", summary: "訂正B", date: "2025-12-17" },
        ],
      },
    ];
    render(<CommitteeReviewSection reviews={[r]} />);
    const note = screen.getByText("令和7年12月17日の委員会での答弁");
    expect(screen.getAllByText(/の委員会での答弁$/)).toHaveLength(1);
    const order = [screen.getByText("答弁A"), note, screen.getByText("訂正B")];
    for (let i = 0; i + 1 < order.length; i++) {
      expect(
        order[i].compareDocumentPosition(order[i + 1]) &
          Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy();
    }
  });
});

describe("CommitteeReviewSection の令和7年3月の形", () => {
  it("採決のあとの発言は、見出し・注記・「役職：要約」を出す。無い議案は出さない", () => {
    const r = record(1);
    r.review.after = [{ role: "市長", summary: "発言の要約。" }];
    render(<CommitteeReviewSection reviews={[r]} />);
    expect(screen.getByText("採決のあとの発言")).toBeInTheDocument();
    expect(
      screen.getByText(
        "議案の審査を終えたあとの発言です。採決には関わりません。"
      )
    ).toBeInTheDocument();
    expect(screen.getByText("市長：発言の要約。")).toBeInTheDocument();
  });

  it("採決のあとの発言が空なら、塊を出さない", () => {
    const r = record(1);
    r.review.after = [];
    render(<CommitteeReviewSection reviews={[r]} />);
    expect(screen.queryByText("採決のあとの発言")).toBeNull();
  });

  it("質疑が無い区切りは、見出しの下に0問の議案と同じ2行を出す", () => {
    const r = record(1);
    r.committee_name = "予算決算特別委員会";
    r.ronten_date = null;
    r.review.ronten_sources = [];
    r.review.points = [];
    r.review.other = undefined;
    r.review.has_ronten = false;
    r.review.honkaigi_shitsugi = null;
    r.review.method = "方法";
    r.review.exchanges = [{ ...exchange(1), part: 8, part_no: 1 }];
    r.review.parts = [
      {
        no: 7,
        label: "第１０款災害復旧費、第１１款公債費及び第１２款予備費",
        date: "2025-03-17",
        explainers: ["財務部長"],
        exchange_count: 0,
        questioners: [],
        no_question:
          "御質疑はないようでありますので、以上をもちまして、質疑を終結します。",
      },
      {
        no: 8,
        label: "歳入全款",
        date: "2025-03-17",
        explainers: ["財務部長"],
        exchange_count: 1,
        questioners: ["水野千惠子"],
      },
    ];
    render(<CommitteeReviewSection reviews={[r]} />);
    expect(
      screen.getByText("委員の質疑は、記録にありません。")
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "委員長：「御質疑はないようでありますので、以上をもちまして、質疑を終結します。」"
      )
    ).toBeInTheDocument();
    expect(screen.getByText("―")).toBeInTheDocument();
  });
});

describe("CommitteeReviewSection の出典", () => {
  it("出典の字のすぐあとに、会議録検索システムへのリンク（新しいタブ）", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[record(1)]} />
    );
    const source = screen.getByText(
      "出典：高山市議会 総務環境委員会記録（令和8年3月3日、令和8年3月11日）。高山市議会の会議録検索システムで読めます。"
    );
    const link = screen.getByRole("link", { name: MINUTES_LINK_LABEL });
    expect(link).toHaveAttribute(
      "href",
      "https://ssp.kaigiroku.net/tenant/takayama/pg/index.html"
    );
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
    expect(source.nextElementSibling).toBe(link);
    expect(container.querySelectorAll("a[target=_blank]")).toHaveLength(1);
  });

  it("委員会の審査が無い議案では、何も出さない", () => {
    const { container } = render(<CommitteeReviewSection reviews={[]} />);
    expect(container.innerHTML).toBe("");
  });
});

describe("CommitteeReviewSection（論点整理の回が2つある一括審査）", () => {
  function joint(): CommitteeReviewRecord {
    const r = record(1);
    return {
      ...r,
      ronten_date: "2025-06-05",
      shinsa_dates: ["2025-06-17"],
      review: {
        ...r.review,
        joint_bills: ["議第63号", "議第68号", "議第69号"],
        ronten_sources: ["まとめ5日", "まとめ13日"],
        ronten_rounds: [
          { date: "2025-06-05", bills: ["議第63号"], sources: ["まとめ5日"] },
          {
            date: "2025-06-13",
            bills: ["議第68号", "議第69号"],
            sources: ["まとめ13日"],
          },
        ],
        points: [
          {
            no: 1,
            text: "論点の一",
            missing: null,
            count: 1,
            questioners: ["水野千惠子"],
            related: [],
            round: 1,
          },
          {
            no: 2,
            text: "論点の二",
            missing: null,
            count: 0,
            questioners: [],
            related: [],
            round: 2,
          },
        ],
        other: { count: 0, questioners: [] },
      },
    };
  }

  it("まとめを回ごとに、頭に日と議案を付けて出し、論点の表に「論点整理の回」の列を足す", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[joint()]} />
    );
    expect(screen.getAllByText("令和7年6月5日（議第63号）").length).toBe(2);
    expect(
      screen.getAllByText("令和7年6月13日（議第68号・議第69号）").length
    ).toBe(2);
    expect(screen.getByText("「まとめ5日」")).toBeInTheDocument();
    expect(screen.getByText("「まとめ13日」")).toBeInTheDocument();
    const heads = [...container.querySelectorAll("thead th")].map(
      (x) => x.textContent
    );
    expect(heads).toEqual([
      "委員会が決めた論点",
      "論点整理の回",
      "質疑",
      "尋ねた委員",
    ]);
    // 幅の狭い画面の箱でも分かるように、列の名前を data-label に持つ
    expect(
      container.querySelectorAll('td[data-label="論点整理の回："]').length
    ).toBe(2);
  });

  it("回を持たない審査の表は、列が3つのまま", () => {
    const r = joint();
    const plain: CommitteeReviewRecord = {
      ...r,
      review: {
        ...r.review,
        ronten_rounds: undefined,
        ronten_sources: ["まとめ"],
        points: r.review.points.map(({ round: _round, ...p }) => p),
      },
    };
    const { container } = render(<CommitteeReviewSection reviews={[plain]} />);
    const heads = [...container.querySelectorAll("thead th")].map(
      (x) => x.textContent
    );
    expect(heads).toEqual(["委員会が決めた論点", "質疑", "尋ねた委員"]);
    expect(screen.queryByText("令和7年6月5日（議第63号）")).toBeNull();
  });
});

describe("CommitteeReviewSection（連合審査会。令和6年12月の議第100号の形）", () => {
  function r100(): CommitteeReviewRecord {
    const base = record(3, 1);
    return {
      ...base,
      committee_name: "産業建設委員会",
      ronten_date: "2024-12-05",
      shinsa_dates: ["2024-12-17"],
      review: {
        ...base.review,
        joint_bills: ["議第100号"],
        ronten_sources: ["産業建設のまとめ", "総務環境のまとめ"],
        ronten_rounds: [
          {
            date: "2024-12-05",
            bills: ["議第100号"],
            sources: ["産業建設のまとめ"],
            committee: "産業建設委員会",
          },
          {
            date: "2024-12-05",
            bills: ["議第100号"],
            sources: ["総務環境のまとめ"],
            committee: "総務環境委員会",
          },
        ],
        points: [
          {
            no: 1,
            text: "使途",
            missing: null,
            count: 1,
            questioners: ["丸山純平"],
            related: [],
            round: 1,
            committee: "産業建設委員会",
          },
          {
            no: 2,
            text: "意義",
            missing: null,
            count: 0,
            questioners: [],
            related: [],
            round: 2,
            committee: "総務環境委員会",
          },
        ],
        other: { count: 2, questioners: ["戸田柳平"] },
        exchanges: [
          {
            ...exchange(1),
            questioner: "丸山純平",
            points: [1],
            questioner_committee: "産業建設委員会",
          },
          {
            ...exchange(2),
            questioner: "戸田柳平",
            questioner_committee: "総務環境委員会",
          },
          {
            ...exchange(3),
            questioner: "戸田柳平",
            questioner_committee: "総務環境委員会",
          },
        ],
        results: [
          "継続審査の起立を求めた言葉。",
          "継続審査は否決。",
          "起立により採決します。",
          "可決。",
        ],
        result_kinds: ["継続審査の採決", "継続審査の採決", null, null],
        rengou: {
          name: "産業建設委員会総務環境委員会連合審査会",
          date: "2024-12-17",
          skipped_explanation: "説明は省略します。",
          no_question_words: "以上で質疑を終わります。",
        },
      },
    };
  }

  it("注記の頭に連合審査会、論点の表は委員会ごとの見出しの行（回の列なし）、やり取りに委員会の札", () => {
    const { container } = render(<CommitteeReviewSection reviews={[r100()]} />);
    expect(
      screen.getByText(
        "この議案の説明と質疑は、令和6年12月17日の産業建設委員会総務環境委員会連合審査会（2つの委員会の委員が出席）で行われました。同じ日の産業建設委員会では質疑は無く、委員間討議と採決が行われました。"
      )
    ).toBeInTheDocument();
    const heads = [...container.querySelectorAll("tbody th")].map(
      (x) => x.textContent
    );
    expect(heads).toEqual([
      "産業建設委員会の論点整理から",
      "総務環境委員会の論点整理から",
    ]);
    expect(container.querySelectorAll("thead th")).toHaveLength(3);
    expect(screen.queryByText("論点整理の回")).toBeNull();
    // 論点の行は見出しの行のあとに（番号は通し）
    const rows = [...container.querySelectorAll("tbody tr")].map(
      (x) => x.textContent ?? ""
    );
    expect(rows[0]).toBe("産業建設委員会の論点整理から");
    expect(rows[1]).toContain("① 使途");
    expect(rows[2]).toBe("総務環境委員会の論点整理から");
    expect(rows[3]).toContain("② 意義");
    expect(rows[4]).toContain("論点のほかの質疑");
    // 札：委員会の名前（やり取りの数だけ）
    expect(
      screen.getAllByText("産業建設委員会", { selector: "span" })
    ).toHaveLength(1);
    expect(
      screen.getAllByText("総務環境委員会", { selector: "span" })
    ).toHaveLength(2);
    expect(
      screen.getByText(
        "継続審査とするかの採決：「継続審査の起立を求めた言葉。」「継続審査は否決。」"
      )
    ).toBeInTheDocument();
    expect(
      screen.getByText("結果：「起立により採決します。」「可決。」")
    ).toBeInTheDocument();
  });
});

describe("CommitteeReviewSection の採決のあとの協議（令和6年3月の議第39号）", () => {
  function withAfterVote(n: number): CommitteeReviewRecord {
    const r = record(3, 3);
    r.review.results = [
      "起立多数です。よって、本案は原案のとおり可決すべきものと決しました。",
    ];
    r.review.after_vote = {
      announced: ["採決の後、改めて協議を行います。"],
      opening: "決議についてを議題とします。",
      statements: Array.from({ length: n }, (_, i) =>
        i === 1
          ? { chair: true as const, text: "委員長の言葉。" }
          : {
              no: i === 0 ? 1 : i,
              speaker: i === 0 ? "倉田博之" : "議会事務局長",
              speaker_is_member: i === 0,
              summary: `協議の発言${i}`,
            }
      ),
      decided: [
        "そういう形でよろしいでしょうか。",
        "〔「異議なし」と呼ぶ者あり〕",
        "〔「異議なし」と呼ぶ者あり〕",
      ],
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

  it("結果のすぐ下に、採決の前の言葉・札と始めの言葉の見出し・発言・決まったこと・翌日の言葉の順で、質疑より前", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[withAfterVote(4)]} />
    );
    const text = container.textContent ?? "";
    const order = [
      "結果：「起立多数です。",
      "委員長（採決の前に）：「採決の後、改めて協議を行います。」",
      "採決のあとの協議",
      "「決議についてを議題とします。」",
      "倉田博之委員",
      "委員長：「委員長の言葉。」",
      "議会事務局長",
      "決まったこと",
      "「そういう形でよろしいでしょうか。」",
      "令和6年3月22日の委員会のはじめに",
      "委員長：「申し上げます。」",
      "市長：「取り組んでまいります。」",
      "質疑と答弁の要約（記録の順）",
      "委員間討議の発言の要約（記録の順）",
    ];
    const at = order.map((x) => text.indexOf(x));
    expect(at.every((x) => x >= 0)).toBe(true);
    expect([...at].sort((a, b) => a - b)).toEqual(at);
    expect(screen.getAllByText("〔「異議なし」と呼ぶ者あり〕")).toHaveLength(2);
  });

  it("発言が3つ以上なら、質疑・委員間討議とは別に開け閉めする（委員間討議と同じ畳み方）", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[withAfterVote(4)]} />
    );
    const boxes = [...container.querySelectorAll("input[type=checkbox]")];
    expect(boxes).toHaveLength(3);
    expect(new Set(boxes.map((b) => b.id)).size).toBe(3);
    // 閉じたままでも、発言の文字は全部描く
    expect(screen.getByText("協議の発言3")).toBeInTheDocument();
  });

  it("発言が2つ以下なら畳まない", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[withAfterVote(2)]} />
    );
    expect(container.querySelectorAll("input[type=checkbox]")).toHaveLength(2);
  });

  it("項目が無い議案は、協議の欄を出さない", () => {
    render(<CommitteeReviewSection reviews={[record(3, 3)]} />);
    expect(screen.queryByText("採決のあとの協議")).toBeNull();
    expect(screen.queryByText("決まったこと")).toBeNull();
  });
});

describe("CommitteeReviewSection のどの議案についての問いかの札", () => {
  function about(): CommitteeReviewRecord {
    const r = record(4);
    r.review.joint_bills = ["議第143号", "議第144号", "議第145号"];
    r.review.exchanges[0].about_bills = ["議第145号"];
    r.review.exchanges[2].about_bills = ["議第143号", "議第145号"];
    r.review.about_bills = {
      labels: {
        議第143号: "飛騨たかね工房　ほか2施設",
        議第144号: "道の駅ななもり清見",
        議第145号: "飛驒民俗村",
      },
      tagged: [["議第145号"], ["議第143号", "議第145号"]],
    };
    return r;
  }

  it("問いの頭の行に札を出し、この議案のものと、ほかの議案のものを見分ける。説明と数は見出しのすぐ下（畳んだ本文の外）", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[about()]} billNumber="議第145号" />
    );
    // 札の文は、議案番号を折らない span で分かれるので、札の箱の文字（textContent）で見る
    const tagEls = [...container.querySelectorAll("[data-about-bills]")];
    expect(tagEls).toHaveLength(2);
    expect(
      tagEls.map((x) => [x.textContent, x.getAttribute("data-about-bills")])
    ).toEqual([
      ["この議案（議第145号）についての問い", "self"],
      [
        "議第143号（飛騨たかね工房　ほか2施設）とこの議案（議第145号）についての問い",
        "self",
      ],
    ]);
    // 議案番号は途中で折らない
    const nowrap = [...tagEls[1].querySelectorAll(".whitespace-nowrap")].map(
      (x) => x.textContent
    );
    expect(nowrap).toEqual(["議第143号", "議第145号"]);
    const count = screen.getByText(
      "この議案についての問い：2（一括審査の質疑4のうち）"
    );
    // 説明と数は、高さを抑える本文（チェックボックスの次の箱）の外で、チェックボックスより前にある
    const toggle = container.querySelector('input[type="checkbox"]');
    expect(toggle).not.toBeNull();
    expect(
      count.compareDocumentPosition(toggle as Element) &
        Node.DOCUMENT_POSITION_FOLLOWING
    ).toBeTruthy();
    expect(
      screen.getByText(/^この質疑は、議第143号から議第145号まで/)
    ).toBeInTheDocument();
  });

  it("ほかの議案のページでは、札は控えめな方。名指しの問いが無い議案は0のときの言い方", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[about()]} billNumber="議第144号" />
    );
    const tags = [...container.querySelectorAll("[data-about-bills]")];
    expect(tags.map((x) => x.getAttribute("data-about-bills"))).toEqual([
      "other",
      "other",
    ]);
    expect(
      screen.getByText(
        "この議案を名指しした問いは、記録に見当たりません（3件を一括した質疑4は、下に並べています）"
      )
    ).toBeInTheDocument();
  });

  it("札の無い審査は、札も説明も出さない（議案番号を渡しても前のまま）", () => {
    const plain = render(<CommitteeReviewSection reviews={[record(4)]} />);
    const html = plain.container.innerHTML;
    plain.unmount();
    const withNumber = render(
      <CommitteeReviewSection reviews={[record(4)]} billNumber="議第3号" />
    );
    expect(withNumber.container.innerHTML).toBe(html);
    expect(withNumber.container.querySelector("[data-about-bills]")).toBeNull();
  });
});

describe("CommitteeReviewSection の委員間討議の申出（令和5年9月の議第83号・認第1号・認第5号。2026-12-18）", () => {
  function withProposal(result: "held" | "not_held"): CommitteeReviewRecord {
    const r = record(3, result === "held" ? 3 : 0);
    r.review.discussion.quotes =
      result === "held" ? ["それでは、これより委員間討議を行います。"] : [];
    r.review.results = ["起立により採決します。", "起立多数です。"];
    r.review.discussion.proposal = {
      statements: [
        { no: 1, speaker: "上嶋希代子", summary: "申出の要約。" },
        { chair: true, text: "申出についての委員長の言葉。" },
        { no: 2, speaker: "倉田博之", summary: "意見の要約。" },
      ],
      standing: [
        "委員間討議をするという方の起立を求めます。",
        "〔賛成者起立〕",
        result === "held"
          ? "起立多数です。よって、委員間討議を行うこととします。"
          : "少数ですので、委員間討議を省略させていただきます。",
      ],
      result,
    };
    return r;
  }

  it("討議をした議案：質疑のあと、委員間討議の塊のすぐ上に「委員間討議の申出」と1文、記録の順の発言・委員長の言葉、終わりに「起立：」", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[withProposal("held")]} />
    );
    const text = container.textContent ?? "";
    const order = [
      "委員間討議：「それでは、これより委員間討議を行います。」",
      "質疑と答弁の要約（記録の順）",
      "委員間討議の申出",
      "委員間討議をするかどうかを、起立で決めています。",
      "上嶋希代子委員",
      "申出の要約。",
      "委員長：「申出についての委員長の言葉。」",
      "倉田博之委員",
      "起立：「委員間討議をするという方の起立を求めます。」〔賛成者起立〕「起立多数です。よって、委員間討議を行うこととします。」",
      "委員間討議の発言の要約（記録の順）",
    ];
    const at = order.map((x) => text.indexOf(x));
    expect(at.every((x) => x >= 0)).toBe(true);
    expect([...at].sort((a, b) => a - b)).toEqual(at);
    // 発言と委員長の言葉が3つ以上なので、質疑・委員間討議とは別に開け閉めする
    const boxes = [...container.querySelectorAll("input[type=checkbox]")];
    expect(new Set(boxes.map((b) => b.id))).toEqual(
      new Set([
        "committee-review-toggle-0",
        "committee-review-proposal-toggle-0",
        "committee-review-discussion-toggle-0",
      ])
    );
  });

  it("討議をしなかった議案：委員間討議の塊は出さず、まとめの行の「委員間討議：」に結果の言葉を記録の字のまま「」で", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[withProposal("not_held")]} />
    );
    expect(
      screen.getByText(
        "委員間討議：「少数ですので、委員間討議を省略させていただきます。」"
      )
    ).toBeInTheDocument();
    expect(screen.getByText("委員間討議の申出")).toBeInTheDocument();
    expect(container.textContent).not.toContain("委員間討議の発言の要約");
    expect(container.textContent).not.toMatch(/行わない|却下された/);
  });

  it("持たない審査には出さない", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[record(3, 3)]} />
    );
    expect(container.textContent).not.toContain("委員間討議の申出");
    expect(container.textContent).not.toContain("起立：");
  });
});

describe("CommitteeReviewSection の採決のあとの協議を広げた形（令和5年9月の議第103号。2026-12-18）", () => {
  function with103(): CommitteeReviewRecord {
    const r = record(3, 2);
    r.review.discussion.statements = [
      { no: 1, speaker: "中筬博之", summary: "討議1" },
      {
        no: 2,
        speaker: "西本泰輝",
        summary: "討議2",
        speaker_title: "副委員長",
      },
    ];
    r.review.results = [
      "異議なしと認め、本案は原案どおり可決すべきものと決しました。",
    ];
    r.review.after_vote = {
      announced: [],
      opening:
        "要望的な意見をするということで決めたいと思いますが、よろしいですか。",
      statements: [
        {
          no: 1,
          speaker: "中筬博之",
          speaker_is_member: true,
          summary: "協議1",
        },
        {
          no: 2,
          speaker: "西本泰輝",
          speaker_is_member: true,
          summary: "協議2",
          speaker_title: "副委員長",
        },
      ],
      decided: [
        "よろしいですか。",
        "〔「異議なし」と呼ぶ者あり〕",
        "さよう決します。",
      ],
      conveyed: { date: "2026-03-11", words: ["理事者に申し上げます。"] },
    };
    return r;
  }

  it("札は「採決のあとの協議」、決まったことの下に「委員長から理事者へ（同じ日）」と言葉を「」で。翌日の塊は出さない。副委員長の札", () => {
    const { container } = render(
      <CommitteeReviewSection reviews={[with103()]} />
    );
    const text = container.textContent ?? "";
    const order = [
      "採決のあとの協議",
      "中筬博之委員",
      "西本泰輝副委員長",
      "決まったこと",
      "「さよう決します。」",
      "委員長から理事者へ（同じ日）",
      "「理事者に申し上げます。」",
      "質疑と答弁の要約（記録の順）",
    ];
    const at = order.map((x) => text.indexOf(x));
    expect(at.every((x) => x >= 0)).toBe(true);
    expect([...at].sort((a, b) => a - b)).toEqual(at);
    expect(text).not.toContain("の委員会のはじめに");
    expect(text).not.toContain("附帯決議");
    // 委員間討議の中の副委員長の発言も「副委員長」
    expect(screen.getAllByText("西本泰輝副委員長")).toHaveLength(2);
    expect(screen.queryByText("西本泰輝委員")).toBeNull();
  });
});
