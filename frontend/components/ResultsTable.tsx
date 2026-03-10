"use client";

import React, { useState } from "react";
import { getExportUrl, ProfileResult } from "@/services/api";
import { ResumeView } from "./ResumeView";
import { Modal } from "./Modal";

interface Props {
    results: ProfileResult[];
    missionId: string | null;
}

export function ResultsTable({ results, missionId }: Props) {
    const [selectedProfile, setSelectedProfile] = useState<ProfileResult | null>(null);

    const fmt = (n?: number) => (n != null ? n.toFixed(3) : "—");
    if (results.length === 0) return null;

    return (
        <div className="mt-12 space-y-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 px-2">
                <div>
                    <h2 className="text-2xl font-black text-white tracking-tight">
                        Optimized Pipeline Results
                    </h2>
                    <p className="text-slate-500 text-xs mt-1 uppercase tracking-[0.2em] font-black">
                        {results.length} Experts identified via Neural Ranking
                    </p>
                </div>
                {missionId && (
                    <a
                        href={getExportUrl(missionId)}
                        className="inline-flex items-center gap-2 px-8 py-3 rounded-2xl bg-emerald-600/90 hover:bg-emerald-500 text-white text-[11px] font-black uppercase tracking-widest transition-all hover:scale-105 active:scale-95 shadow-xl shadow-emerald-500/20 glass"
                        download
                    >
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M12 12v6m0 0l-3-3m3 3l3-3M12 3v9" />
                        </svg>
                        Export Analytics
                    </a>
                )}
            </div>

            <div className="overflow-hidden rounded-[2rem] border border-slate-800/60 bg-slate-900/40 backdrop-blur-xl shadow-3xl">

                <table className="w-full text-sm text-left border-collapse">
                    <thead className="bg-slate-800/80 text-slate-400 uppercase text-[10px] font-black tracking-[0.2em]">
                        <tr>
                            <th className="px-6 py-4">#</th>
                            <th className="px-6 py-4">Consultant Name</th>
                            <th className="px-6 py-4">Search Engine</th>
                            <th className="px-6 py-4 text-right">Retrieval</th>
                            <th className="px-6 py-4 text-right">Match Quality</th>
                            <th className="px-6 py-4 text-right">Final Score</th>
                            <th className="px-6 py-4 text-center">Resume</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800">
                        {results.map((r, i) => (
                            <tr
                                key={i}
                                className="group transition-all cursor-pointer hover:bg-slate-800/40"
                                onClick={() => setSelectedProfile(r)}
                            >
                                <td className="px-6 py-5 text-slate-500 font-mono text-xs">{String(i + 1).padStart(2, '0')}</td>
                                <td className="px-6 py-5">
                                    <div className="font-bold text-slate-100 group-hover:text-emerald-400 transition-colors uppercase tracking-tight text-sm">
                                        {r.name ?? "—"}
                                    </div>
                                    <div className="text-[10px] text-slate-500 font-mono mt-0.5 truncate max-w-[150px]">ID: {r.profil_id}</div>
                                </td>
                                <td className="px-6 py-5">
                                    <span className="px-2 py-0.5 rounded-md text-[10px] font-black uppercase tracking-wider bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                                        {r.search_source ?? "—"}
                                    </span>
                                </td>
                                <td className="px-6 py-5 text-right font-mono text-slate-400 text-xs">{fmt(r.retrieve_score)}</td>
                                <td className="px-6 py-5 text-right font-mono text-slate-400 text-xs">{fmt(r.llm_score)}</td>
                                <td className="px-6 py-5 text-right font-mono font-black text-emerald-400 text-base">{fmt(r.final_score)}</td>
                                <td className="px-6 py-5 text-center">
                                    <button
                                        className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-800 text-slate-300 border border-slate-700 hover:bg-emerald-600 hover:text-white hover:border-emerald-500 transition-all text-[10px] font-black uppercase tracking-widest shadow-lg active:scale-95"
                                        onClick={(e) => {
                                            e.stopPropagation();
                                            setSelectedProfile(r);
                                        }}
                                    >
                                        <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                                        </svg>
                                        View CV
                                    </button>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            {/* Resume Modal */}
            <Modal
                isOpen={!!selectedProfile}
                onClose={() => setSelectedProfile(null)}
                title={selectedProfile ? `Professional Resume: ${selectedProfile.name}` : "Consultant Resume"}
            >
                {selectedProfile && <ResumeView data={selectedProfile} />}
            </Modal>
        </div>
    );
}
