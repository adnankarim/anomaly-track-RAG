"use client";

import { useState } from "react";
import { SearchType } from "@/services/api";

interface Props {
    onSubmit: (mission: string, searchType: SearchType) => void;
    loading: boolean;
}

export function MissionForm({ onSubmit, loading }: Props) {
    const [mission, setMission] = useState("");
    const [searchType, setSearchType] = useState<SearchType>("hybrid");

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (mission.trim()) onSubmit(mission.trim(), searchType);
    };

    return (
        <form onSubmit={handleSubmit} className="space-y-6">
            <div className="relative group">
                <label className="block text-xs font-black uppercase tracking-widest text-slate-500 mb-2 group-focus-within:text-indigo-400 transition-colors">
                    Mission Requirements
                </label>
                <textarea
                    className="w-full rounded-2xl bg-slate-900/50 border border-slate-700 text-slate-100 px-5 py-4 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50 focus:border-indigo-500/50 transition-all resize-none placeholder-slate-600 min-h-[140px]"
                    placeholder="Enter mission details (e.g., Python, Machine Learning, Finance, Power BI)..."
                    value={mission}
                    onChange={(e) => setMission(e.target.value)}
                    disabled={loading}
                />
                <div className="absolute top-0 right-0 p-3 opacity-0 group-focus-within:opacity-100 transition-opacity">
                    <div className="w-1.5 h-1.5 rounded-full bg-indigo-500 animate-pulse" />
                </div>
            </div>

            <div className="flex flex-col md:flex-row items-end gap-6">
                <div className="flex-1 w-full relative">
                    <label className="block text-xs font-black uppercase tracking-widest text-slate-500 mb-2">
                        Discovery Mode
                    </label>
                    <select
                        className="w-full appearance-none rounded-2xl bg-slate-900/50 border border-slate-700 text-slate-100 px-5 py-3.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/50 transition-all cursor-pointer"
                        value={searchType}
                        onChange={(e) => setSearchType(e.target.value as SearchType)}
                        disabled={loading}
                    >
                        <option value="hybrid">Hybrid Intelligent Search (Recommended)</option>
                        <option value="semantic">Semantic Vector Search</option>
                        <option value="lexical">Traditional Lexical Search</option>
                    </select>
                    <div className="absolute right-5 bottom-4 pointer-events-none text-slate-500">
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 9l-7 7-7-7" />
                        </svg>
                    </div>
                </div>

                <button
                    type="submit"
                    disabled={loading || !mission.trim()}
                    className="w-full md:w-auto px-10 py-3.5 rounded-2xl bg-indigo-600 hover:bg-indigo-500 hover:shadow-lg hover:shadow-indigo-500/20 disabled:opacity-20 disabled:cursor-not-allowed text-white font-black text-sm uppercase tracking-widest transition-all active:scale-95 flex items-center justify-center gap-3 overflow-hidden relative group"
                >
                    <span className="relative z-10 transition-transform group-hover:scale-110">
                        {loading ? "Analysing..." : "Find Experts"}
                    </span>
                    {loading && (
                        <svg className="animate-spin h-4 w-4 relative z-10" viewBox="0 0 24 24" fill="none">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                        </svg>
                    )}
                    <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/10 to-transparent -translate-x-full group-hover:translate-x-full transition-transform duration-1000" />
                </button>
            </div>
        </form>
    );
}
