import { USAGI_LINE_CLEAR_IMAGE } from "@/features/usagi/shared/usagi";
import { formatDateWithDots } from "@/lib/utils/date";
import type { CouncilSession } from "../../shared/types";

type CurrentCouncilSessionProps = {
  session: CouncilSession | null;
};

export function CurrentCouncilSession({ session }: CurrentCouncilSessionProps) {
  return (
    // 高山市版: スマホの幅（md 未満）は2段（上に「本日は」と札、下に会期名と日付）。
    // 下に兎の線画の場所（pb-14）を空け、文字と重ならないようにする。md 以上は前のまま
    <div className="relative w-full bg-mirai-surface-warm px-6 pt-6 pb-14 md:py-6">
      <div className="flex flex-col items-start gap-3 md:flex-row md:items-center md:gap-5">
        <div className="flex items-center gap-4 flex-1">
          <h2 className="text-xl font-bold text-gray-800 leading-[0.9] whitespace-nowrap">
            本日は
          </h2>
          <div
            className={`
            inline-flex items-center justify-center px-5 py-1.5 rounded-[50px]  shrink-0
            ${session == null ? "bg-mirai-border-muted" : "bg-mirai-gradient"}
            `}
          >
            <span className="text-base font-bold leading-[1.48]">
              {session == null ? "閉会中" : "開会中"}
            </span>
          </div>
        </div>
        {session != null && (
          <div className="text-sm leading-[1.5] shrink-0">
            <div>{session.name}</div>
            <div>{formatDateWithDots(session.start_date)}〜</div>
          </div>
        )}
      </div>
      {/*
        高山市版: 開会中の日だけ、帯の右下の隅に、線だけの真向兎（幅 56px、時計回りに 8 度）。
        傾けた外枠（約 59.4×36px）が、帯の右の端から約 6.3px、下の端から約 6.2px あく位置。
        <img> で読む（alt は空、aria-hidden。JavaScript は使わない。フッターと同じ書き方）
      */}
      {session != null && (
        // biome-ignore lint/performance/noImgElement: 飾りの SVG を <img> でそのまま読む（フッターと同じ。next/image の処理は要らない）
        <img
          src={USAGI_LINE_CLEAR_IMAGE.src}
          width={USAGI_LINE_CLEAR_IMAGE.width}
          height={USAGI_LINE_CLEAR_IMAGE.height}
          alt=""
          aria-hidden="true"
          draggable={false}
          className="pointer-events-none absolute right-2 bottom-2.5 h-auto w-14 max-w-none rotate-[8deg]"
        />
      )}
    </div>
  );
}
