const API_URL = "/api";

export type SearchType = "lexical" | "semantic" | "hybrid";

export interface ProfileResult {
    name?: string;
    profil_id?: string;
    final_score?: number;
    retrieve_score?: number;
    llm_score?: number;
    combined_score?: number;
    llm_justification?: string;
    search_source?: string;
    scoring_method?: string;
    summary_profil?: string;
    mission?: string;
}

export interface RecommendResponse {
    mission_id: string;
    mission_text: string;
    search_type: string;
    count: number;
    results: ProfileResult[];
}

export interface IngestResponse {
    dataset_path: string;
    profiles_count: number;
    embedding_collection: string;
    meta_collection: string;
    status: string;
}

export interface ClearDatabaseResponse {
    status: string;
    database_name: string;
    deleted_collections: string[];
    deleted_count: number;
}

export interface IngestionJobResponse {
    job_id: string;
    filename: string;
    status: "queued" | "running" | "completed" | "failed";
    progress: string | null;
    result: IngestResponse | null;
    error: string | null;
}

export async function recommend(
    mission_text: string,
    search_type: SearchType
): Promise<RecommendResponse> {
    const res = await fetch(`${API_URL}/recommend`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mission_text, search_type }),
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || "Request failed");
    }
    return res.json();
}

export async function ingestDataset(file: File): Promise<IngestionJobResponse> {
    const formData = new FormData();
    formData.append("file", file);

    const res = await fetch(`${API_URL}/ingest`, {
        method: "POST",
        body: formData,
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || "Ingestion failed");
    }
    return res.json();
}

export async function getIngestionJob(jobId: string): Promise<IngestionJobResponse> {
    const res = await fetch(`${API_URL}/ingest?jobId=${encodeURIComponent(jobId)}`, {
        method: "GET",
        cache: "no-store",
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || "Unable to fetch ingestion job");
    }
    return res.json();
}

export async function clearDatabase(): Promise<ClearDatabaseResponse> {
    const res = await fetch(`${API_URL}/database/clear`, {
        method: "POST",
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || "Database clear failed");
    }
    return res.json();
}

export function getExportUrl(mission_id: string): string {
    return `${API_URL}/export/${mission_id}`;
}
