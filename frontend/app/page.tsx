"use client";

import { useState } from "react";
import { EvaluationReport } from "@/components/EvaluationReport";
import { IngestionPanel } from "@/components/IngestionPanel";
import { MissionForm } from "@/components/MissionForm";
import { ResultsTable } from "@/components/ResultsTable";
import { recommend, SearchType, ProfileResult } from "@/services/api";

export default function Home() {
    const [activeTab, setActiveTab] = useState<"search" | "ingest">("search");
    const [loading, setLoading] = useState(false);
    const [ingesting, setIngesting] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [results, setResults] = useState<ProfileResult[]>([]);
    const [missionId, setMissionId] = useState<string | null>(null);
    const [lastMission, setLastMission] = useState("");
    const [lastSearchType, setLastSearchType] = useState<SearchType>("hybrid");

    const handleSubmit = async (mission: string, searchType: SearchType) => {
        setLoading(true);
        setError(null);
        setResults([]);
        setMissionId(null);
        setLastMission(mission);
        setLastSearchType(searchType);
        try {
            const data = await recommend(mission, searchType);
            setMissionId(data.mission_id);
            setResults(data.results);
        } catch (e: unknown) {
            setError(e instanceof Error ? e.message : "An unexpected error occurred.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <main className="min-h-screen relative overflow-hidden">
            {/* Background elements */}
            <div className="mesh-gradient" />

            {/* Header / Navbar */}
            <nav className="sticky top-0 z-50 glass border-b border-slate-800/60 px-6 py-4">
                <div className="max-w-6xl mx-auto flex items-center justify-between">
                    <div className="flex items-center gap-4">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 to-emerald-500 flex items-center justify-center text-white shadow-lg shadow-indigo-500/20">
                            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M13 10V3L4 14h7v7l9-11h-7z" />
                            </svg>
                        </div>
                        <div>
                            <h1 className="text-white font-black text-xl tracking-tight leading-none animate-glow">
                                AI4HR <span className="text-indigo-400">Recruiter</span>
                            </h1>
                            <div className="flex items-center gap-2 mt-1">
                                <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                                <span className="text-slate-400 text-[10px] uppercase font-black tracking-widest">System Operational</span>
                            </div>
                        </div>
                    </div>
                </div>
            </nav>

            {/* Content */}
            <div className="max-w-6xl mx-auto px-6 py-12 space-y-12 relative z-10">
                <div className="flex flex-wrap gap-3">
                    <button
                        type="button"
                        onClick={() => setActiveTab("search")}
                        className={`rounded-xl px-4 py-2 text-sm font-bold transition ${
                            activeTab === "search"
                                ? "bg-indigo-600 text-white"
                                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                        }`}
                    >
                        Search
                    </button>
                    <button
                        type="button"
                        onClick={() => setActiveTab("ingest")}
                        className={`rounded-xl px-4 py-2 text-sm font-bold transition ${
                            activeTab === "ingest"
                                ? "bg-amber-500 text-slate-950"
                                : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                        }`}
                    >
                        Ingest Dataset
                    </button>
                </div>

                {activeTab === "search" && (
                    <div className="glass rounded-[2.5rem] p-8 md:p-10 shadow-3xl">
                        <div className="mb-8">
                            <h2 className="text-2xl font-black text-white tracking-tight">Expert Discovery</h2>
                            <p className="text-slate-400 text-sm mt-1">Define mission parameters to identify top-tier consultant matches.</p>
                        </div>
                        <MissionForm onSubmit={handleSubmit} loading={loading} />
                    </div>
                )}

                {activeTab === "ingest" && (
                    <IngestionPanel
                        loading={ingesting}
                        onStart={() => {
                            setError(null);
                            setIngesting(true);
                        }}
                        onComplete={() => {
                            setIngesting(false);
                        }}
                        onError={(message) => {
                            setError(message);
                            setIngesting(false);
                        }}
                    />
                )}

                {/* Error */}
                {error && (
                    <div className="rounded-2xl bg-red-500/10 border border-red-500/20 px-6 py-5 flex items-center gap-4 text-red-400 animate-in fade-in slide-in-from-top-4">
                        <svg className="w-6 h-6 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                        </svg>
                        <p className="text-sm font-medium"><strong>Pipeline Error:</strong> {error}</p>
                    </div>
                )}

                {/* Results Section */}
                {!loading && results.length > 0 && (
                    <div className="space-y-10 animate-in fade-in slide-in-from-bottom-6 duration-700">
                        <EvaluationReport
                            mission={lastMission}
                            searchType={lastSearchType}
                            results={results}
                        />

                        <div className="glass rounded-[2.5rem] p-8 md:p-10">
                            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
                                <div>
                                    <h3 className="text-xl font-black text-white tracking-tight">Ranked Candidates</h3>
                                    <p className="text-slate-400 text-xs mt-1 uppercase tracking-widest font-bold">
                                        Source Query: <span className="text-indigo-400">{lastMission}</span>
                                    </p>
                                </div>
                            </div>
                            <ResultsTable results={results} missionId={missionId} />
                        </div>
                    </div>
                )}

                {loading && (
                    <div className="text-center py-20">
                        <div className="inline-flex items-center gap-3 px-6 py-3 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-400">
                            <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24" fill="none">
                                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                            </svg>
                            <span className="font-bold text-sm tracking-widest uppercase">Executing Recommendation Neural Network...</span>
                        </div>
                    </div>
                )}

                {ingesting && (
                    <div className="text-center py-20">
                        <div className="inline-flex items-center gap-3 px-6 py-3 rounded-full bg-amber-500/10 border border-amber-500/20 text-amber-300">
                            <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24" fill="none">
                                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                            </svg>
                            <span className="font-bold text-sm tracking-widest uppercase">Ingesting dataset and rebuilding indexes...</span>
                        </div>
                    </div>
                )}

                {/* Empty state */}
                {!loading && !ingesting && activeTab === "search" && results.length === 0 && !error && (
                    <div className="text-center py-20 group">
                        <div className="inline-flex items-center justify-center w-20 h-20 rounded-[2rem] bg-slate-900/50 border border-slate-800 text-slate-600 mb-6 group-hover:scale-110 group-hover:text-indigo-500 group-hover:border-indigo-500/50 transition-all duration-500">
                            <svg className="w-10 h-10" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                            </svg>
                        </div>
                        <h3 className="text-slate-300 font-bold text-lg">Ready to Analyze</h3>
                        <p className="text-slate-500 text-sm mt-2 max-w-sm mx-auto">
                            The recommendation engine is waiting for your mission description.
                            Results will be processed via <span className="text-indigo-400 font-bold">Qwen-LLM</span>.
                        </p>
                    </div>
                )}
            </div>
        </main>
    );
}
