import React from 'react';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Legend,
} from 'recharts';
import { useWorkspace } from '../context/WorkspaceContext';
import { EmptyState, KpiCard, PageHeader } from '../components/Ui';

const SENT_COLORS = { Positive: '#10b981', Neutral: '#94a3b8', Negative: '#e11d48' };

export const ConsumerPage: React.FC = () => {
  const { latestRun } = useWorkspace();
  const c = latestRun?.results?.consumer;

  if (!c?.available) {
    return (
      <div>
        <PageHeader title="Consumer Intelligence" subtitle="Customer sentiment, keywords, recurring complaints, and product-level satisfaction." />
        <EmptyState title="Consumer analysis unavailable" description={c?.reason || 'Upload a customer reviews CSV and run Complete Analysis.'} icon="warning" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Consumer Intelligence"
        subtitle={`Model used: ${c.model_used}`}
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Reviews Analyzed" value={String(c.total_reviews)} />
        <KpiCard label="Satisfaction Index" value={`${c.satisfaction_index}%`} tone={c.satisfaction_index >= 70 ? 'positive' : 'warning'} />
        <KpiCard label="Average Star Rating" value={c.avg_rating != null ? `${c.avg_rating} / 5` : 'N/A'} />
        <KpiCard label="Avg. Sentiment Score" value={String(c.avg_sentiment_score)} sub="Range: -1.0 to +1.0" />
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Sentiment Distribution</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie isAnimationActive={false} data={c.distribution} dataKey="count" nameKey="sentiment" innerRadius={48} outerRadius={82}>
                  {c.distribution.map((d: any) => (
                    <Cell key={d.sentiment} fill={SENT_COLORS[d.sentiment as keyof typeof SENT_COLORS]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 space-y-1 text-xs">
            {c.distribution.map((d: any) => (
              <div key={d.sentiment} className="flex justify-between">
                <span>{d.sentiment}</span>
                <strong>{d.count} ({d.pct}%)</strong>
              </div>
            ))}
          </div>
        </div>

        <div className="card p-5 xl:col-span-2">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Sentiment Over Time</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={c.trend || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar isAnimationActive={false} dataKey="Positive" stackId="a" fill="#10b981" />
                <Bar isAnimationActive={false} dataKey="Neutral" stackId="a" fill="#94a3b8" />
                <Bar isAnimationActive={false} dataKey="Negative" stackId="a" fill="#e11d48" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Common Complaints</h3>
          <div className="space-y-2">
            {(c.common_complaints || []).map((t: any) => (
              <div key={t.topic} className="flex items-center justify-between rounded-lg bg-rose-50 px-3 py-2 text-sm">
                <span className="font-medium text-rose-900">{t.topic}</span>
                <span className="font-bold text-rose-700">{t.mentions} mentions</span>
              </div>
            ))}
          </div>
          <h4 className="mb-2 mt-5 text-xs font-semibold uppercase text-slate-500">Top Keywords</h4>
          <div className="flex flex-wrap gap-1.5">
            {(c.keywords || []).map((k: any) => (
              <span key={k.keyword} className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700">
                {k.keyword} ({k.count})
              </span>
            ))}
          </div>
        </div>

        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Positive Attributes</h3>
          <div className="space-y-2">
            {(c.positive_attributes || []).map((t: any) => (
              <div key={t.topic} className="flex items-center justify-between rounded-lg bg-emerald-50 px-3 py-2 text-sm">
                <span className="font-medium text-emerald-900">{t.topic}</span>
                <span className="font-bold text-emerald-700">{t.mentions} mentions</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-slate-900">Product-Level Sentiment Comparison</div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Product</th>
                <th className="px-4 py-3">Reviews</th>
                <th className="px-4 py-3">Positive %</th>
                <th className="px-4 py-3">Negative %</th>
                <th className="px-4 py-3">Avg. Rating</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {(c.by_product || []).map((p: any) => (
                <tr key={p.product_name}>
                  <td className="px-4 py-3 font-medium text-slate-900">{p.product_name}</td>
                  <td className="px-4 py-3">{p.total_reviews}</td>
                  <td className="px-4 py-3 font-semibold text-emerald-700">{p.positive_pct}%</td>
                  <td className="px-4 py-3 font-semibold text-rose-700">{p.negative_pct}%</td>
                  <td className="px-4 py-3">{p.avg_rating ?? 'N/A'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Real Evidence Review Snippets */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-rose-800">Sample Negative Feedback (Evidence)</h3>
          <div className="space-y-2.5 text-xs">
            {(c.sample_negative || []).map((r: any, i: number) => (
              <div key={i} className="rounded-lg border border-rose-100 bg-rose-50/70 p-3">
                {r.product_name && <div className="mb-1 font-semibold text-rose-900">{r.product_name} (score: {r.sentiment_score})</div>}
                <p className="text-slate-700">“{r.review_text}”</p>
              </div>
            ))}
          </div>
        </div>
        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-emerald-800">Sample Positive Feedback (Evidence)</h3>
          <div className="space-y-2.5 text-xs">
            {(c.sample_positive || []).map((r: any, i: number) => (
              <div key={i} className="rounded-lg border border-emerald-100 bg-emerald-50/70 p-3">
                {r.product_name && <div className="mb-1 font-semibold text-emerald-900">{r.product_name} (score: {r.sentiment_score})</div>}
                <p className="text-slate-700">“{r.review_text}”</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
