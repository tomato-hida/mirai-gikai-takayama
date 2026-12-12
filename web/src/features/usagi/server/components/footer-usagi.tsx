import { FOOTER_USAGI_SLOTS, USAGI_LINE_IMAGE } from "../../shared/usagi";

/**
 * 高山市版: フッターの青海波の波間に、線だけの小さい真向兎（青海波の線と同じ色）が漂う。
 * 全身を出し（切り落とさない）、時計回りに 8 度傾ける。幅 64px（高さは比率のまま約 32.5px）。
 * 上下：フッターの下の余白（最後の文字の行から下の端まで 80px）の真ん中あたり。
 *   兎の下の端はフッターの下の端から 24px（傾けた外枠では約 19.5〜60.5px）なので、
 *   文字にも、フッターの下の端にもかからない。
 * 左右：出る場所（7か所のどれか）は、サーバーで最終更新日から選んで slot で渡す。
 * 絵は <img> で読む（alt は空、aria-hidden。文字は付けない。JavaScript は使わない）。
 */
export function FooterUsagi({ slot }: { slot: number }) {
  const left = FOOTER_USAGI_SLOTS[slot] ?? FOOTER_USAGI_SLOTS[3];
  return (
    // biome-ignore lint/performance/noImgElement: 飾りの SVG を <img> でそのまま読む（指示どおり。next/image の処理は要らない）
    <img
      src={USAGI_LINE_IMAGE.src}
      width={USAGI_LINE_IMAGE.width}
      height={USAGI_LINE_IMAGE.height}
      alt=""
      aria-hidden="true"
      draggable={false}
      className="pointer-events-none absolute bottom-6 h-auto w-16 max-w-none -translate-x-1/2 rotate-[8deg]"
      style={{ left: `${left}%` }}
    />
  );
}
