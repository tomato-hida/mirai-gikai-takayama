import { describe, expect, it } from "vitest";
import { assignCategory, buildTopicGroups } from "./build-topic-groups";
import type { GeneralQuestion } from "../types";

describe("assignCategory", () => {
  it("保育所 → 子育て・教育", () => {
    expect(assignCategory("保育所の待機児童対策").label).toBe("子育て・教育");
  });
  it("耐震 → 防災・安全", () => {
    expect(assignCategory("木造密集市街地の耐震化促進").label).toBe(
      "防災・安全"
    );
  });
  it("マッチしない → その他", () => {
    expect(assignCategory("特になし").label).toBe("その他");
  });

  // 高山市版で足した言葉（令和6年第5回定例会の一般質問の題名。最後の2つは、同じ言葉で前の会期から動く題名）
  it.each([
    ["町内会等の持続可能なあり方について", "行政・議会"],
    ["消防用水利について", "防災・安全"],
    ["ＧＩＧＡスクール構想の今後について", "子育て・教育"],
    [
      "高山市公共施設等総合管理計画における社会状況変化の反映について",
      "行政・議会",
    ],
    [
      "チャオ御岳マウントリゾートにおけるその後の動静について",
      "観光・地域振興",
    ],
    ["会計年度任用職員の採用について", "行政・議会"],
    ["自衛官等募集における市の対応について", "行政・議会"],
    ["市における化石の調査研究及び利活用について", "スポーツ・文化"],
    ["地域課題解決に向けた市民協働の仕組みづくりについて", "行政・議会"],
    ["非課税対象額１０３万円の壁引き上げに対する市への影響とは", "行政・議会"],
    ["空き家対策について", "交通・まちづくり"],
    ["外出支援について", "高齢者・福祉"],
    ["戦没者等の慰霊について", "高齢者・福祉"],
    ["姉妹友好都市などの現状と目指すべき交流について", "観光・地域振興"],
    [
      "３Ｄ都市モデルの整備・オープンデータ化プロジェクト「ＰＬＡＴＥＡＵ（プラトー）」について",
      "交通・まちづくり",
    ],
    ["広報たかやま等における全戸配布のあり方について", "行政・議会"],
    ["みどりの食料システム戦略について", "産業・農林水産"],
    ["老朽化した慰霊碑について", "高齢者・福祉"],
    ["自衛官募集対象者情報の提供依頼への対応について", "行政・議会"],
  ])("令和6年12月：%s → %s", (title, label) => {
    expect(assignCategory(title).label).toBe(label);
  });

  // 高山市版で足した言葉（令和8年第5回定例会の一般質問の題名）
  it.each([
    ["地球温暖化がもたらす、常態化する豪雨への備えについて", "防災・安全"],
    ["地域のつながりを活かした防犯体制について", "防災・安全"],
    ["人工透析療養者通院費の助成について", "健康・医療"],
    [
      "高山市育英資金制度（短期大学・大学等）における申請要件の緩和及び救済措置の見直しについて",
      "子育て・教育",
    ],
    ["「こどものデジタル活用に関する基本方針」策定について", "子育て・教育"],
    ["グラウンド・ゴルフ施設について", "スポーツ・文化"],
    [
      "文化財等の保存・修繕を支える技術の継承と産業化について",
      "スポーツ・文化",
    ],
    ["畜産政策について", "産業・農林水産"],
    ["林業政策について", "産業・農林水産"],
    ["スマートごみ箱の試行運用について", "環境・脱炭素"],
    ["中心市街地における市営駐車場のあり方について", "交通・まちづくり"],
    ["実効性のある居住支援協議会の設置について", "高齢者・福祉"],
    ["人口減少社会における今後の広域連携のあり方について", "行政・議会"],
  ])("%s → %s", (title, label) => {
    expect(assignCategory(title).label).toBe(label);
  });

  // 高山市版で足した言葉（令和8年第4回・第6回定例会の一般質問の題名。分野ごとに代表を1つ）
  it.each([
    [
      "大学連携センターの活動における市内滞在費用高騰の影響、及びセンター拠点の環境変化への不安について",
      "子育て・教育",
    ],
    ["認知症フレンドリー社会の実現について", "高齢者・福祉"],
    ["除雪体制の将来について", "交通・まちづくり"],
    ["公共施設の照明蛍光ランプのＬＥＤ化について", "環境・脱炭素"],
    ["飛騨の里と民俗資料の保存・活用について", "スポーツ・文化"],
    ["宿泊税の徴収について", "観光・地域振興"],
    [
      "物価高騰・資材価格上昇等が地域経済及び公共事業に与える影響について",
      "産業・農林水産",
    ],
    ["女性から選ばれるまち構築のためのジェンダー平等について", "警察・人権"],
    ["ＡＩエージェントの普及に伴う構造転換への対応について", "行政・議会"],
    ["市長選挙で示された民意と今後の市政運営について", "行政・議会"],
  ])("%s → %s", (title, label) => {
    expect(assignCategory(title).label).toBe(label);
  });

  // 高山市版で足した言葉（令和7年第2回定例会の一般質問の題名。足した言葉ごとに1つ）
  it.each([
    [
      "公共調達のより良質なサービスの実現のため、相互の関係性において契約相手方の労働条件や労務環境及び企業倫理の保全・改善などに対する市の前向きで善良な関与について",
      "行政・議会",
    ],
    [
      "高山市公契約条例の地元事業者優先条項の意味合いについて。また、公契約の締結とその契約履行の在り方における市民の疑念や苦情に対応可能な第三者機関の設置について",
      "行政・議会",
    ],
    ["更なる窓口業務改革の推進について", "行政・議会"],
    ["稼ぐ自治体について", "行政・議会"],
    ["受益者負担の在り方について", "行政・議会"],
    ["市内の米の供給体制について", "産業・農林水産"],
    ["飛騨牛乳の生産終了について", "産業・農林水産"],
    ["屋根の雪下ろし等の助成について", "防災・安全"],
    ["ほかほか暖房費助成事業他の給付が遅れていることについて", "高齢者・福祉"],
    ["ひきこもりの継続支援について", "高齢者・福祉"],
    ["自治体史（市町村史）編さん資料の保存活用について", "スポーツ・文化"],
    ["田中大秀の顕彰について", "スポーツ・文化"],
    ["ヤングケアラーについて", "子育て・教育"],
    ["いじめについて", "子育て・教育"],
    ["浄化槽の維持・管理について", "交通・まちづくり"],
  ])("%s → %s", (title, label) => {
    expect(assignCategory(title).label).toBe(label);
  });

  // 高山市版で足した言葉（令和6年第1回定例会の一般質問の題名。足した言葉ごとに1つ）
  it.each([
    ["高山市の公文書管理と公文書館について", "行政・議会"],
    ["議会決議に対する市長の認識と対応について", "行政・議会"],
    ["食品の営業許可制度について", "健康・医療"],
    ["ＩＴによる心臓突然死の予防について", "健康・医療"],
    ["支所地域の高校生に対する支援について", "子育て・教育"],
    ["（一財）飛騨山脈ジオパーク推進協会について", "観光・地域振興"],
    [
      "飛騨民俗村再整備構想と旅行村線との関わり、及び同路線の都市計画的位置づけについて",
      "観光・地域振興",
    ],
    ["おひとりさまの終活支援について", "高齢者・福祉"],
    ["補聴器購入助成金の拡充について", "高齢者・福祉"],
    ["射撃場の鉛弾の管理について", "環境・脱炭素"],
    [
      "能登半島地震の被災における復旧・支援の遅れに対する市民の不安について",
      "防災・安全",
    ],
  ])("令和6年3月：%s → %s", (title, label) => {
    expect(assignCategory(title).label).toBe(label);
  });

  it("「窓口」を足しても、前の分野の「相談窓口」の題名は動かない", () => {
    expect(assignCategory("総合相談窓口の充実について").label).toBe(
      "交通・まちづくり"
    );
  });

  it("８がけ社会の題名は その他 のまま（言葉を足していない）", () => {
    expect(assignCategory("８がけ社会、２０４０年問題について").label).toBe(
      "その他"
    );
  });

  // 令和7年第4回定例会（6月）の一般質問に合わせて足した言葉
  it.each([
    ["少子化と子育て支援の充実について", "子育て・教育"],
    ["耕作放棄地の解消について", "産業・農林水産"],
    ["松本高山Ｂｉｇ Ｂｒｉｄｇｅ構想の推進について", "観光・地域振興"],
    ["部局横断の取組みを推進する体制・予算措置について", "行政・議会"],
    [
      "肉用牛における粗飼料の域内自給促進と支援の方向性について",
      "産業・農林水産",
    ],
    [
      "飛騨高山ウルトラマラソンの開催に伴う課題と、今後の在り方について",
      "スポーツ・文化",
    ],
    ["人口減少と女性・若者の都市部への流出問題について", "行政・議会"],
    [
      "５歳児健診を活かした早期発達支援と多職種連携の体制強化について",
      "健康・医療",
    ],
    ["依存症支援とスティグマ解消に向けた地域体制の強化について", "健康・医療"],
    ["リチウム蓄電池等の適正な処理について", "環境・脱炭素"],
    ["加齢性難聴の早期発見について", "健康・医療"],
    ["ＤＸの活用推進について", "行政・議会"],
    ["枠配分方式の予算編成について", "行政・議会"],
  ])("%s → %s", (title, label) => {
    expect(assignCategory(title).label).toBe(label);
  });

  it("「地域資源」は足していないので、益田 5 の題名は その他 のまま", () => {
    expect(
      assignCategory("農と地域資源を活かした心豊かな暮らしの創出について").label
    ).toBe("その他");
  });

  it("合う分野がない題名は その他 のまま", () => {
    expect(assignCategory("多死社会を見据えた市の役割について").label).toBe(
      "その他"
    );
  });

  // 令和7年第5回定例会（9月）の一般質問に合わせて足した言葉
  it.each([
    ["ひだ木遊館木っずテラスについて", "子育て・教育"],
    ["ＲＳウイルス感染症について", "健康・医療"],
    ["水道の危機管理について", "防災・安全"],
    ["消費者トラブルの被害防止策について", "防災・安全"],
    ["特定外来生物防除について", "環境・脱炭素"],
    ["車両による騒音対策について", "環境・脱炭素"],
    ["高山市ポイ捨て等及び路上喫煙禁止条例について", "環境・脱炭素"],
    [
      "市の「稼ぐ力」を支えるＢｔｏＢ型シティプロモーション機能の整備について",
      "観光・地域振興",
    ],
    ["獣害の対応について", "産業・農林水産"],
  ])("%s → %s", (title, label) => {
    expect(assignCategory(title).label).toBe(label);
  });

  it("「ＲＳウイルス」で、令和8年12月の高齢者ＲＳウイルス感染症も 健康・医療 に移る", () => {
    expect(assignCategory("高齢者ＲＳウイルス感染症について").label).toBe(
      "健康・医療"
    );
  });

  it.each([
    "エアコンの設置について",
    "核兵器禁止条約に対する市長の考えについて",
    "戦後８１年以後も「平和の思い」をしっかり語り継ぐべき社会的使命と、その継承活動について",
    "消費者の権利について",
  ])("足していない言葉の題名は その他 のまま：%s", (title) => {
    expect(assignCategory(title).label).toBe("その他");
  });

  // 令和5年第4回定例会（9月）の一般質問に合わせて足した言葉
  it.each([
    ["インボイス制度導入への対応について", "産業・農林水産"],
    ["マイナンバーカード・マイナ保険証について", "行政・議会"],
    ["異常気象対策として命を守るエアコン設置について", "健康・医療"],
    ["円空展にちなんで", "スポーツ・文化"],
    ["死刑制度について", "警察・人権"],
    ["外来種駆除について", "環境・脱炭素"],
    ["新たなホテル計画に対する規制について", "交通・まちづくり"],
    ["地域のブランディングについて", "観光・地域振興"],
    ["市有施設の管理運営の在り方について", "行政・議会"],
    ["市役所各部署の在り方について", "行政・議会"],
    ["将来を見据えた図書館運営について", "スポーツ・文化"],
    ["パートナーシップ宣誓制度について", "警察・人権"],
    ["インバウンドの対応について", "観光・地域振興"],
    ["シェアリングエコノミーの活用について", "産業・農林水産"],
    ["８０５０問題について", "高齢者・福祉"],
    ["水害における被災家屋認定の官民連携について", "防災・安全"],
  ])("%s → %s", (title, label) => {
    expect(assignCategory(title).label).toBe(label);
  });

  it("「外来種駆除」は、令和8年12月の「特定外来種…」の題を動かさない", () => {
    expect(
      assignCategory(
        "特定外来種「クビアカツヤカミキリ」の市内初確認に伴う対策と農家等への支援について"
      ).label
    ).toBe("産業・農林水産");
  });

  // 令和5年第3回定例会（6月）の一般質問に合わせて足した言葉
  it.each([
    [
      "今年１０周年を迎えるペルー共和国ウルバンバ郡との友好都市提携において、これを契機とし、より互恵的で発展性の高い新たな関係性の構築を目指すことについて",
      "観光・地域振興",
    ],
    [
      "伝統的建造物群保存地区拡大事業の進捗と選定における課題について",
      "スポーツ・文化",
    ],
    ["放課後等デイサービスの支給日数について", "高齢者・福祉"],
    ["マイナ保険証について", "行政・議会"],
    ["食と農が持つ多面的な役割の創出について", "産業・農林水産"],
    ["未婚率の増加対策について", "子育て・教育"],
    ["自転車乗車用ヘルメットの着用について", "防災・安全"],
    ["フレイル予防について", "高齢者・福祉"],
    ["大八賀川整備と大島ダムについて", "防災・安全"],
    ["市民との対話の充実について", "行政・議会"],
    ["たかやま共創ミーティングについて", "行政・議会"],
    ["帯状疱疹について", "健康・医療"],
    ["高山市移住戦略について", "観光・地域振興"],
    ["パートナーシップ制度について", "警察・人権"],
  ])("%s → %s", (title, label) => {
    expect(assignCategory(title).label).toBe(label);
  });

  it("「ホテル計画」は、6月の旅館・ホテルの買収の題を 観光・地域振興 のままにする", () => {
    expect(
      assignCategory(
        "外国資本による温泉地の旅館・ホテルの加速度的な買収について"
      ).label
    ).toBe("観光・地域振興");
  });
});

const mockQuestion: GeneralQuestion = {
  id: "q-001",
  council_session_id: "session-1",
  question_type: "general",
  questioner_name: "山田花子",
  questioner_party: "テスト会派",
  questioner_number: 1,
  session_day: 1,
  question_order: 1,
  summary: "保育所の待機児童解消と耐震化促進について質問。",
  topics: [
    {
      title: "保育所の待機児童対策",
      question_summary: "待機児童の解消策は？",
      answer_summary: "令和9年度中に解消予定。",
      answerer_role: "子ども未来局長",
      answerer_name: "田中一郎",
    },
    {
      title: "木造密集市街地の耐震化促進",
      question_summary: "補助を拡充せよ。",
      answer_summary: "令和8年度から150万円に引き上げ。",
      answerer_role: "住宅都市局長",
      answerer_name: "松本雅彦",
    },
  ],
  source_url: null,
  publish_status: "published",
  created_at: "2026-04-01T00:00:00Z",
  updated_at: "2026-04-01T00:00:00Z",
};

describe("buildTopicGroups", () => {
  it("トピックをカテゴリ別に分類する", () => {
    const groups = buildTopicGroups([mockQuestion]);
    const labels = groups.map((g) => g.categoryLabel);
    expect(labels).toContain("子育て・教育");
    expect(labels).toContain("防災・安全");
  });

  it("各グループにentryが含まれる", () => {
    const groups = buildTopicGroups([mockQuestion]);
    const childCare = groups.find((g) => g.categoryLabel === "子育て・教育");
    expect(childCare?.entries).toHaveLength(1);
    expect(childCare?.entries[0].questioner.id).toBe("q-001");
  });

  it("単一トピックのカードはtopicCount=1でトピック名をtitleに使う", () => {
    const groups = buildTopicGroups([mockQuestion]);
    const childCare = groups.find((g) => g.categoryLabel === "子育て・教育");
    const entry = childCare?.entries[0];
    expect(entry?.topicCount).toBe(1);
    expect(entry?.title).toBe("保育所の待機児童対策");
  });

  it("同一議員・同一カテゴリの複数トピックは1枚にマージされる", () => {
    const q: GeneralQuestion = {
      id: "q-002",
      council_session_id: "session-1",
      question_type: "general",
      questioner_name: "鈴木一郎",
      questioner_party: null,
      questioner_number: 2,
      session_day: 1,
      question_order: 2,
      summary: "火災警報が平成以降一度も発令されていない実態を指摘。",
      topics: [
        {
          title: "火災警報の発令基準について",
          question_summary: "発令基準の見直しを。",
          answer_summary: "制度の検討を進める。",
          answerer_role: "消防局長",
          answerer_name: "鈴木一郎",
        },
        {
          title: "林野火災注意報の導入について",
          question_summary: "林野火災への対応は？",
          answer_summary: "林野火災注意報の導入を検討する。",
          answerer_role: "消防局長",
          answerer_name: "鈴木一郎",
        },
        {
          title: "災害時のプッシュ型情報発信の必要性",
          question_summary: "住民への情報発信を強化せよ。",
          answer_summary: "プッシュ通知の拡充を検討する。",
          answerer_role: "総務企画局長",
          answerer_name: "佐藤次郎",
        },
      ],
      source_url: null,
      publish_status: "published",
      created_at: "2026-04-01T00:00:00Z",
      updated_at: "2026-04-01T00:00:00Z",
    };

    const groups = buildTopicGroups([q]);
    const bousai = groups.find((g) => g.categoryLabel === "防災・安全");
    expect(bousai?.entries).toHaveLength(1);
    const entry = bousai?.entries[0];
    expect(entry?.topicCount).toBe(3);
    // merged block uses first topic's title; N件 badge shows the count
    expect(entry?.title).toBe("火災警報の発令基準について");
    // block_summary がない場合は最初のトピックの answer_summary を使う
    expect(entry?.answerSummary).toBe("制度の検討を進める。");
    // まとめたカードは、大項目の題名をすべて持つ（高山市版で追加）
    expect(entry?.titles).toEqual([
      "火災警報の発令基準について",
      "林野火災注意報の導入について",
      "災害時のプッシュ型情報発信の必要性",
    ]);
  });

  it("同一議員でもカテゴリが異なれば別カードになる", () => {
    const q: GeneralQuestion = {
      id: "q-003",
      council_session_id: "session-1",
      question_type: "general",
      questioner_name: "テスト議員",
      questioner_party: null,
      questioner_number: 3,
      session_day: 1,
      question_order: 3,
      summary: "防災と交通について質問。",
      topics: [
        {
          title: "火災警報の改善について",
          question_summary: "警報基準の見直しを。",
          answer_summary: "検討する。",
          answerer_role: "消防局長",
          answerer_name: "A",
        },
        {
          title: "地下鉄延伸計画の現状について",
          question_summary: "地下鉄延伸の見通しは？",
          answer_summary: "条例改正を検討する。",
          answerer_role: "道路下水道局長",
          answerer_name: "B",
        },
      ],
      source_url: null,
      publish_status: "published",
      created_at: "2026-04-01T00:00:00Z",
      updated_at: "2026-04-01T00:00:00Z",
    };

    const groups = buildTopicGroups([q]);
    const labels = groups.map((g) => g.categoryLabel);
    expect(labels).toContain("防災・安全");
    expect(labels).toContain("交通・まちづくり");

    const bousai = groups.find((g) => g.categoryLabel === "防災・安全");
    const kotsu = groups.find((g) => g.categoryLabel === "交通・まちづくり");
    expect(bousai?.entries).toHaveLength(1);
    expect(kotsu?.entries).toHaveLength(1);
    expect(bousai?.entries[0].topicCount).toBe(1);
    expect(kotsu?.entries[0].topicCount).toBe(1);
  });

  it("空配列は空グループを返す", () => {
    expect(buildTopicGroups([])).toHaveLength(0);
  });
});
