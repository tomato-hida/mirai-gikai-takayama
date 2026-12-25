import { Container } from "@/components/layouts/container";
import { siteConfig } from "@/config/site.config";
import { CommitteeReviewSection } from "@/features/bill-committee-review/server/components/committee-review-section";
import { getCommitteeReviewsByBillId } from "@/features/bill-committee-review/server/loaders/get-committee-reviews-by-bill-id";
import { findCommitteeReviewsByBillIdAdmin } from "@/features/bill-committee-review/server/repositories/bill-committee-review-repository";
import type { DifficultyLevelEnum } from "@/features/bill-difficulty/shared/types";
import { getAllCouncilSessions } from "@/features/council-sessions/server/loaders/get-all-council-sessions";
import { InterviewLandingSection } from "@/features/interview-config/client/components/interview-landing-section";
import { getInterviewConfig } from "@/features/interview-config/server/loaders/get-interview-config";
import { BillInterviewOpinionsSection } from "@/features/interview-report/server/components/bill-interview-opinions-section";
import { getPublicReportsByBillId } from "@/features/interview-report/server/loaders/get-public-reports-by-bill-id";
import { readOrFallback } from "@/lib/read-or-fallback";
import { BillDetailClient } from "../../../client/components/bill-detail/bill-detail-client";
import { BillDisclaimer } from "../../../client/components/bill-detail/bill-disclaimer";
import { BillStatusProgress } from "../../../client/components/bill-detail/bill-status-progress";
import { FactionStanceCard } from "../../../client/components/bill-detail/faction-stance-card";
import type { BillWithContent } from "../../../shared/types";
import { getYosanNaviLinks } from "../../../shared/utils/yosan-navi-links";
import { BillShareButtons } from "../share/bill-share-buttons";
import { BillContent } from "./bill-content";
import { BillDetailHeader } from "./bill-detail-header";
import { YosanNaviSection } from "./yosan-navi-section";

interface BillDetailLayoutProps {
  bill: BillWithContent;
  currentDifficulty: DifficultyLevelEnum;
  /** 高山市版: プレビュー（下書きの議案も出す）のときは、委員会の審査を service role で読む */
  isPreview?: boolean;
}

export async function BillDetailLayout({
  bill,
  currentDifficulty,
  isPreview = false,
}: BillDetailLayoutProps) {
  const showStances =
    siteConfig.features.showFactionStances &&
    (bill.status === "preparing" ||
      (bill.faction_stances && bill.faction_stances.length > 0));

  const [interviewConfig, publicReportsResult, committeeReviews, sessions] =
    await Promise.all([
      // 高山市版: インタビューを止めているあいだは読まない（議案のページごとに覚える仕組みへ書き込んでいた。運用 第3段階）
      siteConfig.features.aiInterview
        ? getInterviewConfig(bill.id)
        : Promise.resolve(null),
      getPublicReportsByBillId(bill.id),
      isPreview
        ? findCommitteeReviewsByBillIdAdmin(bill.id)
        : getCommitteeReviewsByBillId(bill.id),
      // 高山市版: 会期の slug を引く。ヘッダーと同じ覚えたものを使う（新しく覚えるものを足さない）。読めなければ、リンクを出さずにページは出す
      readOrFallback(getAllCouncilSessions(), [], "予算ナビへのリンクの会期"),
    ]);

  // 高山市版: 当初予算の議案だけに付ける、予算ナビへのリンク
  const yosanNaviLinks = getYosanNaviLinks(
    sessions.find((s) => s.id === bill.council_session_id)?.slug,
    bill.bill_number
  );

  const isArchiveLayout = siteConfig.homeLayout === "archive";

  if (isArchiveLayout) {
    return (
      <Container className="pt-6 pb-10">
        <BillDetailClient
          bill={bill}
          currentDifficulty={currentDifficulty}
          hasInterviewConfig={interviewConfig != null}
        >
          <BillDetailHeader
            bill={bill}
            hasInterviewConfig={interviewConfig != null}
            opinionCount={publicReportsResult.totalCount}
          />
          <div className="my-8">
            <BillStatusProgress
              status={bill.status}
              statusNote={bill.status_note}
            />
          </div>

          {/* 高山市版: 予算ナビへのリンク（版で変わらない。表に無い議案では出さない） */}
          <YosanNaviSection links={yosanNaviLinks} />

          {/* 高山市版: 委員会の審査（版で変わらない。無い議案では出さない） */}
          <CommitteeReviewSection
            reviews={committeeReviews}
            billNumber={bill.bill_number}
          />

          <BillContent bill={bill} />
        </BillDetailClient>

        {publicReportsResult.totalCount > 0 && (
          <div className="my-8">
            <BillInterviewOpinionsSection
              billId={bill.id}
              reports={publicReportsResult.reports}
              totalCount={publicReportsResult.totalCount}
            />
          </div>
        )}
        {siteConfig.features.aiInterview && interviewConfig != null && (
          <div className="my-8">
            <InterviewLandingSection billId={bill.id} />
          </div>
        )}
        {showStances && (
          <div className="my-8">
            <FactionStanceCard
              stances={bill.faction_stances ?? []}
              billStatus={bill.status}
            />
          </div>
        )}
        <div className="my-8">
          <BillShareButtons bill={bill} />
        </div>
        <div className="my-8">
          <BillDisclaimer />
        </div>
      </Container>
    );
  }

  return (
    <div className="container mx-auto pb-8 max-w-4xl">
      {/*
        テキスト選択機能とチャット連携の実装パターン:
        - BillContentはServer Componentのまま保持（SSRによる高速な初期レンダリング）
        - BillDetailClientでクライアントサイド機能（テキスト選択、チャット連携）を提供
        - このパターンによりSSRを保持しつつインタラクティブ機能を実装
      */}
      <BillDetailClient
        bill={bill}
        currentDifficulty={currentDifficulty}
        hasInterviewConfig={interviewConfig != null}
      >
        <BillDetailHeader
          bill={bill}
          hasInterviewConfig={interviewConfig != null}
          opinionCount={publicReportsResult.totalCount}
        />
        <Container>
          {/* 議案ステータス進捗 */}
          <div className="my-8">
            <BillStatusProgress
              status={bill.status}
              statusNote={bill.status_note}
            />
          </div>

          {/* 高山市版: 予算ナビへのリンク（版で変わらない。表に無い議案では出さない） */}
          <YosanNaviSection links={yosanNaviLinks} />

          {/* 高山市版: 委員会の審査（版で変わらない。無い議案では出さない） */}
          <CommitteeReviewSection
            reviews={committeeReviews}
            billNumber={bill.bill_number}
          />

          <BillContent bill={bill} />
        </Container>
      </BillDetailClient>

      <Container>
        {publicReportsResult.totalCount > 0 && (
          <div className="my-8">
            <BillInterviewOpinionsSection
              billId={bill.id}
              reports={publicReportsResult.reports}
              totalCount={publicReportsResult.totalCount}
            />
          </div>
        )}
        {siteConfig.features.aiInterview && interviewConfig != null && (
          <div className="my-8">
            <InterviewLandingSection billId={bill.id} />
          </div>
        )}
        {showStances && (
          <div className="my-8">
            <FactionStanceCard
              stances={bill.faction_stances ?? []}
              billStatus={bill.status}
            />
          </div>
        )}
        {/* シェアボタン */}
        <div className="my-8">
          <BillShareButtons bill={bill} />
        </div>

        {/* データの出典と免責事項 */}
        <div className="my-8">
          <BillDisclaimer />
        </div>
      </Container>
    </div>
  );
}
