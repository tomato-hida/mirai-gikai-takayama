import Image from "next/image";
import { USAGI_IMAGE } from "../usagi";

type UsagiImageProps = {
  /** large：640px の絵（検索で 200px で出す） */
  size: "large";
  className?: string;
};

/**
 * 高山市版: 真向兎の絵。飾りなので、alt は空・aria-hidden。文字を付けない、リンクにしない。
 * width・height を指定して、読み込みで画面がずれないようにする。
 */
export function UsagiImage({ size, className }: UsagiImageProps) {
  const image = USAGI_IMAGE[size];
  return (
    <Image
      src={image.src}
      width={image.width}
      height={image.height}
      alt=""
      aria-hidden="true"
      unoptimized
      draggable={false}
      className={className}
    />
  );
}
