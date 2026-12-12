import { randomUUID } from "node:crypto";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import {
  cleanupTestUser,
  createTestUser,
  getAnonClient,
  getAuthenticatedClient,
} from "../utils";

/**
 * 全30テーブルは RLS 有効。
 * 高山市版（2026-12-09、`20261209000002_public_read_policies.sql`）：公開側が読む9テーブルにだけ
 * 「読むだけ」の決まりがある（publicReadTables）。それ以外は決まり0（default deny）。
 * anon / authenticated からの書き込みの権限は外してあるので、INSERT はどの表でも 42501 で断られる。
 */
const publicReadTables = [
  "council_sessions",
  "factions",
  "bills",
  "bill_contents",
  "tags",
  "bills_tags",
  "faction_stances",
  "general_questions",
  "bill_committee_reviews",
] as const;

/** 一般質問は、原文の列（raw_text・answer_raw_text）を読ませない。読ませる列 */
const generalQuestionColumns =
  "id, council_session_id, question_type, questioner_name, questioner_party, questioner_number, session_day, question_order, summary, topics, source_url, publish_status, created_at, updated_at, question_date, search_text";

const allTables = [
  // 01. 共通土台・議会マスター
  "council_sessions",
  "committees",
  "factions",
  "ai_settings",
  // 02. 議案
  "bills",
  "bill_contents",
  "tags",
  "bills_tags",
  "faction_stances",
  "preview_tokens",
  // 03. 一般質問・代表質問
  "general_questions",
  // 04. 委員会議事録
  "committee_meetings",
  "committee_meeting_topics",
  // 05. 首長の記者会見
  "press_conferences",
  "press_conference_items",
  "press_conference_turns",
  // 06. AIチャット
  "chats",
  "chat_usage_events",
  // 07. AIインタビュー・トピック分析
  "interview_configs",
  "interview_questions",
  "interview_sessions",
  "interview_messages",
  "interview_report",
  "interview_rating_feedbacks",
  "report_reactions",
  "expert_registrations",
  "topic_analysis_versions",
  "topic_analysis_topics",
  "topic_analysis_classifications",
  // 高山市版
  "bill_committee_reviews",
] as const;

const tables = allTables.filter(
  (t) => !(publicReadTables as readonly string[]).includes(t)
);

describe("RLS default deny（決まりの無い21テーブル）と読むだけの9テーブル", () => {
  describe("anon クライアント", () => {
    const anon = getAnonClient();

    for (const table of tables) {
      it(`${table}: SELECT が空結果になる`, async () => {
        const { data, error } = await anon.from(table).select("*").limit(1);
        expect(error).toBeNull();
        expect(data).toEqual([]);
      });
    }

    for (const table of publicReadTables) {
      it(`${table}: SELECT はエラーにならない（読むだけの決まり）`, async () => {
        const columns =
          table === "general_questions" ? generalQuestionColumns : "*";
        const { error } = await anon.from(table).select(columns).limit(1);
        expect(error).toBeNull();
      });
    }

    it("general_questions: 原文の列（raw_text・answer_raw_text）は読めない", async () => {
      for (const column of ["raw_text", "answer_raw_text"]) {
        const { error } = await anon
          .from("general_questions")
          .select(column)
          .limit(1);
        expect(error).not.toBeNull();
        expect(error?.code).toBe("42501");
      }
    });

    it("bills: 下書き（draft）の議案は読めない", async () => {
      const { data, error } = await anon
        .from("bills")
        .select("id")
        .not("publish_status", "in", "(published,coming_soon)");
      expect(error).toBeNull();
      expect(data).toEqual([]);
    });

    it("bills: INSERT が RLS で拒否される", async () => {
      const { error } = await anon.from("bills").insert({
        name: "不正な挿入テスト",
        status: "submitted",
        publish_status: "draft",
      });
      expect(error).not.toBeNull();
      expect(error?.code).toBe("42501");
    });

    it("council_sessions: INSERT が RLS で拒否される", async () => {
      const { error } = await anon.from("council_sessions").insert({
        name: "不正な挿入テスト",
        start_date: "2025-01-01",
        end_date: "2025-06-30",
        slug: "rls-test",
      });
      expect(error).not.toBeNull();
      expect(error?.code).toBe("42501");
    });
  });

  describe("authenticated クライアント", () => {
    let userId: string;
    let email: string;
    const password = "test-password-123";

    beforeAll(async () => {
      email = `rls-test-${randomUUID()}@example.com`;
      const user = await createTestUser(email, password);
      userId = user.id;
    });

    afterAll(async () => {
      await cleanupTestUser(userId);
    });

    for (const table of tables) {
      it(`${table}: SELECT が空結果になる`, async () => {
        const client = await getAuthenticatedClient(email, password);
        const { data, error } = await client.from(table).select("*").limit(1);
        expect(error).toBeNull();
        expect(data).toEqual([]);
      });
    }

    it("bills: INSERT が RLS で拒否される", async () => {
      const client = await getAuthenticatedClient(email, password);
      const { error } = await client.from("bills").insert({
        name: "不正な挿入テスト",
        status: "submitted",
        publish_status: "draft",
      });
      expect(error).not.toBeNull();
      expect(error?.code).toBe("42501");
    });

    it("council_sessions: INSERT が RLS で拒否される", async () => {
      const client = await getAuthenticatedClient(email, password);
      const { error } = await client.from("council_sessions").insert({
        name: "不正な挿入テスト",
        start_date: "2025-01-01",
        end_date: "2025-06-30",
        slug: "rls-test",
      });
      expect(error).not.toBeNull();
      expect(error?.code).toBe("42501");
    });
  });
});
