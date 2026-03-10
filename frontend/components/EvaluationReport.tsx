"use client";

import { ProfileResult, SearchType } from "@/services/api";

interface Props {
    mission: string;
    searchType: SearchType;
    results: ProfileResult[];
}

const SEARCH_LABELS: Record<SearchType, string> = {
    hybrid: "Hybrid search",
    semantic: "Semantic search",
    lexical: "Lexical search",
};

const SEARCH_DESCRIPTIONS: Record<SearchType, string> = {
    hybrid: "Combines lexical matching with semantic similarity, then validates the shortlist with LLM evaluation.",
    semantic: "Finds candidates through embedding similarity, then validates the shortlist with LLM evaluation.",
    lexical: "Finds candidates through keyword and text matching, then validates the shortlist with LLM evaluation.",
};

function fmt(value?: number, digits = 3) {
    return value != null ? value.toFixed(digits) : "--";
}

export function EvaluationReport({ mission, searchType, results }: Props) {
    if (results.length === 0) return null;

    const topProfile = [...results].sort((a, b) => (b.final_score ?? 0) - (a.final_score ?? 0))[0];
    const avgFinal =
        results.reduce((sum, item) => sum + (item.final_score ?? 0), 0) / results.length;
    const avgRetrieve =
        results.reduce((sum, item) => sum + (item.retrieve_score ?? 0), 0) / results.length;
    const avgLlm =
        results.reduce((sum, item) => sum + (item.llm_score ?? 0), 0) / results.length;

    const shortlist = [...results]
        .sort((a, b) => (b.final_score ?? 0) - (a.final_score ?? 0))
        .slice(0, 5);

    return (
        <section className="rounded-3xl border border-emerald-500/20 bg-gradient-to-br from-emerald-950/60 via-slate-900 to-slate-950 p-6 shadow-2xl shadow-emerald-950/20">
            <div className="flex flex-col gap-4 border-b border-emerald-500/10 pb-5 md:flex-row md:items-start md:justify-between">
                <div className="space-y-2">
                    <p className="text-xs font-black uppercase tracking-[0.28em] text-emerald-400">
                        Evaluation Report
                    </p>
                    <h2 className="text-2xl font-black tracking-tight text-white">
                        Search assessment for this mission
                    </h2>
                    <p className="max-w-3xl text-sm leading-6 text-slate-300">
                        {mission}
                    </p>
                </div>
                <div className="rounded-2xl border border-emerald-500/20 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-100">
                    <div className="font-bold">{SEARCH_LABELS[searchType]}</div>
                    <div className="mt-1 max-w-xs text-xs leading-5 text-emerald-50/80">
                        {SEARCH_DESCRIPTIONS[searchType]}
                    </div>
                </div>
            </div>

            <div className="mt-6 grid gap-4 md:grid-cols-4">
                <div className="rounded-2xl border border-slate-800 bg-slate-950/60 p-4">
                    <p className="text-[11px] font-black uppercase tracking-[0.2em] text-slate-500">
                        Profiles
                    </p>
                    <p className="mt-2 text-3xl font-black text-white">{results.length}</p>
                    <p className="mt-1 text-xs text-slate-400">Candidates returned for this search</p>
                </div>
                <div className="rounded-2xl border border-slate-800 bg-slate-950/60 p-4">
                    <p className="text-[11px] font-black uppercase tracking-[0.2em] text-slate-500">
                        Avg Final
                    </p>
                    <p className="mt-2 text-3xl font-black text-emerald-400">{fmt(avgFinal)}</p>
                    <p className="mt-1 text-xs text-slate-400">Overall ranking score</p>
                </div>
                <div className="rounded-2xl border border-slate-800 bg-slate-950/60 p-4">
                    <p className="text-[11px] font-black uppercase tracking-[0.2em] text-slate-500">
                        Avg Retrieval
                    </p>
                    <p className="mt-2 text-3xl font-black text-sky-400">{fmt(avgRetrieve)}</p>
                    <p className="mt-1 text-xs text-slate-400">Search engine relevance</p>
                </div>
                <div className="rounded-2xl border border-slate-800 bg-slate-950/60 p-4">
                    <p className="text-[11px] font-black uppercase tracking-[0.2em] text-slate-500">
                        Avg LLM
                    </p>
                    <p className="mt-2 text-3xl font-black text-indigo-400">{fmt(avgLlm)}</p>
                    <p className="mt-1 text-xs text-slate-400">AI evaluation score</p>
                </div>
            </div>

            {topProfile && (
                <div className="mt-6 rounded-2xl border border-emerald-500/15 bg-emerald-500/5 p-5">
                    <p className="text-[11px] font-black uppercase tracking-[0.2em] text-emerald-400">
                        Best Match
                    </p>
                    <div className="mt-2 flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
                        <div>
                            <h3 className="text-xl font-black text-white">
                                {topProfile.name ?? topProfile.profil_id ?? "Top profile"}
                            </h3>
                            <p className="mt-1 text-sm text-slate-300">
                                Source: {topProfile.search_source ?? "--"} | Method: {topProfile.scoring_method ?? "--"}
                            </p>
                        </div>
                        <div className="rounded-xl bg-slate-950/70 px-4 py-3 text-right">
                            <p className="text-[11px] font-black uppercase tracking-[0.2em] text-slate-500">
                                Final Score
                            </p>
                            <p className="mt-1 text-2xl font-black text-emerald-400">
                                {fmt(topProfile.final_score)}
                            </p>
                        </div>
                    </div>
                    {topProfile.llm_justification && (
                        <p className="mt-4 text-sm leading-6 text-slate-200">
                            {topProfile.llm_justification}
                        </p>
                    )}
                </div>
            )}

            <div className="mt-6">
                <div className="flex items-center justify-between">
                    <h3 className="text-sm font-black uppercase tracking-[0.2em] text-slate-300">
                        Shortlist Review
                    </h3>
                    <p className="text-xs text-slate-500">Top 5 profiles by final score</p>
                </div>
                <div className="mt-4 grid gap-4">
                    {shortlist.map((profile, index) => (
                        <article
                            key={`${profile.profil_id ?? profile.name ?? "profile"}-${index}`}
                            className="rounded-2xl border border-slate-800 bg-slate-950/55 p-5"
                        >
                            <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
                                <div>
                                    <p className="text-[11px] font-black uppercase tracking-[0.2em] text-slate-500">
                                        Rank {index + 1}
                                    </p>
                                    <h4 className="mt-1 text-lg font-bold text-white">
                                        {profile.name ?? profile.profil_id ?? "Unnamed profile"}
                                    </h4>
                                    <p className="mt-1 text-xs text-slate-400">
                                        ID: {profile.profil_id ?? "--"} | Source: {profile.search_source ?? "--"}
                                    </p>
                                </div>
                                <div className="grid grid-cols-3 gap-2 text-center text-xs">
                                    <div className="rounded-xl bg-slate-900 px-3 py-2">
                                        <p className="text-slate-500">Retrieve</p>
                                        <p className="mt-1 font-black text-sky-400">{fmt(profile.retrieve_score)}</p>
                                    </div>
                                    <div className="rounded-xl bg-slate-900 px-3 py-2">
                                        <p className="text-slate-500">LLM</p>
                                        <p className="mt-1 font-black text-indigo-400">{fmt(profile.llm_score)}</p>
                                    </div>
                                    <div className="rounded-xl bg-slate-900 px-3 py-2">
                                        <p className="text-slate-500">Final</p>
                                        <p className="mt-1 font-black text-emerald-400">{fmt(profile.final_score)}</p>
                                    </div>
                                </div>
                            </div>
                            {profile.llm_justification && (
                                <p className="mt-4 text-sm leading-6 text-slate-300">
                                    {profile.llm_justification}
                                </p>
                            )}
                        </article>
                    ))}
                </div>
            </div>
        </section>
    );
}
