import { loadAiReadersData } from "@/features/ai-readers/server/loaders/load-ai-readers-data";
import {
  buildAiReadersDocument,
  toAiReadersMarkdown,
} from "@/features/ai-readers/shared/ai-readers-content";

export const dynamic = "force-dynamic";

/** 高山市版: 「AI で読む方へ」と同じ中身を Markdown の文字で返す */
export async function GET() {
  const doc = buildAiReadersDocument(await loadAiReadersData());
  return new Response(toAiReadersMarkdown(doc), {
    headers: { "Content-Type": "text/plain; charset=utf-8" },
  });
}
