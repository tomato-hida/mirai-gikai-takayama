import "server-only";
import type { Route } from "next";
import Link from "next/link";
import { routes } from "@/lib/routes";
import { membersData } from "../../shared/members-data.generated";

const NAMES = new Set(membersData.members.map((m) => m.name));

/**
 * 高山市版: 議員の氏名を、議員のページへのリンクにする（議員の表にいる人だけ。いない人は字のまま）。
 * 見えている字は氏名のまま変えない
 */
export function MemberNameLink({ name }: { name: string }) {
  if (!NAMES.has(name)) return <>{name}</>;
  return (
    <Link
      href={routes.memberDetail(name) as Route}
      className="underline underline-offset-2"
    >
      {name}
    </Link>
  );
}
