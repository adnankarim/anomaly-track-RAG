import React from 'react';

interface ResumeProps {
    data: any;
}

export function ResumeView({ data }: ResumeProps) {
    const {
        name,
        summary_profil,
        synth_profil,
        skills,
        education,
        languages,
        experiences,
        ...rest
    } = data;

    const renderList = (val: any) => {
        if (!val) return null;
        if (Array.isArray(val)) return val.join(", ");
        return String(val);
    };

    const splitList = (val: any) => {
        if (!val) return [];
        if (Array.isArray(val)) return val;
        return String(val).split(',').map(s => s.trim());
    };

    return (
        <div className="bg-white text-slate-900 rounded-lg shadow-2xl p-8 max-w-4xl mx-auto border-t-[12px] border-emerald-600 font-sans">
            {/* Header */}
            <div className="border-b-2 border-slate-100 pb-6 mb-8 flex justify-between items-start">
                <div>
                    <h1 className="text-4xl font-extrabold tracking-tight text-slate-800 mb-2">{name || "Consultant Profile"}</h1>
                    <p className="text-emerald-600 font-semibold text-lg uppercase tracking-wider">Expert Consultant</p>
                </div>
                <div className="text-right">
                    <div className="bg-slate-50 px-4 py-2 rounded-lg border border-slate-100 italic text-slate-600 text-sm">
                        ID: {data.profil_id}
                    </div>
                </div>
            </div>

            <div className="grid grid-cols-12 gap-10">
                {/* Sidebar */}
                <div className="col-span-12 md:col-span-4 space-y-8">
                    {/* Skills */}
                    {skills && (
                        <section>
                            <h3 className="text-sm font-black text-slate-400 uppercase tracking-widest mb-4 border-b border-slate-100 pb-1">Skills</h3>
                            <div className="flex flex-wrap gap-2">
                                {splitList(skills).map((s: string, i: number) => (
                                    <span key={i} className="bg-slate-100 text-slate-700 px-2.5 py-1 rounded text-xs font-medium border border-slate-200">
                                        {s}
                                    </span>
                                ))}
                            </div>
                        </section>
                    )}

                    {/* Languages */}
                    {languages && (
                        <section>
                            <h3 className="text-sm font-black text-slate-400 uppercase tracking-widest mb-4 border-b border-slate-100 pb-1">Languages</h3>
                            <ul className="text-sm text-slate-700 space-y-1">
                                {splitList(languages).map((l: string, i: number) => (
                                    <li key={i} className="flex items-center gap-2">
                                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
                                        {l}
                                    </li>
                                ))}
                            </ul>
                        </section>
                    )}

                    {/* Education */}
                    {education && (
                        <section>
                            <h3 className="text-sm font-black text-slate-400 uppercase tracking-widest mb-4 border-b border-slate-100 pb-1">Education</h3>
                            <p className="text-sm text-slate-700 leading-relaxed font-medium">
                                {renderList(education)}
                            </p>
                        </section>
                    )}

                    {/* Meta */}
                    <section>
                        <h3 className="text-sm font-black text-slate-400 uppercase tracking-widest mb-4 border-b border-slate-100 pb-1">Other</h3>
                        <div className="space-y-3">
                            {Object.entries(rest).map(([key, value]) => {
                                const skip = ["mission", "llm_justification", "details", "combined_score", "llm_score", "retrieve_score", "ranking_retrieve", "final_score", "profil_id", "scoring_method", "search_source", "psobject"];
                                if (skip.includes(key) || !value || typeof value === "object") return null;
                                return (
                                    <div key={key} className="text-xs">
                                        <p className="text-slate-400 uppercase font-bold text-[10px] mb-0.5">{key.replace(/_/g, ' ')}</p>
                                        <p className="text-slate-700 font-medium">{String(value)}</p>
                                    </div>
                                )
                            })}
                        </div>
                    </section>
                </div>

                {/* Main Column */}
                <div className="col-span-12 md:col-span-8 space-y-10">
                    {/* Summary */}
                    {(summary_profil || synth_profil) && (
                        <section>
                            <h3 className="text-sm font-black text-emerald-600 uppercase tracking-widest mb-4 pb-1 border-b-2 border-emerald-50">Professional Summary</h3>
                            <div className="prose prose-slate prose-sm max-w-none">
                                <p className="text-slate-700 leading-relaxed">
                                    {summary_profil || synth_profil}
                                </p>
                            </div>
                        </section>
                    )}

                    {/* Experience */}
                    {experiences && (
                        <section>
                            <h3 className="text-sm font-black text-emerald-600 uppercase tracking-widest mb-4 pb-1 border-b-2 border-emerald-50">Professional Experience</h3>
                            <div className="prose prose-slate prose-sm max-w-none">
                                <p className="text-slate-700 leading-relaxed whitespace-pre-line text-sm">
                                    {experiences}
                                </p>
                            </div>
                        </section>
                    )}

                    {data.llm_justification && (
                        <section className="bg-emerald-50 p-6 rounded-xl border border-emerald-100">
                            <h3 className="text-sm font-black text-emerald-700 uppercase tracking-widest mb-3">AI Recommendation Match</h3>
                            <p className="text-emerald-900 text-sm leading-relaxed italic antialiased font-medium">
                                "{data.llm_justification}"
                            </p>
                        </section>
                    )}
                </div>
            </div>
        </div>
    );
}
