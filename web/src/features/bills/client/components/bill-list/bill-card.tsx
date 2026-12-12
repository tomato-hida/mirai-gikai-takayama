import Image from "next/image";
import { RubySafeLineClamp } from "@/components/ruby-safe-line-clamp";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { siteConfig } from "@/config/site.config";
import { formatDateJST } from "@/lib/utils/date";
import type { BillWithContent } from "../../../shared/types";
import { shouldShowInterviewEntry } from "../../../shared/utils/interview-entry";
import { BillNumber } from "./bill-number";
import { BillStatusBadge } from "./bill-status-badge";
import { BillTag } from "./bill-tag";
import { CommitteeQuestionBadge } from "./committee-question-badge";

interface BillCardProps {
  bill: BillWithContent;
}

export function BillCard({ bill }: BillCardProps) {
  const displayTitle = bill.bill_content?.title;
  const summary = bill.bill_content?.summary;
  const showInterviewBadge = shouldShowInterviewEntry(
    siteConfig.features.aiInterview,
    bill.hasPublicInterview
  );

  return (
    <Card className="border border-black hover:bg-muted/50 transition-colors relative overflow-hidden max-w-[634px]">
      <div className="flex flex-col">
        {/* 注目バッジエリア */}
        {bill.is_featured && (
          <div
            className={`${bill.thumbnail_url != null ? "absolute" : "relative"} top-3 left-3 z-1`}
          >
            <span className="inline-flex items-center justify-center px-3 py-0.5 text-xs font-medium text-mirai-text bg-mirai-highlight rounded-[20px]">
              注目🔥
            </span>
          </div>
        )}

        {/* サムネイル画像 */}
        {bill.thumbnail_url && (
          <div className="relative w-full h-52 md:h-65">
            <Image
              src={bill.thumbnail_url}
              alt={bill.name}
              fill
              className="object-cover"
              sizes="100vw"
            />
          </div>
        )}

        {/* コンテンツエリア */}
        <div className="flex-1">
          <CardHeader>
            <div className="flex flex-col gap-3">
              <CardTitle className="text-2xl/8 tracking-normal">
                {displayTitle}
              </CardTitle>
              <div className="flex flex-row gap-4">
                <BillStatusBadge status={bill.status} className="w-fit" />
                <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
                  <BillNumber billNumber={bill.bill_number} />
                  {bill.published_at && (
                    <time>{formatDateJST(bill.published_at)} 提出</time>
                  )}
                </div>
              </div>
              {/* 高山市版: 委員会の審査がある議案だけ、行の下に札 */}
              {bill.committeeQuestionCount !== undefined && (
                <CommitteeQuestionBadge count={bill.committeeQuestionCount} />
              )}
              <RubySafeLineClamp
                text={summary}
                maxLength={132}
                lineClamp={4}
                className="text-sm leading-relaxed"
              />
              {/* タグ表示 */}
              {(bill.tags.length > 0 || showInterviewBadge) && (
                <div className="flex flex-wrap gap-3">
                  {bill.tags.map((tag) => (
                    <BillTag key={tag.id} tag={tag} />
                  ))}
                  {showInterviewBadge && (
                    <span className="inline-flex items-center justify-center px-3 py-1 text-xs font-medium text-black bg-mirai-light-gradient rounded-full">
                      AIインタビュー受付中
                    </span>
                  )}
                </div>
              )}
            </div>
          </CardHeader>
        </div>
      </div>
    </Card>
  );
}
