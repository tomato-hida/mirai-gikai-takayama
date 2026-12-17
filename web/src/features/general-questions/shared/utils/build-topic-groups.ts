import type { GeneralQuestion, GeneralQuestionTopic } from "../types";
import { questionHasAnswers } from "./answer-status";

export type TopicEntry = {
  title: string;
  /** カードにまとめた大項目の題名すべて（1件だけなら title と同じ1つ）。高山市版で追加 */
  titles: string[];
  questionSummary: string;
  answerSummary: string;
  answererRole: string;
  answererName: string;
  topicCount: number;
  questioner: {
    id: string;
    name: string;
    party: string | null;
  };
  /** 質問した日（"2026-09-15"）。高山市版で追加。無ければ null */
  questionDate: string | null;
  /** その質問（議員ごと）に答弁が1つでも入っているか。高山市版で追加。無ければ「通告だけ」の文言 */
  hasAnswers: boolean;
};

export type TopicGroup = {
  categoryLabel: string;
  iconName: string;
  entries: TopicEntry[];
};

const CATEGORY_MAP: Array<{
  label: string;
  iconName: string;
  keywords: string[];
}> = [
  {
    label: "子育て・教育",
    iconName: "Baby",
    keywords: [
      "保育",
      "子ども",
      "給食",
      "学校",
      "育児",
      "児童",
      "教育",
      "不登校",
      "教員",
      "修学",
      "進路",
      "学び",
      "義務教育",
      "外国人児童",
      "部活",
      "チャイルドシート",
      "不妊",
      "病児",
      "貸出し",
      "指導者",
      "人材バンク",
      "地域移行",
      // 高山市版で追加（令和8年第5回定例会の一般質問に合わせて）
      "こども",
      "育英",
      // 高山市版で追加（令和8年第4回・第6回定例会の一般質問に合わせて。題名の英字は全角）
      "大学連携",
      "セミナー",
      // 高山市版で追加（令和8年第2回定例会の一般質問に合わせて）
      "離籍",
      // 高山市版で追加（令和7年第2回定例会の一般質問に合わせて）
      "ヤングケアラー",
      "いじめ",
      // 高山市版で追加（令和7年第4回定例会の一般質問に合わせて）
      "子育て",
      // 高山市版で追加（令和7年第5回定例会の一般質問に合わせて。題名の英字は全角）
      "木遊館",
      // 高山市版で追加（令和7年第6回定例会の一般質問に合わせて）
      "探究学習",
      // 高山市版で追加（令和6年第5回定例会の一般質問に合わせて）
      "ＧＩＧＡスクール",
      // 高山市版で追加（令和6年第4回定例会の一般質問に合わせて）
      "開学",
      "結婚支援",
      // 高山市版で追加（令和6年第3回定例会の一般質問に合わせて）
      "木育",
    ],
  },
  {
    label: "健康・医療",
    iconName: "Stethoscope",
    keywords: [
      "ワクチン",
      "医療",
      "コロナ",
      "健康",
      "HPV",
      "衛生",
      "後遺症",
      "肺炎",
      "接種",
      "病院",
      "臍帯血",
      "周知強化と提供",
      // 高山市版で追加（令和8年第5回定例会の一般質問に合わせて）
      "透析",
      // 高山市版で追加（令和8年第2回定例会の一般質問に合わせて）
      "メンタル",
      "がん",
      "処方",
      // 高山市版で追加（令和7年第4回定例会の一般質問に合わせて）
      "健診",
      "依存症",
      "難聴",
      // 高山市版で追加（令和7年第5回定例会の一般質問に合わせて。題名の英字は全角）
      "ＲＳウイルス",
      // 高山市版で追加（令和7年第6回定例会の一般質問に合わせて）
      "オーバードーズ",
      // 高山市版で追加（令和6年第4回定例会の一般質問に合わせて）
      "熱中症",
    ],
  },
  {
    label: "防災・安全",
    iconName: "Shield",
    keywords: [
      "耐震",
      "避難",
      "防災",
      "減災",
      "災害",
      "安全",
      "火災",
      "発令",
      "警報",
      "注意報",
      "林野",
      "車中泊",
      "南海トラフ",
      "地震防災",
      "地震対策",
      "防災対応",
      // 高山市版で追加（令和8年第5回定例会の一般質問に合わせて）
      "豪雨",
      "防犯",
      // 高山市版で追加（令和8年第2回定例会の一般質問に合わせて）
      "救急",
      // 高山市版で追加（令和7年第2回定例会の一般質問に合わせて）
      "雪下ろし",
      // 高山市版で追加（令和7年第5回定例会の一般質問に合わせて。題名の英字は全角）
      "危機管理",
      "消費者トラブル",
      // 高山市版で追加（令和7年第6回定例会の一般質問に合わせて）
      "クマ",
      // 高山市版で追加（令和6年第5回定例会の一般質問に合わせて）
      "消防用水利",
      // 高山市版で追加（令和6年第3回定例会の一般質問に合わせて）
      "消防本部",
      "業務継続計画",
    ],
  },
  {
    label: "高齢者・福祉",
    iconName: "Heart",
    keywords: [
      "高齢者",
      "移動支援",
      "国民健康保険",
      "デジタルデバイド",
      "福祉",
      "介護",
      "障害",
      "老人",
      "孤立",
      "独居",
      "点字",
      "障がい",
      "当事者意見",
      // 高山市版で追加（令和8年第5回定例会の一般質問に合わせて）
      "居住支援",
      "社会参加",
      // 高山市版で追加（令和8年第4回・第6回定例会の一般質問に合わせて。題名の英字は全角）
      "認知症",
      "保養施設",
      // 高山市版で追加（令和8年第2回定例会の一般質問に合わせて）
      "終末期",
      // 高山市版で追加（令和7年第2回定例会の一般質問に合わせて）
      "暖房費",
      "ひきこもり",
      // 高山市版で追加（令和7年第6回定例会の一般質問に合わせて）
      "生活保護",
      "相談支援専門員",
      // 高山市版で追加（令和6年第5回定例会の一般質問に合わせて）
      "外出支援",
      "慰霊",
      // 高山市版で追加（令和6年第4回定例会の一般質問に合わせて）
      "暮らしを応援",
      // 高山市版で追加（令和6年第3回定例会の一般質問に合わせて）
      "社会保障",
    ],
  },
  {
    label: "交通・まちづくり",
    iconName: "Building2",
    keywords: [
      "渋滞",
      "空港",
      "交通",
      "滑走路",
      "道路",
      "鉄道",
      "バス",
      "地下鉄",
      "まちづくり",
      "再開発",
      "無電柱",
      "橋梁",
      "駐輪",
      "渡船",
      "動く歩道",
      "住宅",
      "民泊",
      "バリアフリー",
      "MaaS",
      "余裕期間",
      "公共工事",
      "施工",
      "相談窓口",
      "利用実績",
      // 高山市版で追加（令和8年第5回定例会の一般質問に合わせて）
      "駐車場",
      // 高山市版で追加（令和8年第4回・第6回定例会の一般質問に合わせて。題名の英字は全角）
      "上下水道",
      "下水道",
      "除雪",
      "放置車両",
      "景観",
      // 高山市版で追加（令和8年第2回定例会の一般質問に合わせて）
      "公園の整備",
      "建築",
      "まちなか",
      // 高山市版で追加（令和7年第2回定例会の一般質問に合わせて）
      "浄化槽",
      // 高山市版で追加（令和7年第6回定例会の一般質問に合わせて）
      "縦貫",
      // 高山市版で追加（令和6年第5回定例会の一般質問に合わせて）
      "空き家",
      "３Ｄ都市モデル",
      // 高山市版で追加（令和6年第4回定例会の一般質問に合わせて）
      "土地利用",
      // 高山市版で追加（令和6年第3回定例会の一般質問に合わせて）
      "市道",
    ],
  },
  {
    label: "環境・脱炭素",
    iconName: "Leaf",
    keywords: [
      "太陽光",
      "省エネ",
      "カーボン",
      "再生可能",
      "環境保全",
      "脱炭素",
      "ゼロカーボン",
      "温室効果",
      "海洋ごみ",
      "漂着",
      "植栽",
      // 高山市版で追加（令和8年第5回定例会の一般質問に合わせて）
      "ごみ",
      "温暖化",
      // 高山市版で追加（令和8年第4回・第6回定例会の一般質問に合わせて。題名の英字は全角）
      "地熱",
      "ＬＥＤ",
      "桜",
      "河川美化",
      "国定公園",
      // 高山市版で追加（令和8年第2回定例会の一般質問に合わせて）
      "産業廃棄物",
      // 高山市版で追加（令和7年第4回定例会の一般質問に合わせて）
      "蓄電池",
      // 高山市版で追加（令和7年第5回定例会の一般質問に合わせて。題名の英字は全角）
      "外来生物",
      "騒音",
      "ポイ捨て",
      // 高山市版で追加（令和7年第6回定例会の一般質問に合わせて）
      "不法投棄",
      // 高山市版で追加（令和6年第4回定例会の一般質問に合わせて）
      "自然資源",
      // 高山市版で追加（令和6年第3回定例会の一般質問に合わせて）
      "産廃",
    ],
  },
  {
    label: "スポーツ・文化",
    iconName: "Trophy",
    keywords: [
      "スポーツ",
      "eスポーツ",
      "アスリート",
      "スタジアム",
      "博物館",
      "公民館",
      "城",
      "ドーム",
      "能楽",
      "伝統文化",
      "伝統芸能",
      "万葉",
      "文化芸術",
      "担いクラブ",
      // 高山市版で追加（令和8年第5回定例会の一般質問に合わせて）
      "ゴルフ",
      "文化財",
      // 高山市版で追加（令和8年第4回・第6回定例会の一般質問に合わせて。題名の英字は全角）
      "民俗資料",
      "飛騨の里",
      // 高山市版で追加（令和7年第2回定例会の一般質問に合わせて）
      "自治体史",
      "顕彰",
      // 高山市版で追加（令和7年第4回定例会の一般質問に合わせて）
      "マラソン",
      // 高山市版で追加（令和7年第6回定例会の一般質問に合わせて）
      "歴史文化",
      "生活文化センター",
      // 高山市版で追加（令和6年第5回定例会の一般質問に合わせて）
      "化石",
      // 高山市版で追加（令和6年第3回定例会の一般質問に合わせて）
      "風土記",
      "木造建造物",
    ],
  },
  {
    label: "観光・地域振興",
    iconName: "Globe",
    keywords: [
      "観光",
      "誘客",
      "欧州",
      "パリ",
      "振興",
      "地方創生",
      "国際",
      "外国人",
      "多文化",
      "共生",
      "漁港",
      "漁村",
      "海業",
      "アウトバウンド",
      "地域交流",
      // 高山市版で追加（令和8年第4回・第6回定例会の一般質問に合わせて。題名の英字は全角）
      "宿泊税",
      // 高山市版で追加（令和8年第2回定例会の一般質問に合わせて）
      "関係人口",
      "温泉",
      // 高山市版で追加（令和7年第4回定例会の一般質問に合わせて。題名の英字は全角）
      "Ｂｒｉｄｇｅ",
      // 高山市版で追加（令和7年第5回定例会の一般質問に合わせて。題名の英字は全角）
      "シティプロモーション",
      // 高山市版で追加（令和6年第5回定例会の一般質問に合わせて）
      "チャオ御岳",
      "姉妹友好都市",
      // 高山市版で追加（令和6年第4回定例会の一般質問に合わせて）
      "地域活性化",
      // 高山市版で追加（令和6年第3回定例会の一般質問に合わせて）
      "マンホールカード",
    ],
  },
  {
    label: "産業・農林水産",
    iconName: "Sprout",
    keywords: [
      "農業",
      "農林水産",
      "農産物",
      "農業大学校",
      "茶",
      "侵入防止柵",
      "鳥獣",
      "除草",
      "ジビエ",
      "受刑者",
      "中小企業",
      "産業人材",
      "募集人員",
      // 高山市版で追加（令和8年第5回定例会の一般質問に合わせて）
      "畜産",
      "林業",
      "農家",
      "産業",
      // 高山市版で追加（令和8年第4回・第6回定例会の一般質問に合わせて。題名の英字は全角）
      "農地",
      "圃場",
      "森林",
      "物価高騰",
      "地域経済",
      "労働力",
      "データセンター",
      // 高山市版で追加（令和8年第2回定例会の一般質問に合わせて）
      "事業承継",
      "キャリア",
      "賃上げ",
      // 高山市版で追加（令和7年第2回定例会の一般質問に合わせて）
      "米の供給",
      "牛乳",
      // 高山市版で追加（令和7年第4回定例会の一般質問に合わせて）
      "耕作放棄地",
      "肉用牛",
      // 高山市版で追加（令和7年第5回定例会の一般質問に合わせて。題名の英字は全角）
      "獣害",
      // 高山市版で追加（令和7年第6回定例会の一般質問に合わせて）
      "労働環境",
      // 高山市版で追加（令和6年第5回定例会の一般質問に合わせて）
      "みどりの食料",
      // 高山市版で追加（令和6年第4回定例会の一般質問に合わせて）
      "スキマバイト",
      // 高山市版で追加（令和6年第3回定例会の一般質問に合わせて）
      "おが粉",
      "種苗",
      "賃金",
    ],
  },
  {
    label: "警察・人権",
    iconName: "Scale",
    keywords: [
      "ストーカー",
      "拉致",
      "人権",
      "薬物",
      "加害者",
      "被害者",
      "禁止命令",
      "警察",
      "暑熱",
      "ファンベスト",
      "広報啓発",
      "改正法の周知",
      // 高山市版で追加（令和8年第4回・第6回定例会の一般質問に合わせて。題名の英字は全角）
      "ジェンダー",
      // 高山市版で追加（令和7年第6回定例会の一般質問に合わせて）
      "女性活躍",
      // 高山市版で追加（令和6年第3回定例会の一般質問に合わせて）
      "再犯防止",
    ],
  },
  {
    label: "行政・議会",
    iconName: "Landmark",
    keywords: [
      "防災庁",
      "副首都",
      "被害想定",
      "庁内連携",
      "組織改正",
      "行政",
      "財政",
      // 高山市版で追加（令和8年第5回定例会の一般質問に合わせて）
      "広域連携",
      // 高山市版で追加（令和8年第4回・第6回定例会の一般質問に合わせて。題名の英字は全角）
      "市政運営",
      "ＳＮＳ",
      "サイバー",
      "市職員",
      "ＡＩエージェント",
      // 高山市版で追加（令和8年第2回定例会の一般質問に合わせて）
      "投票",
      "総合計画",
      "マニフェスト",
      // 高山市版で追加（令和7年第2回定例会の一般質問に合わせて）
      "公共調達",
      "公契約",
      "窓口",
      "稼ぐ自治体",
      "受益者負担",
      // 高山市版で追加（令和7年第4回定例会の一般質問に合わせて）
      "部局横断",
      "人口減少",
      "ＤＸ",
      "予算編成",
      // 高山市版で追加（令和7年第6回定例会の一般質問に合わせて）
      "ふるさと納税",
      // 高山市版で追加（令和6年第5回定例会の一般質問に合わせて）
      "町内会",
      "公共施設等総合管理計画",
      "会計年度任用職員",
      "自衛官",
      "市民協働",
      "１０３万円",
      "全戸配布",
      // 高山市版で追加（令和6年第4回定例会の一般質問に合わせて）
      "公益通報",
      "公約",
      "情報配信",
      "指定管理",
      "入札",
      // 高山市版で追加（令和6年第3回定例会の一般質問に合わせて）
      "ネーミングライツ",
      "市民参加",
      "地方自治法",
    ],
  },
];

export function assignCategory(topicTitle: string): {
  label: string;
  iconName: string;
} {
  for (const cat of CATEGORY_MAP) {
    if (cat.keywords.some((kw) => topicTitle.includes(kw))) {
      return { label: cat.label, iconName: cat.iconName };
    }
  }
  return { label: "その他", iconName: "Circle" };
}

function buildEntry(
  q: GeneralQuestion,
  topics: GeneralQuestionTopic[]
): TopicEntry {
  const first = topics[0];
  // block_summary がある場合（複数トピック統合時にAI生成）はそれを優先
  // ない場合は最初のトピックのQ/Aを使う（最後のトピックはタイトルと不一致になるため）
  const useBlockSummary = !!first.block_summary;
  return {
    title: first.title,
    titles: topics.map((t) => t.title),
    questionSummary: first.question_summary,
    answerSummary: first.block_summary ?? first.answer_summary,
    answererRole: useBlockSummary ? "" : first.answerer_role,
    answererName: useBlockSummary ? "" : first.answerer_name,
    topicCount: topics.length,
    questioner: {
      id: q.id,
      name: q.questioner_name,
      party: q.questioner_party,
    },
    questionDate: q.question_date ?? null,
    hasAnswers: questionHasAnswers(q),
  };
}

export function buildTopicGroups(questions: GeneralQuestion[]): TopicGroup[] {
  // Group consecutive same-category topics per questioner into blocks.
  // This preserves natural Q&A blocks while still merging related sub-topics
  // (e.g. 10 fire-alarm exchanges → 1 card), without bundling unrelated themes
  // that happen to share a category (e.g. international exchange ≠ neighborhood assoc).
  const blocks: Array<{
    q: GeneralQuestion;
    topics: GeneralQuestionTopic[];
    iconName: string;
    categoryLabel: string;
  }> = [];

  for (const q of questions) {
    let currentBlock: (typeof blocks)[0] | null = null;

    for (const t of q.topics) {
      const { label, iconName } = assignCategory(t.title);

      if (currentBlock && currentBlock.categoryLabel === label) {
        currentBlock.topics.push(t);
      } else {
        currentBlock = { q, topics: [t], iconName, categoryLabel: label };
        blocks.push(currentBlock);
      }
    }
  }

  const categoryMap = new Map<string, TopicGroup>();

  for (const { q, topics, iconName, categoryLabel } of blocks) {
    const entry = buildEntry(q, topics);
    const existing = categoryMap.get(categoryLabel);
    if (existing) {
      existing.entries.push(entry);
    } else {
      categoryMap.set(categoryLabel, {
        categoryLabel,
        iconName,
        entries: [entry],
      });
    }
  }

  const orderedLabels = [...CATEGORY_MAP.map((c) => c.label), "その他"].filter(
    (l) => categoryMap.has(l)
  );

  return orderedLabels.map((l) => categoryMap.get(l) as TopicGroup);
}
