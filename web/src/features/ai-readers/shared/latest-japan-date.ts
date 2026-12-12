import type { AiReadersDynamic } from "./ai-readers-content";

/** 時刻の並びから、いちばん新しいものを日本時間の年月日にして返す */
export function latestJapanDate(
  timestamps: string[]
): AiReadersDynamic["lastUpdated"] {
  const times = timestamps
    .map((t) => new Date(t).getTime())
    .filter((t) => !Number.isNaN(t));
  if (times.length === 0) return null;

  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "Asia/Tokyo",
    year: "numeric",
    month: "numeric",
    day: "numeric",
  }).formatToParts(new Date(Math.max(...times)));
  const get = (type: string) =>
    Number(parts.find((p) => p.type === type)?.value);
  return { year: get("year"), month: get("month"), day: get("day") };
}
