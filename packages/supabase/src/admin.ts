import { createClient } from "@supabase/supabase-js";
import type { Database } from "../types/supabase.types";

/** 高山市版: service role の鍵が無いときに createAdminClient() が投げる例外 */
export class MissingServiceRoleKeyError extends Error {
  constructor() {
    super(
      "SUPABASE_SERVICE_ROLE_KEY が設定されていません（service role の client は作れません）。公開側（web）は匿名の鍵で動きます。service role が要るのは、プレビュー・管理画面・seed だけです"
    );
    this.name = "MissingServiceRoleKeyError";
  }
}

/** 高山市版: service role の鍵が設定されているか */
export function hasServiceRoleKey(): boolean {
  return Boolean(process.env.SUPABASE_SERVICE_ROLE_KEY);
}

// Service role client for server-side operations that bypass RLS
export function createAdminClient() {
  const serviceRoleKey = process.env.SUPABASE_SERVICE_ROLE_KEY;
  if (!serviceRoleKey) {
    throw new MissingServiceRoleKeyError();
  }
  return createClient<Database>(process.env.SUPABASE_URL!, serviceRoleKey);
}
