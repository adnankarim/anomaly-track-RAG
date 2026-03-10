import { NextResponse } from "next/server";

const BACKEND_URL = process.env.BACKEND_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:5005";

export async function POST() {
    try {
        const response = await fetch(`${BACKEND_URL}/database/clear`, {
            method: "POST",
            cache: "no-store",
        });

        const text = await response.text();
        return new NextResponse(text, {
            status: response.status,
            headers: { "Content-Type": response.headers.get("Content-Type") || "application/json" },
        });
    } catch (error: unknown) {
        return NextResponse.json(
            { detail: error instanceof Error ? error.message : "Unable to reach backend service." },
            { status: 502 }
        );
    }
}
