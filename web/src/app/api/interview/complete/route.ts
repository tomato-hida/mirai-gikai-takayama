import { NextResponse } from "next/server";
import { siteConfig } from "@/config/site.config";
import { updateReportPublicSetting } from "@/features/interview-report/server/repositories/interview-report-repository";
import { completeInterviewSession } from "@/features/interview-session/server/services/complete-interview-session";
import { verifySessionOwnership } from "@/features/interview-session/server/utils/verify-session-ownership";

export async function POST(req: Request) {
  // 高山市版: AIインタビューを切っているときは、匿名ログインの有無に関係なく 404
  if (!siteConfig.features.aiInterview) {
    return NextResponse.json({ error: "Not Found" }, { status: 404 });
  }

  const { sessionId, isPublic } = await req.json();

  if (!sessionId) {
    return NextResponse.json({ error: "Missing sessionId" }, { status: 400 });
  }

  const ownershipResult = await verifySessionOwnership(sessionId);
  if (!ownershipResult.authorized) {
    return NextResponse.json({ error: ownershipResult.error }, { status: 403 });
  }

  try {
    const report = await completeInterviewSession({
      sessionId,
    });

    if (typeof isPublic === "boolean") {
      await updateReportPublicSetting(report.id, isPublic);
    }

    return NextResponse.json({ report });
  } catch (error) {
    console.error("Complete interview error:", error);
    return NextResponse.json(
      {
        error:
          error instanceof Error
            ? error.message
            : "Failed to complete interview",
      },
      { status: 500 }
    );
  }
}
