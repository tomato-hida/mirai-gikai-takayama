/**
 * seed の側で決める id（UUID v5。高山市版、2026-12-19）
 *
 * 名前空間は takayama/scripts/convert_sessions.py の ID_NAMESPACE と同じ値。
 * 議案と一般質問の id は生成物にある値（convert_sessions.py の stable_id）をそのまま使い、ここでは作らない。
 * ここで作るのは、生成物に id の無い3つ：
 *
 * - 会期：「council_session:<会期の slug>」（新しく足す会期と、--all のとき）
 * - タグ：「tag:<label>」（新しく足すタグと、--all のとき）
 * - 委員会の審査：「bill_committee_review:<議案の id>:<委員会の名前>」
 *   （表の一意の組 (bill_id, committee_name) から決まるので、上書きで同じ行に当たる）
 *
 * どれも URL には出ない値。--sessions のときは、DB にもうある会期・タグの id はそのまま使う（slug・label で引く）。
 */
import { createHash } from "node:crypto";

export const ID_NAMESPACE = "07f0ced4-7b34-445a-9221-e8f80482045e";

function uuidBytes(uuid: string): Buffer {
  const hex = uuid.replace(/-/g, "");
  if (!/^[0-9a-f]{32}$/i.test(hex)) throw new Error(`UUID ではありません: ${uuid}`);
  return Buffer.from(hex, "hex");
}

/** RFC 4122 の UUID v5（Python の uuid.uuid5 と同じ値） */
export function uuidV5(name: string, namespace = ID_NAMESPACE): string {
  const hash = createHash("sha1")
    .update(Buffer.concat([uuidBytes(namespace), Buffer.from(name, "utf8")]))
    .digest();
  const b = hash.subarray(0, 16);
  b[6] = (b[6] & 0x0f) | 0x50;
  b[8] = (b[8] & 0x3f) | 0x80;
  const h = b.toString("hex");
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}

export const sessionIdOf = (slug: string) => uuidV5(`council_session:${slug}`);
export const tagIdOf = (label: string) => uuidV5(`tag:${label}`);
export const reviewIdOf = (billId: string, committeeName: string) =>
  uuidV5(`bill_committee_review:${billId}:${committeeName}`);
