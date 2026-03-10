"use client";

import { FormEvent, useEffect, useState } from "react";
import {
    ClearDatabaseResponse,
    IngestResponse,
    IngestionJobResponse,
    clearDatabase,
    getIngestionJob,
    ingestDataset,
} from "@/services/api";

interface Props {
    loading: boolean;
    onStart?: () => void;
    onComplete?: (result: IngestResponse) => void;
    onError?: (message: string) => void;
}

export function IngestionPanel({ loading, onStart, onComplete, onError }: Props) {
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [result, setResult] = useState<IngestResponse | null>(null);
    const [clearResult, setClearResult] = useState<ClearDatabaseResponse | null>(null);
    const [job, setJob] = useState<IngestionJobResponse | null>(null);

    useEffect(() => {
        if (!job || job.status === "completed" || job.status === "failed") return;

        const interval = window.setInterval(async () => {
            try {
                const nextJob = await getIngestionJob(job.job_id);
                setJob(nextJob);

                if (nextJob.status === "completed" && nextJob.result) {
                    setResult(nextJob.result);
                    onComplete?.(nextJob.result);
                }

                if (nextJob.status === "failed") {
                    onError?.(nextJob.error || "Dataset ingestion failed.");
                }
            } catch (error: unknown) {
                onError?.(error instanceof Error ? error.message : "Unable to track ingestion job.");
            }
        }, 3000);

        return () => window.clearInterval(interval);
    }, [job, onComplete, onError]);

    const handleSubmit = async (event: FormEvent) => {
        event.preventDefault();
        if (!selectedFile) return;

        onStart?.();
        setResult(null);
        setClearResult(null);
        setJob(null);

        try {
            const response = await ingestDataset(selectedFile);
            setJob(response);
        } catch (error: unknown) {
            onError?.(error instanceof Error ? error.message : "Dataset ingestion failed.");
        }
    };

    const handleClearDatabase = async () => {
        const confirmed = window.confirm(
            "This will empty the complete MongoDB database used by the app. Do you want to continue?"
        );
        if (!confirmed) return;

        onStart?.();
        setResult(null);
        setClearResult(null);
        setJob(null);

        try {
            const response = await clearDatabase();
            setClearResult(response);
            onComplete?.({
                dataset_path: "Database cleared",
                profiles_count: 0,
                embedding_collection: "-",
                meta_collection: "-",
                status: response.status,
            });
        } catch (error: unknown) {
            onError?.(error instanceof Error ? error.message : "Database clear failed.");
        }
    };

    return (
        <div className="space-y-6">
            <div className="glass rounded-[2.5rem] p-8 md:p-10 shadow-3xl">
                <div className="mb-8">
                    <p className="text-xs font-black uppercase tracking-[0.25em] text-amber-400">
                        Data Ingestion
                    </p>
                    <h2 className="mt-2 text-2xl font-black tracking-tight text-white">
                        Load the full consultant dataset
                    </h2>
                    <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-400">
                        This imports the complete dataset into MongoDB, rebuilds profile metadata,
                        regenerates embeddings, and recreates the search indexes used by the recommender.
                    </p>
                </div>

                <form onSubmit={handleSubmit} className="space-y-5">
                    <div>
                        <label className="mb-1 block text-sm font-semibold text-slate-300">
                            Upload Dataset JSON
                        </label>
                        <input
                            type="file"
                            accept=".json,application/json"
                            onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
                            disabled={loading}
                            className="w-full rounded-xl border border-slate-600 bg-slate-800 px-4 py-3 text-sm text-slate-300 file:mr-4 file:rounded-lg file:border-0 file:bg-amber-500 file:px-4 file:py-2 file:text-sm file:font-bold file:text-slate-950 hover:file:bg-amber-400"
                        />
                    </div>

                    <div className="rounded-2xl border border-amber-500/20 bg-amber-500/10 px-4 py-4 text-sm text-amber-100">
                        Recommended file: <span className="font-mono">dataset_profil.json</span>
                        {selectedFile && (
                            <span className="block mt-2 text-amber-50">
                                Selected: <span className="font-mono">{selectedFile.name}</span>
                            </span>
                        )}
                    </div>

                    <button
                        type="submit"
                        disabled={loading || !selectedFile}
                        className="inline-flex items-center gap-2 rounded-xl bg-amber-500 px-5 py-2.5 text-sm font-bold text-slate-950 transition hover:bg-amber-400 disabled:cursor-not-allowed disabled:opacity-40"
                    >
                        {loading ? "Ingesting dataset..." : "Ingest Complete Dataset"}
                    </button>

                    <button
                        type="button"
                        onClick={handleClearDatabase}
                        disabled={loading}
                        className="ml-3 inline-flex items-center gap-2 rounded-xl border border-red-500/40 bg-red-500/10 px-5 py-2.5 text-sm font-bold text-red-200 transition hover:bg-red-500/20 disabled:cursor-not-allowed disabled:opacity-40"
                    >
                        {loading ? "Working..." : "Empty Complete DB"}
                    </button>
                </form>
            </div>

            {job && (
                <div className="rounded-[2rem] border border-amber-500/20 bg-amber-500/10 p-6 text-sm text-amber-50">
                    <p className="text-xs font-black uppercase tracking-[0.25em] text-amber-300">
                        Ingestion Job
                    </p>
                    <div className="mt-4 grid gap-4 md:grid-cols-2">
                        <div>
                            <p className="text-slate-300">File</p>
                            <p className="mt-1 font-mono text-xs">{job.filename}</p>
                        </div>
                        <div>
                            <p className="text-slate-300">Status</p>
                            <p className="mt-1 text-xl font-black text-white">{job.status}</p>
                        </div>
                        {job.progress && (
                            <div className="md:col-span-2">
                                <p className="text-slate-300">Progress</p>
                                <p className="mt-1 text-sm font-semibold text-amber-200 animate-pulse">{job.progress}</p>
                            </div>
                        )}
                        <div className="md:col-span-2">
                            <p className="text-slate-300">Job ID</p>
                            <p className="mt-1 break-all font-mono text-xs">{job.job_id}</p>
                        </div>
                    </div>
                </div>
            )}

            {result && (
                <div className="rounded-[2rem] border border-emerald-500/20 bg-emerald-500/10 p-6 text-sm text-emerald-50">
                    <p className="text-xs font-black uppercase tracking-[0.25em] text-emerald-300">
                        Ingestion Completed
                    </p>
                    <div className="mt-4 grid gap-4 md:grid-cols-2">
                        <div>
                            <p className="text-slate-300">Dataset</p>
                            <p className="mt-1 break-all font-mono text-xs">{result.dataset_path}</p>
                        </div>
                        <div>
                            <p className="text-slate-300">Profiles loaded</p>
                            <p className="mt-1 text-2xl font-black text-white">{result.profiles_count}</p>
                        </div>
                        <div>
                            <p className="text-slate-300">Embedding collection</p>
                            <p className="mt-1 font-semibold text-white">{result.embedding_collection}</p>
                        </div>
                        <div>
                            <p className="text-slate-300">Meta collection</p>
                            <p className="mt-1 font-semibold text-white">{result.meta_collection}</p>
                        </div>
                    </div>
                </div>
            )}

            {clearResult && (
                <div className="rounded-[2rem] border border-red-500/20 bg-red-500/10 p-6 text-sm text-red-50">
                    <p className="text-xs font-black uppercase tracking-[0.25em] text-red-300">
                        Database Cleared
                    </p>
                    <div className="mt-4 grid gap-4 md:grid-cols-2">
                        <div>
                            <p className="text-slate-300">Database</p>
                            <p className="mt-1 font-semibold text-white">{clearResult.database_name}</p>
                        </div>
                        <div>
                            <p className="text-slate-300">Deleted collections</p>
                            <p className="mt-1 text-2xl font-black text-white">{clearResult.deleted_count}</p>
                        </div>
                        <div className="md:col-span-2">
                            <p className="text-slate-300">Collections removed</p>
                            <p className="mt-1 break-all font-mono text-xs">
                                {clearResult.deleted_collections.length > 0
                                    ? clearResult.deleted_collections.join(", ")
                                    : "No collections found."}
                            </p>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
