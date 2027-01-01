import React from 'react';
import { AlertTriangle, Inbox } from 'lucide-react';

export const KpiCard: React.FC<{
  label: string;
  value: string;
  sub?: string;
  badge?: string;
  tone?: 'default' | 'positive' | 'negative' | 'warning';
}> = ({ label, value, sub, badge, tone = 'default' }) => {
  const badgeCls =
    tone === 'positive'
      ? 'bg-emerald-50 text-emerald-700'
      : tone === 'negative'
      ? 'bg-rose-50 text-rose-700'
      : tone === 'warning'
      ? 'bg-amber-50 text-amber-700'
      : 'bg-slate-100 text-slate-700';

  return (
    <div className="card p-4">
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</span>
        {badge && <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${badgeCls}`}>{badge}</span>}
      </div>
      <div className="mt-2 text-2xl font-bold tracking-tight text-slate-900">{value}</div>
      {sub && <div className="mt-1 text-xs text-slate-500">{sub}</div>}
    </div>
  );
};

export const PageHeader: React.FC<{
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}> = ({ title, subtitle, actions }) => (
  <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
    <div>
      <h1 className="text-2xl font-bold tracking-tight text-slate-900">{title}</h1>
      {subtitle && <p className="mt-1 text-sm text-slate-500">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description: string;
  action?: React.ReactNode;
  icon?: 'inbox' | 'warning';
}> = ({ title, description, action, icon = 'inbox' }) => (
  <div className="card flex flex-col items-center justify-center px-6 py-12 text-center">
    <div className="mb-3 rounded-full bg-slate-100 p-3 text-slate-500">
      {icon === 'warning' ? <AlertTriangle className="h-6 w-6 text-amber-600" /> : <Inbox className="h-6 w-6" />}
    </div>
    <h3 className="text-base font-semibold text-slate-900">{title}</h3>
    <p className="mt-1 max-w-md text-sm text-slate-500">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const PriorityBadge: React.FC<{ priority: string }> = ({ priority }) => {
  const cls =
    priority === 'Critical'
      ? 'bg-rose-100 text-rose-800 border-rose-200'
      : priority === 'High'
      ? 'bg-amber-100 text-amber-800 border-amber-200'
      : priority === 'Medium'
      ? 'bg-blue-100 text-blue-800 border-blue-200'
      : 'bg-slate-100 text-slate-700 border-slate-200';
  return <span className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}>{priority}</span>;
};

export const StageProgress: React.FC<{ stages: { name: string; status: string }[]; progressPct: number }> = ({ stages, progressPct }) => (
  <div className="card p-4">
    <div className="mb-2 flex items-center justify-between text-xs font-semibold text-slate-600">
      <span>Analysis Pipeline Progress</span>
      <span>{progressPct}%</span>
    </div>
    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
      <div className="h-full rounded-full bg-blue-600 transition-all" style={{ width: `${progressPct}%` }} />
    </div>
    <div className="mt-3 flex flex-wrap gap-2">
      {stages.map((s) => (
        <span
          key={s.name}
          className={`rounded-md px-2 py-1 text-[11px] font-medium ${
            s.status === 'done'
              ? 'bg-emerald-50 text-emerald-700'
              : 'bg-slate-100 text-slate-500'
          }`}
        >
          {s.status === 'done' ? '✓ ' : ''}
          {s.name}
        </span>
      ))}
    </div>
  </div>
);
