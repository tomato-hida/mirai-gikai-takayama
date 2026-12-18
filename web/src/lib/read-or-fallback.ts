import { isDbReadError } from "@mirai-gikai/supabase";

/**
 * 高山市版: DB を読めなかった（DbReadError）ときだけ、代わりのものを返す（2026-12-19。運用 第2段階）。
 * ページ全体を落としたくない部品（ヘッダーの会期の並び、フッターの兎の場所）に使う。
 * unstable_cache の外で使うこと（中で使うと、代わりのものが覚えられる）。
 * DbReadError でない誤り（作りの誤り）は、そのまま投げる。
 */
export async function readOrFallback<T>(
  read: Promise<T>,
  fallback: T,
  label: string
): Promise<T> {
  try {
    return await read;
  } catch (e) {
    if (!isDbReadError(e)) throw e;
    console.error(`${label}: ${e.message}`);
    return fallback;
  }
}
