import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { AlertTriangle, Play, Sparkles, FileText } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { api } from '../lib/api';
import { formatCompact, formatCurrency, formatNum, formatPct } from '../lib/format';
import { EmptyState, KpiCard, PageHeader, PriorityBadge, StageProgress } from '../components/Ui';

const PIE_COLORS = ['#0f172a', '#2563eb', '#0d9488', '#d97706', '#64748b'];

export const DashboardPage: React.FC = () => {
  const { activeBusiness, latestRun, running, loadDemoWorkspace, runAnalysis, notify } = useWorkspace();
  const [history, setHistory] = useState<any[]>([]);
  const [inspectedRun, setInspectedRun] = useState<any | null>(null);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [productFilter, setProductFilter] = useState('');
  const [segmentFilter, setSegmentFilter] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  useEffect(() => {
    if (!activeBusiness) return;
    api.get(`/api/analysis/history?business_id=${activeBusiness.id}`).then((r) => setHistory(r.data.runs || [])).catch(() => {});
  }, [activeBusiness, latestRun?.id]);

  if (!activeBusiness) {
    return (
      <div>
        <PageHeader title="Executive Overview" subtitle="Start by loading the Nexora Electronics demo workspace or creating your own business." />
        <EmptyState
          title="No business workspace loaded yet"
          description="Click below to load 18 months of internally consistent Nexora Electronics demonstration datasets and run a complete multi-module analysis automatically."
          action={
            <div className="flex flex-wrap justify-center gap-3">
              <button type="button" className="btn-brand" onClick={() => loadDemoWorkspace(true)} disabled={running}>
                <Sparkles className="h-4 w-4" />
                {running ? 'Running Full Demo Analysis...' : 'Load Demo & Run Full Analysis'}
              </button>
              <Link to="/businesses" className="btn-secondary">Create Custom Business</Link>
            </div>
          }
        />
      </div>
    );
  }

  const results = latestRun?.results || {};
  const overview = results.overview || {};
  const filterOpts = results.filter_options || { categories: [], segments: [] };
  const alerts = results.alerts || [];

  const handleApplyFilters = () => {
    setInspectedRun(null);
    runAnalysis({
      category: categoryFilter || undefined,
      product: productFilter || undefined,
      segment: segmentFilter || undefined,
      date_from: dateFrom || undefined,
      date_to: dateTo || undefined,
    });
  };

  const handleLoadPastRun = async (runId: number) => {
    try {
      const r = await api.get(`/api/analysis/status/${runId}`);
      setInspectedRun(r.data);
      notify(`Viewing Run #${runId}`);
    } catch {
      notify('Could not load historical run.');
    }
  };

  const activeRun = inspectedRun || latestRun;
  const activeResults = activeRun?.results || {};
  const activeOverview = activeResults.overview || {};
  const activeAlerts = activeResults.alerts || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive Overview"
        subtitle={`${activeBusiness.name} · ${overview.date_range || 'Awaiting analysis run'}`}
        actions={
          <>
            {latestRun && (
              <Link to="/reports" className="btn-secondary">
                <FileText className="h-4 w-4" />
                View Report
              </Link>
            )}
            <button type="button" className="btn-brand" onClick={handleApplyFilters} disabled={running}>
              <Play className="h-4 w-4" />
              {running ? 'Running...' : 'Run Complete Analysis'}
            </button>
          </>
        }
      />

      {latestRun?.stages?.length ? <StageProgress stages={latestRun.stages} progressPct={latestRun.progress_pct} /> : null}

      {!latestRun ? (
        <EmptyState
          title="Datasets ready — run your first analysis"
          description="Trigger the automated 7-stage pipeline to compute KPIs, NLP sentiment, competitor positioning, forecasts, marketing ROAS, financials, and prioritized recommendations."
          action={
            <button type="button" className="btn-brand" onClick={() => runAnalysis()} disabled={running}>
              <Play className="h-4 w-4" />
              Run Complete Analysis
            </button>
          }
        />
      ) : (
        <>
          {/* Filter Bar */}
          <div className="card flex flex-wrap items-end gap-3 p-4">
            <div className="min-w-[150px] flex-1">
              <label className="mb-1 block text-[11px] font-semibold uppercase text-slate-500">Category</label>
              <select className="input-field" value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
                <option value="">All Categories</option>
                {(filterOpts.categories || []).map((c: string) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="min-w-[140px] flex-1">
              <label className="mb-1 block text-[11px] font-semibold uppercase text-slate-500">Product</label>
              <select className="input-field" value={productFilter} onChange={(e) => setProductFilter(e.target.value)}>
                <option value="">All Products</option>
                {(filterOpts.products || []).map((p: string) => <option key={p} value={p}>{p}</option>)}
              </select>
            </div>
            <div className="min-w-[140px] flex-1">
              <label className="mb-1 block text-[11px] font-semibold uppercase text-slate-500">Segment</label>
              <select className="input-field" value={segmentFilter} onChange={(e) => setSegmentFilter(e.target.value)}>
                <option value="">All Segments</option>
                {(filterOpts.segments || []).map((s: string) => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div className="min-w-[140px]">
              <label className="mb-1 block text-[11px] font-semibold uppercase text-slate-500">From</label>
              <input type="date" className="input-field" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
            </div>
            <div className="min-w-[140px]">
              <label className="mb-1 block text-[11px] font-semibold uppercase text-slate-500">To</label>
              <input type="date" className="input-field" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
            </div>
            <button type="button" className="btn-primary" onClick={handleApplyFilters} disabled={running}>
              Apply &amp; Re-run
            </button>
          </div>

          {/* KPI Grid */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <KpiCard
              label="Total Revenue"
              value={formatCompact(activeOverview.total_revenue)}
              sub={formatCurrency(activeOverview.total_revenue)}
              badge={activeOverview.sales_growth_mom_pct != null ? `${activeOverview.sales_growth_mom_pct >= 0 ? '+' : ''}${activeOverview.sales_growth_mom_pct}% MoM` : undefined}
              tone={activeOverview.sales_growth_mom_pct >= 0 ? 'positive' : 'negative'}
            />
            <KpiCard label="Total Orders" value={formatNum(activeOverview.total_orders)} sub={`${formatNum(activeOverview.customer_count)} unique customers`} />
            <KpiCard label="Avg. Order Value" value={formatCurrency(activeOverview.aov)} sub={`Run #${activeRun?.id}`} />
            <KpiCard label="Gross Profit" value={formatCompact(activeOverview.gross_profit)} sub={`Margin: ${formatPct(activeOverview.gross_margin_pct)}`} tone={activeOverview.gross_margin_pct >= 30 ? 'positive' : 'warning'} />
            <KpiCard
              label="Satisfaction"
              value={activeOverview.satisfaction_index != null ? `${activeOverview.satisfaction_index}%` : 'N/A'}
              sub={activeOverview.avg_rating != null ? `Avg: ${activeOverview.avg_rating}/5` : 'No reviews'}
              tone={activeOverview.satisfaction_index >= 70 ? 'positive' : 'warning'}
            />
          </div>

          {/* Charts Row */}
          <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
            <div className="card p-5 xl:col-span-2">
              <h3 className="mb-4 text-sm font-semibold text-slate-900">Monthly Revenue Trend</h3>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={overview.revenue_trend || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                    <YAxis tickFormatter={(v) => formatCompact(v)} tick={{ fontSize: 11 }} width={68} />
                    <Tooltip formatter={(v: number) => formatCurrency(v)} />
                    <Area isAnimationActive={false} type="monotone" dataKey="revenue" stroke="#2563eb" fill="#dbeafe" strokeWidth={2} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card p-5">
              <h3 className="mb-4 text-sm font-semibold text-slate-900">Category Revenue Share</h3>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie isAnimationActive={false} data={overview.top_categories || []} dataKey="revenue" nameKey="category" innerRadius={48} outerRadius={80} paddingAngle={2}>
                      {(overview.top_categories || []).map((_: unknown, i: number) => (
                        <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(v: number) => formatCurrency(v)} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 space-y-1 text-xs">
                {(overview.top_categories || []).map((c: any, i: number) => (
                  <div key={c.category} className="flex items-center justify-between">
                    <span className="flex items-center gap-2 text-slate-600">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ background: PIE_COLORS[i % PIE_COLORS.length] }} />
                      {c.category}
                    </span>
                    <span className="font-semibold text-slate-900">{c.share_pct}%</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Top Products + Alerts */}
          <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
            <div className="card p-5">
              <h3 className="mb-4 text-sm font-semibold text-slate-900">Top-Performing Products</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={(overview.top_products || []).slice(0, 6)} layout="vertical" margin={{ left: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" tickFormatter={(v) => formatCompact(v)} tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="product_name" width={140} tick={{ fontSize: 10 }} />
                    <Tooltip formatter={(v: number) => formatCurrency(v)} />
                    <Bar isAnimationActive={false} dataKey="revenue" fill="#0f172a" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card p-5">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                  <AlertTriangle className="h-4 w-4 text-amber-600" />
                  Key Business Alerts
                </h3>
                <Link to="/decisions" className="text-xs font-semibold text-blue-600 hover:underline">View all →</Link>
              </div>
              {activeAlerts.length === 0 ? (
                <p className="text-sm text-slate-500">No critical or high alerts in current analysis.</p>
              ) : (
                <div className="space-y-3">
                  {activeAlerts.map((a: any, idx: number) => (
                    <div key={idx} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-slate-900">{a.title}</span>
                        <PriorityBadge priority={a.priority} />
                      </div>
                      <div className="mt-1 text-xs text-slate-500">Module: {a.module}</div>
                    </div>
                  ))}
                </div>
              )}

              <h4 className="mb-2 mt-5 text-xs font-semibold uppercase tracking-wide text-slate-500">Recent Analysis Runs (click to inspect)</h4>
              <div className="space-y-1.5 text-xs">
                {history.slice(0, 5).map((h) => (
                  <button
                    key={h.id}
                    type="button"
                    onClick={() => handleLoadPastRun(h.id)}
                    className={`flex w-full items-center justify-between rounded-md px-3 py-1.5 text-left transition ${activeRun?.id === h.id ? 'bg-blue-50 text-blue-700 font-semibold' : 'bg-slate-50 hover:bg-slate-100'}`}
                  >
                    <span>Run #{h.id} · {h.summary?.datasets_used ?? 0} datasets</span>
                    <span>{formatCompact(h.summary?.total_revenue)}</span>
                  </button>
                ))}
              </div>
              {inspectedRun && (
                <button type="button" className="mt-2 text-xs font-semibold text-blue-600 hover:underline" onClick={() => setInspectedRun(null)}>
                  ← Return to latest run
                </button>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
