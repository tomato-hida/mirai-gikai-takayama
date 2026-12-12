import { createClient } from "@supabase/supabase-js";
import type { Database } from "../types/supabase.types";

/**
 * 高山市版: 公開側（web）が DB を読むための client。匿名の鍵（anon）で、クッキーを持たない。
 *
 * - RLS が効く。読めるのは、決まり（`20261209000002_public_read_policies.sql`）で
 *   「読むだけ」を許した表と行だけ。書き込みはできない
 * - クッキーもセッションも使わないので、`unstable_cache` の中で使える
 * - service role の鍵は要らない
 */
export function createPublicClient() {
  const url = process.env.SUPABASE_URL || process.env.NEXT_PUBLIC_SUPABASE_URL;
  const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!url || !anonKey) {
    throw new Error(
      "公開側の DB の client を作れません：SUPABASE_URL（または NEXT_PUBLIC_SUPABASE_URL）と NEXT_PUBLIC_SUPABASE_ANON_KEY が要ります"
    );
  }
  return createClient<Database>(url, anonKey, {
    auth: {
      persistSession: false,
      autoRefreshToken: false,
      detectSessionInUrl: false,
    },
  });
}
