import { ExternalLink } from "lucide-react";
import { Fragment, type ReactNode } from "react";
import {
  ChatBubbleAnswer,
  ChatBubbleQuestion,
} from "@/components/chat/chat-bubbles";
import { siteConfig } from "@/config/site.config";
import { toSafeExternalUrl } from "@/lib/utils/safe-url";
import type {
  CommitteeExchangeView,
  CommitteePartRow,
  CommitteePetitionView,
  CommitteePointRow,
  CommitteeReviewRecord,
} from "../../shared/types";
import {
  buildCommitteeReviewView,
  PARTS_EXPLANATION_NOTE,
  POINT_ROUND_HEADING,
  RONTEN_SOURCES_HEADING,
} from "../../shared/utils/build-committee-review-view";

// 論点の表：幅の狭い画面（sm 未満）では1つの論点を1つの箱に縦に積む。
// 列の名前は data-label を ::before で出す（HTML の文には入らない）
const ROW = "align-top max-sm:block max-sm:border max-sm:border-gray-300";
const CELL = "border border-gray-300 px-2 py-2 max-sm:block max-sm:border-0";
const CELL_COUNT = `${CELL} max-sm:pt-0 max-sm:before:content-[attr(data-label)]`;
const CELL_WHO = `${CELL_COUNT} max-sm:empty:hidden`;
// 質疑が0の論点は「質疑は記録に見当たらない」だけを出す（飾りの「質疑：」を重ねない）
const CELL_COUNT_ZERO = `${CELL} max-sm:pt-0`;

/** 委員会の一覧から飛ぶ先（1つ目の委員会の欄に付ける） */
export const COMMITTEE_REVIEW_ANCHOR = "committee-review";

/** 出典のすぐあとのリンクの文言（2026-12-12） */
export const MINUTES_LINK_LABEL = "会議録検索システムを見る";

/** 開け閉めのボタンの文言 */
export const EXPAND_LABEL = "続きを開く";
export const COLLAPSE_LABEL = "たたむ";

/** やり取り（委員間討議の発言）がこの数以上のときだけ、閉じた状態で高さを抑える（2つ以下は抑えない） */
export const CLAMP_MIN_EXCHANGES = 3;

// 質疑の一覧。閉じた状態は高さを抑えてはみ出した分を隠し、下の端を薄く消す。
// 文字は描かれたままなので、見えている文字（innerText）には全部入る。
// display: none・visibility: hidden・hidden 属性・content-visibility・閉じた <details> は使わない
const EXCHANGES =
  "flex flex-col gap-8 border-t border-gray-300 px-3 py-5 pc:px-5";
const STATEMENTS =
  "flex flex-col gap-5 border-t border-gray-300 px-3 py-5 pc:px-5";
const EXCHANGES_CLAMP =
  "relative max-h-[600px] overflow-hidden peer-checked:max-h-none peer-checked:overflow-visible " +
  "after:pointer-events-none after:absolute after:inset-x-0 after:bottom-0 after:h-20 " +
  "after:bg-linear-to-t after:from-white after:to-transparent peer-checked:after:hidden";
// 区切りを持つ議案（3月の議第28号）：区切りごとに畳み、閉じた高さは 240px（案B）
const PART_CLAMP = EXCHANGES_CLAMP.replace("max-h-[600px]", "max-h-[240px]");
// どの議案についての問いかの札（令和5年12月の指定管理者の一括審査2つ）：この議案についての問いは目立つ色（塗り）、
// ほかの議案についての問いは控えめな色（枠線）
// 狭い幅で2行に折れても詰まって見えないように、角の丸い四角（inline-block・行の間を少しあける）。議案番号の途中では折らない
const ABOUT_BILLS_SELF =
  "inline-block rounded-md bg-primary px-2 py-0.5 leading-snug font-semibold text-primary-foreground";
const ABOUT_BILLS_OTHER =
  "inline-block rounded-md border border-gray-300 px-2 py-0.5 leading-snug text-mirai-text-secondary";

/** 札の文の中の議案番号（「議第145号」）を、途中で折らない */
function AboutBillsLabel({ label }: { label: string }) {
  const parts = label.split(/(議第[0-9０-９]+号)/);
  return (
    <>
      {parts.map((p, i) =>
        /^議第[0-9０-９]+号$/.test(p) ? (
          // biome-ignore lint/suspicious/noArrayIndexKey: 文を切っただけの並びで、変わらない
          <span key={i} className="whitespace-nowrap">
            {p}
          </span>
        ) : (
          p
        )
      )}
    </>
  );
}

/** 区切りの見出しの日付（「令和8年3月16日」）と問いの数（「79問」）を、途中で折らない。文字は変えない */
function PartHeading({ heading }: { heading: string }) {
  const parts = heading.split(/(令和[0-9元]+年[0-9]+月[0-9]+日|[0-9]+問$)/);
  return (
    <>
      {parts.map((p, i) =>
        // 分けた並びの奇数番目が、日付か問いの数
        i % 2 === 1 ? (
          // biome-ignore lint/suspicious/noArrayIndexKey: 文を切っただけの並びで、変わらない
          <span key={i} className="whitespace-nowrap">
            {p}
          </span>
        ) : (
          p
        )
      )}
    </>
  );
}
// 区切りの表：幅の狭い画面（sm 未満）では1つの区切りを1つの箱に積む。審査の日と質疑の数は途中で折らない
const PART_CELL_NOWRAP = `${CELL_COUNT} whitespace-nowrap`;

interface CommitteeReviewSectionProps {
  reviews: CommitteeReviewRecord[];
  /**
   * いま見ている議案の番号。どの議案についての問いかの札がある一括審査（令和5年12月の指定管理者の2つ）で、
   * 「この議案」の札と数に使う。区切りを持つ議案では、質疑の区切りの見出しの頭に付ける。ほかの審査の画面は変わらない
   */
  billNumber?: string | null;
}

/**
 * 高山市版: 議案の詳細ページの「委員会の審査」の欄。
 * やさしい版・くわしい版で同じものを出す。委員会の審査が無い議案では何も出さない。
 * 質疑の一覧は、はじめから全部描き、3問以上なら閉じた状態で高さを抑える（「続きを開く」で全部見える）。
 */
export function CommitteeReviewSection({
  reviews,
  billNumber = null,
}: CommitteeReviewSectionProps) {
  if (reviews.length === 0) {
    return null;
  }
  return (
    <>
      {reviews.map((record, i) => (
        <CommitteeReview
          key={record.committee_name}
          view={buildCommitteeReviewView(record, billNumber)}
          anchorId={i === 0 ? COMMITTEE_REVIEW_ANCHOR : undefined}
          toggleId={`committee-review-toggle-${i}`}
          discussionToggleId={`committee-review-discussion-toggle-${i}`}
          afterVoteToggleId={`committee-review-after-vote-toggle-${i}`}
          proposalToggleId={`committee-review-proposal-toggle-${i}`}
          petitionToggleId={`committee-review-petition-toggle-${i}`}
        />
      ))}
    </>
  );
}

function CommitteeReview({
  view,
  anchorId,
  toggleId,
  discussionToggleId,
  afterVoteToggleId,
  proposalToggleId,
  petitionToggleId,
}: {
  view: ReturnType<typeof buildCommitteeReviewView>;
  anchorId?: string;
  toggleId: string;
  discussionToggleId: string;
  afterVoteToggleId: string;
  proposalToggleId: string;
  /** 請願の審査の塊の開け閉めの id の頭（請願の審査だけ使う） */
  petitionToggleId: string;
}) {
  const minutesSearchUrl = toSafeExternalUrl(
    siteConfig.councilMinutesSearchUrl
  );
  return (
    // 飛んだ先で見出しが固定のヘッダー（1000px 未満は下端 80px、以上は 2段で 128px）に隠れないように
    <section
      id={anchorId}
      className="my-8 scroll-mt-24 pc:scroll-mt-36"
      aria-label={`委員会の審査（${view.committeeName}）`}
    >
      <h2 className="text-[22px] font-bold mb-4">委員会の審査</h2>
      <div className="bg-white rounded-lg border p-5 pc:p-6 space-y-6 break-words">
        <ul className="space-y-1 text-sm leading-relaxed">
          {view.summaryLines.map((line, i) => (
            // 同じ日の論点整理が3回ある一括審査（令和5年12月 議第106〜108号）では、同じ文の行が並ぶので、何行目かも鍵に入れる
            <li key={`${i}:${line}`}>{line}</li>
          ))}
        </ul>

        {/* 採決のあとの協議（令和6年3月の議第39号から。ある議案だけ）。結果の行のすぐ下に置く */}
        {view.afterVote && (
          <AfterVoteBlock
            afterVote={view.afterVote}
            toggleId={afterVoteToggleId}
          />
        )}

        {/* 採決のあとの理事者の発言（ある議案だけ）。結果の行の下に置く */}
        {view.after && (
          <div className="text-sm leading-relaxed">
            <p className="font-semibold">{view.after.heading}</p>
            <p className="mt-1 text-xs text-mirai-text-secondary">
              {view.after.note}
            </p>
            <div className="mt-2 space-y-2">
              {view.after.lines.map((line) => (
                <p key={line}>{line}</p>
              ))}
            </div>
          </div>
        )}

        <div className="space-y-1 text-xs leading-relaxed text-mirai-text-secondary">
          {view.notes.map((note) => (
            <p key={note}>{note}</p>
          ))}
        </div>

        {/* 請願の審査（令和5年6月の請願第1号）だけ：塊を記録の日の順に（論点整理・参考人招致・2回目の論点整理・紹介議員への質疑・委員間討議・採決）。
            ほかの審査は前のまま（同じ HTML） */}
        {view.petition ? (
          <PetitionBlocks
            petition={view.petition}
            discussion={view.discussion}
            toggleId={petitionToggleId}
            discussionToggleId={discussionToggleId}
          />
        ) : (
          <StandardBlocks
            view={view}
            toggleId={toggleId}
            discussionToggleId={discussionToggleId}
            proposalToggleId={proposalToggleId}
          />
        )}

        <div>
          <p className="text-xs leading-relaxed text-mirai-text-secondary">
            {view.sourceText}
          </p>
          {/* 高山市版: 出典のすぐあとに、会議録検索システムへのリンク（URL が空なら出さない。2026-12-12） */}
          {minutesSearchUrl && (
            <a
              href={minutesSearchUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-2 inline-flex items-center gap-1.5 text-sm font-medium text-primary-accent hover:underline"
            >
              {MINUTES_LINK_LABEL}
              <ExternalLink className="w-4 h-4" />
            </a>
          )}
        </div>
      </div>
    </section>
  );
}

/** 請願の審査でない審査の、論点・質疑・委員間討議の塊（前からの形のまま） */
function StandardBlocks({
  view,
  toggleId,
  discussionToggleId,
  proposalToggleId,
}: {
  view: ReturnType<typeof buildCommitteeReviewView>;
  toggleId: string;
  discussionToggleId: string;
  proposalToggleId: string;
}) {
  return (
    <>
      {/* 論点整理の回が2つある一括審査は、回ごとに分けて、頭に日と議案を書く */}
      {view.rontenSourceGroups ? (
        <div className="text-sm leading-relaxed">
          <p className="font-semibold">{RONTEN_SOURCES_HEADING}</p>
          <div className="mt-1 space-y-3">
            {view.rontenSourceGroups.map((g) => (
              <div key={g.heading}>
                <p className="font-semibold">{g.heading}</p>
                <div className="mt-1 space-y-1">
                  {g.sources.map((x) => (
                    <p key={x}>{x}</p>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : (
        view.rontenSources.length > 0 && (
          <div className="text-sm leading-relaxed">
            <p className="font-semibold">{RONTEN_SOURCES_HEADING}</p>
            <div className="mt-1 space-y-1">
              {view.rontenSources.map((x) => (
                <p key={x}>{x}</p>
              ))}
            </div>
          </div>
        )
      )}

      {/* 論点が無い議案は、論点の表を出さない */}
      {view.hasPoints && (
        <table className="w-full table-fixed border-collapse text-sm max-sm:block">
          {/* 論点整理の回が2つある一括審査だけ、「論点整理の回」の列を足す（ほかの表は変えない） */}
          {view.hasPointRounds ? (
            <colgroup className="max-sm:hidden">
              <col className="w-[36%]" />
              <col className="w-[26%]" />
              <col className="w-[12%]" />
              <col className="w-[26%]" />
            </colgroup>
          ) : (
            <colgroup className="max-sm:hidden">
              <col className="w-[52%]" />
              <col className="w-[20%]" />
              <col className="w-[28%]" />
            </colgroup>
          )}
          <thead className="max-sm:hidden">
            <tr className="bg-gray-50 text-left">
              <th className="border border-gray-300 px-2 py-2 font-semibold">
                委員会が決めた論点
              </th>
              {view.hasPointRounds && (
                <th className="border border-gray-300 px-2 py-2 font-semibold">
                  {POINT_ROUND_HEADING}
                </th>
              )}
              <th className="border border-gray-300 px-2 py-2 font-semibold">
                質疑
              </th>
              <th className="border border-gray-300 px-2 py-2 font-semibold">
                尋ねた委員
              </th>
            </tr>
          </thead>
          <tbody className="max-sm:block max-sm:space-y-2">
            {/* 別の委員会の論点整理の回がある議案（議第100号）は、委員会ごとに見出しの行を入れる（番号は通し） */}
            {view.pointGroups
              ? view.pointGroups.map((g) => (
                  <Fragment key={g.heading}>
                    <tr className="max-sm:block">
                      <th
                        scope="rowgroup"
                        colSpan={view.hasPointRounds ? 4 : 3}
                        className="border border-gray-300 bg-gray-50 px-2 py-2 text-left font-semibold max-sm:block max-sm:border-0 max-sm:bg-transparent max-sm:px-0 max-sm:pt-2"
                      >
                        {g.heading}
                      </th>
                    </tr>
                    {g.points.map((p) => (
                      <PointRow
                        key={p.label}
                        p={p}
                        hasRound={view.hasPointRounds}
                      />
                    ))}
                  </Fragment>
                ))
              : view.points.map((p) => (
                  <PointRow
                    key={p.label}
                    p={p}
                    hasRound={view.hasPointRounds}
                  />
                ))}
            {view.other && (
              <tr className={ROW}>
                <td className={CELL}>論点のほかの質疑</td>
                {view.hasPointRounds && <td className={CELL_WHO} />}
                <td className={CELL_COUNT} data-label="質疑：">
                  {view.other.countLabel}
                </td>
                <td className={CELL_WHO} data-label="尋ねた委員：">
                  {view.other.questioners}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      )}

      {view.methodLine && (
        <p className="text-sm leading-relaxed">{view.methodLine}</p>
      )}

      {/* 区切りを持つ議案だけ：審査の区切りの表 */}
      {view.partRows && <PartTable rows={view.partRows} />}

      {/*
          質疑の一覧は、はじめから全部描く（閉じた <details> の中は、画面の文字を読む型の AI に届かないため）。
          問いが多いときは、閉じた状態で高さを抑えてはみ出した分を隠す（文字は描かれたまま）
        */}
      {/* 区切りを持つ議案は、質疑を区切りごとに分けて、区切りごとに畳む */}
      {view.exchangeGroups ? (
        <div className="rounded-lg border border-gray-300">
          <p className="px-4 py-3 text-sm font-semibold">
            {view.exchangesLabel}
          </p>
          <div className="flex flex-col gap-4 border-t border-gray-300 px-3 py-4 pc:px-5">
            {view.exchangeGroups.map((g) => (
              <ClampedBlock
                key={g.no}
                label={g.heading}
                labelId={g.anchorId}
                toggleId={`${toggleId}-part-${g.no}`}
                collapsible={g.exchanges.length >= CLAMP_MIN_EXCHANGES}
                bodyClassName={EXCHANGES}
                clampClassName={PART_CLAMP}
              >
                {/* 質疑が無い区切りは、質疑が0問の議案と同じ2行 */}
                {g.noQuestionLines && (
                  <div className="space-y-1 text-sm leading-relaxed">
                    {g.noQuestionLines.map((line) => (
                      <p key={line}>{line}</p>
                    ))}
                  </div>
                )}
                {g.exchanges.map((e) => (
                  <ExchangeItem key={e.key} e={e} />
                ))}
              </ClampedBlock>
            ))}
          </div>
        </div>
      ) : (
        <ClampedBlock
          label={view.exchangesLabel}
          toggleId={toggleId}
          collapsible={view.exchanges.length >= CLAMP_MIN_EXCHANGES}
          bodyClassName={EXCHANGES}
          intro={
            // どの議案についての問いかの札がある一括審査だけ：見出しのすぐ下に説明と数（畳んでいても見える）
            view.aboutBillsIntro && (
              <AboutBillsIntro intro={view.aboutBillsIntro} />
            )
          }
        >
          {/* 質疑が0問の議案は、2行だけ（畳まない） */}
          {view.noQuestionLines && (
            <div className="space-y-1 text-sm leading-relaxed">
              {view.noQuestionLines.map((line) => (
                <p key={line}>{line}</p>
              ))}
            </div>
          )}
          {view.exchanges.map((e) => (
            <ExchangeItem key={e.key} e={e} />
          ))}
        </ClampedBlock>
      )}

      {/* 討議をするかを起立で決めた議案（令和5年9月の議第83号・認第1号・認第5号から）だけ：委員間討議の塊のすぐ上に「委員間討議の申出」 */}
      {view.proposal && (
        <ClampedBlock
          label={view.proposal.heading}
          toggleId={proposalToggleId}
          collapsible={view.proposal.statements.length >= CLAMP_MIN_EXCHANGES}
          bodyClassName={STATEMENTS}
          intro={
            <p className="-mt-2 px-4 pb-3 text-xs leading-relaxed text-mirai-text-secondary">
              {view.proposal.note}
            </p>
          }
        >
          {view.proposal.statements.map((x, i) =>
            // 委員長の言葉は、委員間討議の中の委員長の言葉と同じ見た目（記録の文字のまま。強めない）
            "chair" in x ? (
              // biome-ignore lint/suspicious/noArrayIndexKey: 記録の順のまま並べるだけで、並びは変わらない
              <p key={`c-${i}`} className="text-sm leading-relaxed">
                {x.text}
              </p>
            ) : (
              <div key={`s-${x.no}`} className="text-sm leading-relaxed">
                <p className="font-semibold">
                  <span className="mr-2">{x.no}</span>
                  <span>{x.speaker}</span>
                </p>
                <p className="mt-1">{x.summary}</p>
              </div>
            )
          )}
          <p className="text-sm leading-relaxed">
            {view.proposal.standingLine}
          </p>
        </ClampedBlock>
      )}

      {/* 委員間討議（討議があった議案だけ）。吹き出しは使わず、ただの行 */}
      {view.discussion && (
        <DiscussionBlock
          discussion={view.discussion}
          toggleId={discussionToggleId}
        />
      )}
    </>
  );
}

/** 委員間討議の塊（討議があった議案だけ）。吹き出しは使わず、ただの行 */
function DiscussionBlock({
  discussion,
  toggleId,
}: {
  discussion: NonNullable<
    ReturnType<typeof buildCommitteeReviewView>["discussion"]
  >;
  toggleId: string;
}) {
  return (
    <ClampedBlock
      label={discussion.label}
      toggleId={toggleId}
      collapsible={discussion.statements.length >= CLAMP_MIN_EXCHANGES}
      bodyClassName={STATEMENTS}
    >
      {discussion.statements.map((x) =>
        // 討議の途中や終わりの委員長の言葉（記録の文字のまま。ほかの本文と同じ字で、強めない）
        "chair" in x ? (
          <p key={x.text} className="text-sm leading-relaxed">
            {x.text}
          </p>
        ) : (
          <div key={x.no} className="text-sm leading-relaxed">
            <p className="font-semibold">
              <span className="mr-2">{x.no}</span>
              <span>{x.speaker}</span>
            </p>
            <p className="mt-1">{x.summary}</p>
          </div>
        )
      )}
      {discussion.closing && (
        <p className="text-sm leading-relaxed">{discussion.closing}</p>
      )}
    </ClampedBlock>
  );
}

/**
 * 請願の審査（令和5年6月の請願第1号。2026-12-18、令和5年 第11段階）の塊。記録の日の順に、論点整理・参考人招致・
 * 2回目の論点整理・紹介議員への質疑・委員間討議・採決。委員長の言葉は記録の字のまま「」で、説明・問い・答え・委員の発言は要約。
 * 現地調査の塊は作らない（記録が無い。審査の日の委員長の言葉の中に字のまま出る）
 */
function PetitionBlocks({
  petition,
  discussion,
  toggleId,
  discussionToggleId,
}: {
  petition: CommitteePetitionView;
  discussion: ReturnType<typeof buildCommitteeReviewView>["discussion"];
  toggleId: string;
  discussionToggleId: string;
}) {
  const h = petition.hearing;
  const q = petition.questioning;
  return (
    <>
      {petition.ronten && (
        <div className="text-sm leading-relaxed">
          <p className="font-semibold">{petition.ronten.heading}</p>
          <div className="mt-1 space-y-1">
            {petition.ronten.sources.map((x) => (
              <p key={x}>{x}</p>
            ))}
          </div>
        </div>
      )}

      <ClampedBlock
        label={h.heading}
        toggleId={`${toggleId}-hearing`}
        collapsible
        bodyClassName={EXCHANGES}
        intro={
          <p className="-mt-2 px-4 pb-3 text-xs leading-relaxed text-mirai-text-secondary">
            {h.note}
          </p>
        }
      >
        <p className="text-sm leading-relaxed">{h.openingLine}</p>
        {/* 請願者の説明の要約は、長いので畳む（閉じた高さ 240px） */}
        <ClampedBlock
          label={h.explanation.label}
          toggleId={`${toggleId}-explanation`}
          collapsible
          bodyClassName={STATEMENTS}
          clampClassName={PART_CLAMP}
        >
          <p className="text-sm leading-relaxed">{h.explanation.summary}</p>
        </ClampedBlock>
        <p className="text-sm font-semibold">{h.exchangesLabel}</p>
        {h.exchanges.map((e) => (
          <ExchangeItem key={`h-${e.key}`} e={e} />
        ))}
        {h.unanswered && <UnansweredList unanswered={h.unanswered} />}
        <p className="text-sm leading-relaxed">{h.closingLine}</p>
      </ClampedBlock>

      {petition.secondRonten && (
        <ClampedBlock
          label={petition.secondRonten.heading}
          toggleId={`${toggleId}-ronten2`}
          collapsible={
            petition.secondRonten.statements.length >= CLAMP_MIN_EXCHANGES
          }
          bodyClassName={STATEMENTS}
        >
          <div className="space-y-1 text-sm leading-relaxed">
            {petition.secondRonten.sources.map((x) => (
              <p key={x}>{`委員長：${x}`}</p>
            ))}
          </div>
          {petition.secondRonten.statements.map((x) => (
            <div key={x.no} className="text-sm leading-relaxed">
              <p className="font-semibold">
                <span className="mr-2">{x.no}</span>
                <span>{x.speaker}</span>
              </p>
              <p className="mt-1">{x.summary}</p>
            </div>
          ))}
        </ClampedBlock>
      )}

      <ClampedBlock
        label={q.heading}
        toggleId={`${toggleId}-questioning`}
        collapsible={q.exchanges.length >= CLAMP_MIN_EXCHANGES}
        bodyClassName={EXCHANGES}
      >
        <p className="text-sm leading-relaxed">{q.openingLine}</p>
        <p className="text-sm font-semibold">{q.exchangesLabel}</p>
        {q.exchanges.map((e) => (
          <ExchangeItem key={`q-${e.key}`} e={e} />
        ))}
        {q.unanswered && <UnansweredList unanswered={q.unanswered} />}
        <p className="text-sm leading-relaxed">{q.closeLine}</p>
      </ClampedBlock>

      {discussion && (
        <DiscussionBlock
          discussion={discussion}
          toggleId={discussionToggleId}
        />
      )}

      {/* 採決：記録の行を字のまま（委員長の言葉は「」で、〔…〕の行は字のまま）。結果の札は委員会の採決の結果の字 */}
      <div className="text-sm leading-relaxed">
        <p className="font-semibold">
          <span>{petition.vote.heading}</span>
          <span className="ml-2 inline-block rounded border border-gray-300 px-1.5 text-xs font-normal text-mirai-text-secondary">
            {petition.vote.badge}
          </span>
        </p>
        <div className="mt-1 space-y-1">
          {petition.vote.lines.map((line, i) => (
            // biome-ignore lint/suspicious/noArrayIndexKey: 記録の順のまま並べるだけで、並びは変わらない
            <p key={i}>{line}</p>
          ))}
        </div>
      </div>
    </>
  );
}

/** 同じ字が何度か並ぶ列に、字と何度目かの key を付ける（「益田大輔委員#2」） */
function withOccurrenceKeys(
  labels: string[]
): { key: string; label: string }[] {
  const seen = new Map<string, number>();
  return labels.map((label) => {
    const n = (seen.get(label) ?? 0) + 1;
    seen.set(label, n);
    return { key: `${label}#${n}`, label };
  });
}

/** 答えの無い発言・問い（請願の審査だけ）：見出しと、話し手の札を並べる */
function UnansweredList({
  unanswered,
}: {
  unanswered: { heading: string; speakers: string[] };
}) {
  return (
    <div className="text-sm leading-relaxed">
      <p className="font-semibold">{unanswered.heading}</p>
      <ul className="mt-1 flex flex-wrap gap-2">
        {withOccurrenceKeys(unanswered.speakers).map(({ key, label }) => (
          <li
            key={key}
            className="rounded-full border border-gray-300 px-2 py-0.5 text-xs"
          >
            {label}
          </li>
        ))}
      </ul>
    </div>
  );
}

/**
 * 採決のあとの協議（令和6年3月の議第39号・令和5年9月の議第103号）：採決の前の委員長の言葉、始めの言葉を見出しにした発言の要約
 * （委員間討議と同じ見た目と畳み方）、決まったこと、同じ日の委員長から理事者への言葉（ある議案だけ）、翌日の言葉（ある議案だけ）の順
 */
function AfterVoteBlock({
  afterVote,
  toggleId,
}: {
  afterVote: NonNullable<
    ReturnType<typeof buildCommitteeReviewView>["afterVote"]
  >;
  toggleId: string;
}) {
  return (
    <div className="space-y-4 text-sm leading-relaxed">
      {afterVote.announcedLine && <p>{afterVote.announcedLine}</p>}
      <ClampedBlock
        label={afterVote.heading}
        badge={afterVote.badge}
        toggleId={toggleId}
        collapsible={afterVote.statements.length >= CLAMP_MIN_EXCHANGES}
        bodyClassName={STATEMENTS}
      >
        {afterVote.statements.map((x, i) =>
          // 委員長の言葉は、委員間討議の中の委員長の言葉と同じ見た目
          "chair" in x ? (
            // biome-ignore lint/suspicious/noArrayIndexKey: 記録の順のまま並べるだけで、並びは変わらない
            <p key={`c-${i}`} className="text-sm leading-relaxed">
              {x.text}
            </p>
          ) : (
            <div key={`s-${x.no}`} className="text-sm leading-relaxed">
              <p className="font-semibold">
                <span className="mr-2">{x.no}</span>
                <span>{x.speaker}</span>
              </p>
              <p className="mt-1">{x.summary}</p>
            </div>
          )
        )}
      </ClampedBlock>
      <div>
        <p className="font-semibold">{afterVote.decidedHeading}</p>
        <div className="mt-1 space-y-1">
          {afterVote.decidedLines.map((line, i) => (
            // biome-ignore lint/suspicious/noArrayIndexKey: 〔「異議なし」と呼ぶ者あり〕の行は同じ字が続くので、記録の順の番号で見分ける
            <p key={i}>{line}</p>
          ))}
        </div>
      </div>
      {/* 同じ日に委員長が理事者に述べた言葉（令和5年9月の議第103号から。ある議案だけ） */}
      {afterVote.conveyed && (
        <div>
          <p className="font-semibold">{afterVote.conveyed.heading}</p>
          <div className="mt-1 space-y-1">
            {afterVote.conveyed.lines.map((line) => (
              <p key={line}>{line}</p>
            ))}
          </div>
        </div>
      )}
      {/* 翌日の言葉（令和6年3月の議第39号。ある議案だけ。無ければ塊を出さない） */}
      {afterVote.nextDayHeading && (
        <div>
          <p className="font-semibold">{afterVote.nextDayHeading}</p>
          <div className="mt-1 space-y-1">
            {afterVote.nextDayLines.map((line) => (
              <p key={line}>{line}</p>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/** 論点の表の1行 */
function PointRow({
  p,
  hasRound,
}: {
  p: CommitteePointRow;
  hasRound: boolean;
}) {
  return (
    <tr className={ROW}>
      <td className={CELL}>
        <p>{p.label}</p>
        {p.missing && (
          <p className="mt-1 text-xs text-mirai-text-secondary">{p.missing}</p>
        )}
        {p.related.length > 0 && (
          <div className="mt-2 text-xs text-mirai-text-secondary">
            <p className="font-semibold">関わる発言</p>
            <ul className="mt-1 space-y-1">
              {p.related.map((r) => (
                <li key={`${r.speaker}-${r.quote}`}>
                  {`${r.speaker}：「${r.quote}」`}
                </li>
              ))}
            </ul>
          </div>
        )}
      </td>
      {hasRound && (
        <td className={CELL_COUNT} data-label={`${POINT_ROUND_HEADING}：`}>
          {p.round}
        </td>
      )}
      <td
        className={p.count > 0 ? CELL_COUNT : CELL_COUNT_ZERO}
        data-label="質疑："
      >
        {p.countLabel}
      </td>
      <td className={CELL_WHO} data-label="尋ねた委員：">
        {p.questioners}
      </td>
    </tr>
  );
}

/** 質疑の1つのやり取り（委員長の言葉・問い・答弁・はい・いいえ） */
function ExchangeItem({ e }: { e: CommitteeExchangeView }) {
  return (
    <div className="flex flex-col gap-3">
      {/* 質疑の途中の委員長の言葉（記録の文字のまま。ほかの本文と同じ字で、強めない） */}
      {e.chairBefore.map((line) => (
        <p key={line} className="text-sm leading-relaxed">
          {line}
        </p>
      ))}
      <ChatBubbleQuestion
        text={e.question}
        label={
          <>
            <span>{e.no}</span>
            <span>{e.questioner}</span>
            {/* 連合審査会の議案（議第100号）だけ：問いをした委員の委員会の札（論点の札と見分けるため枠線で） */}
            {e.questionerCommittee && (
              <span className="rounded-full border border-gray-400 px-2 py-0.5">
                {e.questionerCommittee}
              </span>
            )}
            {e.pointLabels.map((l) => (
              <span
                key={l}
                className="rounded-full bg-mirai-surface-muted px-2 py-0.5"
              >
                {l}
              </span>
            ))}
            {/* どの議案についての問いかの札（令和5年12月の指定管理者の一括審査2つ）。この議案のものは目立つ色、ほかは控えめな色 */}
            {e.aboutBills && (
              <span
                className={
                  e.aboutBills.self ? ABOUT_BILLS_SELF : ABOUT_BILLS_OTHER
                }
                data-about-bills={e.aboutBills.self ? "self" : "other"}
              >
                <AboutBillsLabel label={e.aboutBills.label} />
              </span>
            )}
          </>
        }
      />
      {e.chairDuring.map((line) => (
        <p key={line} className="text-sm leading-relaxed">
          {line}
        </p>
      ))}
      {/* 問いのあと・答弁の前の委員長の言葉（令和7年9月の認第1号から。記録の文字のまま） */}
      {e.chairBeforeAnswer.map((line) => (
        <p key={line} className="text-sm leading-relaxed">
          {line}
        </p>
      ))}
      {e.answers.map((a, k) => (
        <Fragment key={`${a.role}-${k}`}>
          {/* 審査の日と別の日の委員会での答弁（令和7年12月の議第111号：審査のあとの委員会で答弁を訂正した） */}
          {a.dateNote && (
            <p className="text-xs leading-relaxed text-mirai-text-secondary">
              {a.dateNote}
            </p>
          )}
          {/* 請願の審査の答え（請願者・紹介議員）は、理事者の答弁と見分ける形（枠の札と点線の吹き出し） */}
          {a.petition ? (
            <ChatBubbleAnswer
              text={a.summary}
              role={a.role}
              name={a.name ?? ""}
              tone="petition"
            />
          ) : (
            <ChatBubbleAnswer text={a.summary} role={a.role} name="" />
          )}
          {/* 2つの答弁のあいだの委員長の言葉（令和7年9月の認第1号から。記録の文字のまま、強めない） */}
          {e.chairBetween
            .filter((c) => c.afterAnswer === k + 1)
            .map((c) => (
              <p key={c.line} className="text-sm leading-relaxed">
                {c.line}
              </p>
            ))}
        </Fragment>
      ))}
      {e.untouched && (
        <div className="ml-10 rounded-lg border border-dashed border-gray-300 px-3 py-2 text-xs leading-relaxed text-mirai-text-secondary">
          <p className="font-semibold">はい・いいえでは答えていない</p>
          <p className="mt-1">{e.untouched.asked}</p>
          <p>{e.untouched.answered}</p>
        </div>
      )}
      {/* 答弁のあとの委員長の言葉（3月の議第28号から。記録の文字のまま） */}
      {e.chairAfter.map((line) => (
        <p key={line} className="text-sm leading-relaxed">
          {line}
        </p>
      ))}
    </div>
  );
}

/** どの議案についての問いかの札がある一括審査の、質疑の欄の頭の説明と数の1行 */
function AboutBillsIntro({
  intro,
}: {
  intro: NonNullable<
    ReturnType<typeof buildCommitteeReviewView>["aboutBillsIntro"]
  >;
}) {
  return (
    <div className="space-y-1 border-t border-gray-300 px-4 py-3 text-sm leading-relaxed">
      <p className="text-xs text-mirai-text-secondary">{intro.note}</p>
      {intro.countLine && <p className="font-semibold">{intro.countLine}</p>}
    </div>
  );
}

/**
 * 審査の区切りの表（区切りを持つ議案だけ）。区切りの名前から、下の区切りの見出しへ飛ぶ（JavaScript なし）。
 * 幅の狭い画面（sm 未満）では、区切りごとの箱に積む
 */
function PartTable({ rows }: { rows: CommitteePartRow[] }) {
  return (
    <div>
      <table className="w-full border-collapse text-sm max-sm:block">
        <thead className="max-sm:hidden">
          <tr className="bg-gray-50 text-left">
            {/* 区切りの名前・説明した人・尋ねた委員に幅を割り振り、審査の日と質疑の数は折らずに字の幅だけ */}
            <th className="w-[26%] border border-gray-300 px-2 py-2 font-semibold">
              審査の区切り
            </th>
            <th className="whitespace-nowrap border border-gray-300 px-2 py-2 font-semibold">
              審査の日
            </th>
            <th className="w-[30%] border border-gray-300 px-2 py-2 font-semibold">
              説明した人
            </th>
            <th className="whitespace-nowrap border border-gray-300 px-2 py-2 font-semibold">
              質疑
            </th>
            <th className="w-[30%] border border-gray-300 px-2 py-2 font-semibold">
              尋ねた委員
            </th>
          </tr>
        </thead>
        <tbody className="max-sm:block max-sm:space-y-2">
          {rows.map((p) => (
            <tr key={p.no} className={ROW}>
              <td className={CELL}>
                <a
                  href={`#${p.anchorId}`}
                  className="text-mirai-text underline underline-offset-2"
                >
                  {`区切り${p.no}　${p.label}`}
                </a>
              </td>
              <td className={PART_CELL_NOWRAP} data-label="審査の日：">
                {p.dateLabel}
              </td>
              <td className={CELL_COUNT} data-label="説明した人：">
                {p.explainers}
              </td>
              <td className={PART_CELL_NOWRAP} data-label="質疑：">
                {p.countLabel}
              </td>
              <td className={CELL_WHO} data-label="尋ねた委員：">
                {p.questioners}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-2 text-xs leading-relaxed text-mirai-text-secondary">
        {PARTS_EXPLANATION_NOTE}
      </p>
    </div>
  );
}

/**
 * 見出しの下に一覧を全部描き、collapsible なら閉じた状態で高さを抑えて下の端を薄く消す。
 * 開け閉めは、隠したチェックボックスとラベルで行う（JavaScript なし。キーボードでも押せる）。
 * 質疑と委員間討議は、別々の id で別々に開け閉めする
 */
function ClampedBlock({
  label,
  labelId,
  badge,
  toggleId,
  collapsible,
  bodyClassName,
  clampClassName = EXCHANGES_CLAMP,
  intro,
  children,
}: {
  label: string;
  /** 見出しのすぐ下に、畳まずに出すもの（どの議案についての問いかの札がある一括審査の説明と数） */
  intro?: ReactNode;
  /** 見出しの前の小さい札（採決のあとの協議だけ） */
  badge?: string;
  /** 見出しの id（区切りの表から飛ぶ先）。飛んだ先で固定のヘッダーに隠れないように scroll-mt を付ける */
  labelId?: string;
  toggleId: string;
  collapsible: boolean;
  bodyClassName: string;
  /** 閉じた状態の高さを抑えるクラス（区切りごとの質疑は 240px） */
  clampClassName?: string;
  children: ReactNode;
}) {
  return (
    <div className="group rounded-lg border border-gray-300">
      {labelId ? (
        <p
          id={labelId}
          className="scroll-mt-24 px-4 py-3 text-sm font-semibold pc:scroll-mt-36"
        >
          <PartHeading heading={label} />
        </p>
      ) : badge ? (
        <p className="px-4 py-3 text-sm font-semibold">
          <span className="mr-2 inline-block rounded border border-gray-300 px-1.5 text-xs font-normal text-mirai-text-secondary">
            {badge}
          </span>
          {label}
        </p>
      ) : (
        <p className="px-4 py-3 text-sm font-semibold">{label}</p>
      )}
      {intro}
      {collapsible && (
        <input type="checkbox" id={toggleId} className="peer sr-only" />
      )}
      <div
        className={
          collapsible ? `${bodyClassName} ${clampClassName}` : bodyClassName
        }
      >
        {children}
      </div>
      {collapsible && (
        <label
          htmlFor={toggleId}
          className="block cursor-pointer select-none border-t border-gray-300 px-4 py-3 text-center text-sm font-semibold text-mirai-text-secondary hover:bg-gray-50 peer-focus-visible:outline-2 peer-focus-visible:outline-offset-[-2px] peer-focus-visible:outline-mirai-text"
        >
          {/* いま出していない方は display: none（見えている文字に入らない） */}
          <span className="group-has-checked:hidden">{EXPAND_LABEL}</span>
          <span className="hidden group-has-checked:inline">
            {COLLAPSE_LABEL}
          </span>
        </label>
      )}
    </div>
  );
}
