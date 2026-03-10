import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL = process.env.BACKEND_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:5005";

export async function GET(
    _request: NextRequest,
    context: { params: { missionId: string } }
) {
    try {
        const response = await fetch(`${BACKEND_URL}/export/${context.params.missionId}`, {
            method: "GET",
            cache: "no-store",
        });

        const buffer = await response.arrayBuffer();
        return new NextResponse(buffer, {
            status: response.status,
            headers: {
                "Content-Type":
                    response.headers.get("Content-Type") ||
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "Content-Disposition":
                    response.headers.get("Content-Disposition") ||
                    `attachment; filename=recommendation_${context.params.missionId}.xlsx`,
            },
        });
    } catch (error: unknown) {
        return NextResponse.json(
            { detail: error instanceof Error ? error.message : "Unable to reach backend service." },
            { status: 502 }
        );
    }
}
