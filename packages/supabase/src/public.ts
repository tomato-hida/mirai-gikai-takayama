import { createClient } from "@supabase/supabase-js";
import type { Database } from "../types/supabase.types";
import { guardClient, guardedFetch } from "./read-guard";

/**
 * 高山市版: 公開側（web）が DB を読むための client。匿名の鍵（anon）で、クッキーを持たない。
 *
 * - RLS が効く。読めるのは、決まり（`20261209000002_public_read_policies.sql`）で
 *   「読むだけ」を許した表と行だけ。書き込みはできない
 * - クッキーもセッションも使わないので、`unstable_cache` の中で使える
 * - service role の鍵は要らない
 * - 読み取りは read-guard.ts を通す（2026-12-19。運用 第2段階）：1回の要求は5秒で諦め、一時の誤りなら1回だけ読み直し、
 *   それでも読めなければ DbReadError を投げる（「無い」は、いままでどおり誤りとして返す）。
 *   読めなかった結果を unstable_cache が「無い」として覚えないため
 */
export function createPublicClient() {
  const url = process.env.SUPABASE_URL || process.env.NEXT_PUBLIC_SUPABASE_URL;
  const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!url || !anonKey) {
    throw new Error(
      "公開側の DB の client を作れません：SUPABASE_URL（または NEXT_PUBLIC_SUPABASE_URL）と NEXT_PUBLIC_SUPABASE_ANON_KEY が要ります"
    );
  }
  return guardClient(
    createClient<Database>(url, anonKey, {
      auth: {
        persistSession: false,
        autoRefreshToken: false,
        detectSessionInUrl: false,
      },
      global: { fetch: guardedFetch() },
    })
  );
}
