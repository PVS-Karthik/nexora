import React, { useState } from 'react';
import { useWorkspace } from '../context/WorkspaceContext';
import { EmptyState, PageHeader, PriorityBadge } from '../components/Ui';

export const DecisionPage: React.FC = () => {
  const { latestRun } = useWorkspace();
  const recs = latestRun?.recommendations || [];
  const [filter, setFilter] = useState('All');

  if (!latestRun) {
    return (
      <div>
        <PageHeader title="AI Decision Intelligence" subtitle="Evidence-grounded recommendations synthesized across all modules." />
        <EmptyState title="No recommendations yet" description="Run a Complete Analysis to generate prioritized, traceable business actions." />
      </div>
    );
  }

  const visible = filter === 'All' ? recs : recs.filter((r: any) => r.priority === filter);

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Decision Intelligence"
        subtitle="Transparent, evidence-grounded recommendations — zero invented numbers."
        actions={
          <div className="flex flex-wrap gap-1.5">
            {['All', 'Critical', 'High', 'Medium', 'Low'].map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setFilter(p)}
                className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                  filter === p ? 'bg-slate-900 text-white' : 'border border-slate-300 bg-white text-slate-600 hover:bg-slate-50'
                }`}
              >
                {p}
              </button>
            ))}
          </div>
        }
      />

      <div className="space-y-4">
        {visible.map((r: any, idx: number) => (
          <div key={r.id ?? idx} className="card p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <PriorityBadge priority={r.priority} />
                <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600">{r.module}</span>
              </div>
              <span className="text-xs text-slate-400">Source: {r.source_dataset}</span>
            </div>

            <h3 className="mt-3 text-lg font-bold text-slate-900">{r.title}</h3>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-700">{r.explanation}</p>

            {r.supporting_metrics && Object.keys(r.supporting_metrics).length > 0 && (
              <div className="mt-3 flex flex-wrap gap-2">
                {Object.entries(r.supporting_metrics).map(([k, v]) => (
                  <span key={k} className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-700">
                    <strong>{k.replace(/_/g, ' ')}:</strong> {String(v)}
                  </span>
                ))}
              </div>
            )}

            <div className="mt-4 grid grid-cols-1 gap-3 border-t border-slate-100 pt-3 text-sm sm:grid-cols-2">
              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Suggested Action</div>
                <div className="mt-0.5 text-slate-800">{r.suggested_action}</div>
              </div>
              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Expected Business Implication</div>
                <div className="mt-0.5 text-slate-800">{r.expected_implication}</div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
