import type { Route } from "next";
import Link from "next/link";
import { Fragment } from "react";
import { routes } from "@/lib/routes";
import type { CommitteeReviewListGroup } from "../../shared/types";
import {
  DISCUSSION_LABEL,
  JOINT_LABEL,
  KEIZOKU_LABEL,
  RENGOU_LABEL,
  SUMMARY_SEPARATOR,
} from "../../shared/utils/build-committee-review-list";
import { COMMITTEE_REVIEW_ANCHOR } from "./committee-review-section";

/** 日付を並べる文字（build-committee-review-list の join と同じ） */
const DATE_SEPARATOR = "、";

// 一覧の表：幅の狭い画面（sm 未満）では1つの議案を1つの箱に縦に積む。
// 列の名前は data-label を ::before で出す（HTML の文には入らない）。議案の詳細ページの論点の表と同じやり方
const ROW = "align-top max-sm:block max-sm:border max-sm:border-gray-300";
const CELL = "border border-gray-300 px-2 py-2 max-sm:block max-sm:border-0";
const CELL_LABELED = `${CELL} max-sm:pt-0 max-sm:before:content-[attr(data-label)]`;
const TH = "border border-gray-300 px-2 py-2 font-semibold";

interface CommitteeReviewListProps {
  groups: CommitteeReviewListGroup[];
}

/** 高山市版: 会期の委員会の審査の一覧（委員会ごとの表）。押した先は議案のページの「委員会の審査」 */
export function CommitteeReviewList({ groups }: CommitteeReviewListProps) {
  return (
    <div className="flex flex-col gap-10">
      {groups.map((g) => (
        <section key={g.committeeName} aria-label={g.committeeName}>
          <h2 className="text-[22px] font-bold">{g.committeeName}</h2>
          {/*
            「論点整理：…」「審査：…」「4件・40問」は、それぞれ途中で折らない（折れるのは間の「　」だけ）。
            日付が2つ以上並ぶかたまりは、日付の間の「、」の所でも折れる（1つの日付の途中では折らない。
            3月の予算決算特別委員会は審査の日が3つで、幅 375px に1行で入らない）
          */}
          <p className="mt-1 mb-4 text-sm text-mirai-text-secondary">
            {g.summaryParts.map((part, i) => (
              <Fragment key={part}>
                {i > 0 && SUMMARY_SEPARATOR}
                <SummaryPart text={part} />
              </Fragment>
            ))}
          </p>
          <table className="w-full table-fixed border-collapse bg-white text-sm max-sm:block max-sm:bg-transparent">
            {/* 幅 1280px で、論点の「4つ（質疑が記録に見当たらないもの 3つ）」が2行までに収まり、議案名も2行のままの割り振り */}
            <colgroup className="max-sm:hidden">
              <col className="w-[50%]" />
              <col className="w-[10%]" />
              <col className="w-[24%]" />
              <col className="w-[16%]" />
            </colgroup>
            <thead className="max-sm:hidden">
              <tr className="bg-gray-50 text-left">
                <th className={TH}>議案</th>
                <th className={TH}>質疑</th>
                <th className={TH}>論点</th>
                <th className={TH}>はい・いいえでは答えていない</th>
              </tr>
            </thead>
            <tbody className="max-sm:block max-sm:space-y-2">
              {g.rows.map((r) => (
                <tr key={r.key} className={`${ROW} max-sm:bg-white`}>
                  <td className={CELL}>
                    {/* 一括審査のまとまりは、議案を番号の順に1つずつ並べ、それぞれの議案のページへ飛ぶ */}
                    <div className="flex flex-col gap-2">
                      {r.bills.map((b) => (
                        <Link
                          key={b.billId}
                          href={
                            `${routes.billDetail(b.billId)}#${COMMITTEE_REVIEW_ANCHOR}` as Route
                          }
                          className="block hover:underline"
                        >
                          <span className="block text-xs text-mirai-text-secondary">
                            {b.billNumber}
                          </span>
                          <span className="block font-medium break-words">
                            {b.title}
                          </span>
                        </Link>
                      ))}
                    </div>
                    {/* 閉会中の継続審査の議案（議第97・98号）だけ：札と、その行の論点整理・審査の日（見出しの日と違う） */}
                    {r.keizokuDates !== null && (
                      <span className="mt-1 block text-xs text-mirai-text-secondary">
                        <span className="font-semibold">{KEIZOKU_LABEL}</span>
                        <span className="block">{r.keizokuDates}</span>
                      </span>
                    )}
                    {/* 請願の審査（令和5年6月の請願第1号）だけ：種類の札と、委員会の採決の結果 */}
                    {r.petition && (
                      <span className="mt-1 block text-xs text-mirai-text-secondary">
                        <span className="mr-2 inline-block rounded border border-gray-300 px-1.5">
                          {r.petition.label}
                        </span>
                        <span>{r.petition.result}</span>
                      </span>
                    )}
                    {/* 連合審査会で説明と質疑をした議案（議第100号）だけ */}
                    {r.rengou && (
                      <span className="mt-1 block text-xs text-mirai-text-secondary">
                        {RENGOU_LABEL}
                      </span>
                    )}
                    {r.discussion && (
                      <span className="mt-1 block text-xs text-mirai-text-secondary">
                        {DISCUSSION_LABEL}
                      </span>
                    )}
                    {r.joint && (
                      <span className="mt-1 block text-xs text-mirai-text-secondary">
                        {JOINT_LABEL}
                      </span>
                    )}
                  </td>
                  <td className={CELL_LABELED} data-label="質疑：">
                    {r.exchangeLabel}
                  </td>
                  <td className={CELL_LABELED} data-label="論点：">
                    {r.pointLabel}
                  </td>
                  <td
                    className={CELL_LABELED}
                    data-label="はい・いいえでは答えていない："
                  >
                    {r.untouchedLabel}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ))}
    </div>
  );
}

/** 一覧の見出しの下の1行の、ひとかたまり。「、」で区切った1つずつを折らずに、「、」の後ろでだけ折る */
function SummaryPart({ text }: { text: string }) {
  const pieces = text.split(DATE_SEPARATOR);
  if (pieces.length === 1) {
    return <span className="whitespace-nowrap">{text}</span>;
  }
  return (
    <span>
      {pieces.map((piece, i) => (
        <span key={piece} className="whitespace-nowrap">
          {i < pieces.length - 1 ? `${piece}${DATE_SEPARATOR}` : piece}
        </span>
      ))}
    </span>
  );
}
