// Export types
export type { Database } from "../types/supabase.types";

// Framework-agnostic clients
export {
  createAdminClient,
  hasServiceRoleKey,
  MissingServiceRoleKeyError,
} from "./admin";
export { createClient as createBrowserClient } from "./browser";
// 高山市版: 公開側（web）が読むための、匿名の鍵でクッキーを持たない client
export { createPublicClient } from "./public";
// 高山市版: 公開側の読み取りで「読めなかった」を表す誤り（read-guard.ts）
export {
  DbReadError,
  isDbReadError,
  READ_RETRY_WAIT_MS,
  READ_TIMEOUT_MS,
} from "./read-guard";
