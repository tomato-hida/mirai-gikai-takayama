/**
 * 高山市版: メンテナンス中の表示（2026-12-13）
 *
 * 環境変数 MAINTENANCE_MODE が "on" のとき、公開側のすべてのページ（/llms.txt とサイトマップを含む。
 * /api/revalidate は除く）が、状態 503 と Retry-After: 600 で、次の2行だけの短いページを返す。
 * 判定は middleware.ts の頭で行い、DB を読まない。文言は変えない。
 */
export const MAINTENANCE_LINES = [
  "ただいま、データを入れ替えています。",
  "10分ほどあとに、もう一度開いてください。",
] as const;

export const MAINTENANCE_RETRY_AFTER_SECONDS = 600;

/** メンテナンス中でも通す道（入れ直しのあとにキャッシュを消すため） */
const MAINTENANCE_EXEMPT_PATHS = ["/api/revalidate"];

export function isMaintenanceMode(
  value: string | undefined = process.env.MAINTENANCE_MODE
): boolean {
  return value === "on";
}

export function isMaintenanceExempt(pathname: string): boolean {
  return MAINTENANCE_EXEMPT_PATHS.some(
    (p) => pathname === p || pathname.startsWith(`${p}/`)
  );
}

export function buildMaintenanceResponse(pathname: string): Response {
  const headers = {
    "Retry-After": String(MAINTENANCE_RETRY_AFTER_SECONDS),
    "Cache-Control": "no-store",
  };
  if (pathname === "/llms.txt") {
    return new Response(`${MAINTENANCE_LINES.join("\n")}\n`, {
      status: 503,
      headers: { ...headers, "Content-Type": "text/plain; charset=utf-8" },
    });
  }
  const body = `<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>${MAINTENANCE_LINES[0]}</title>
</head>
<body style="font-family: sans-serif; line-height: 1.8; padding: 2rem 1rem;">
<p>${MAINTENANCE_LINES[0]}</p>
<p>${MAINTENANCE_LINES[1]}</p>
</body>
</html>
`;
  return new Response(body, {
    status: 503,
    headers: { ...headers, "Content-Type": "text/html; charset=utf-8" },
  });
}
