import React, { useState } from 'react';
import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { useWorkspace } from '../context/WorkspaceContext';
import { formatCompact, formatCurrency } from '../lib/format';
import { EmptyState, KpiCard, PageHeader } from '../components/Ui';

export const PredictivePage: React.FC = () => {
  const { latestRun, runAnalysis, running } = useWorkspace();
  const [horizon, setHorizon] = useState(3);
  const p = latestRun?.results?.predictive;

  if (!p?.available) {
    return (
      <div>
        <PageHeader title="Predictive Business Intelligence" subtitle="Statistical demand & revenue forecasting with holdout error metrics." />
        <EmptyState title="Forecasting unavailable" description={p?.reason || 'Upload a sales dataset with order_date & revenue.'} icon="warning" />
      </div>
    );
  }

  const combined = [
    ...(p.history || []).map((h: any) => ({ month: h.month, actual: h.revenue, forecast: null, range: null })),
    ...(p.forecast || []).map((f: any) => ({
      month: f.month,
      actual: null,
      forecast: f.revenue_forecast,
      range: [f.lower_bound, f.upper_bound],
    })),
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Predictive Business Intelligence"
        subtitle={`Method: ${p.method}`}
        actions={
          <div className="flex items-center gap-2">
            <select className="input-field w-36" value={horizon} onChange={(e) => setHorizon(Number(e.target.value))}>
              {[1, 2, 3, 6, 9, 12].map((m) => <option key={m} value={m}>{m} month{m > 1 ? 's' : ''}</option>)}
            </select>
            <button type="button" className="btn-primary whitespace-nowrap" disabled={running} onClick={() => runAnalysis({ forecast_horizon_months: horizon })}>
              Update Forecast
            </button>
          </div>
        }
      />

      <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-xs text-blue-900">
        <strong>Transparency &amp; Limitations:</strong> {p.limitation_note}
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="History Depth" value={`${p.history_months ?? (p.history?.length || 0)} mo`} />
        <KpiCard label="Trend Direction" value={p.trend_direction || 'Limited'} badge={p.trend_pct != null ? `${p.trend_pct >= 0 ? '+' : ''}${p.trend_pct}%` : undefined} tone={p.trend_pct > 0 ? 'positive' : p.trend_pct < 0 ? 'negative' : 'default'} />
        <KpiCard label={`Projected (${p.horizon_months}m)`} value={p.total_forecast_revenue ? formatCompact(p.total_forecast_revenue) : 'N/A'} sub={p.total_forecast_revenue ? formatCurrency(p.total_forecast_revenue) : 'Insufficient data'} />
        <KpiCard
          label="Holdout MAPE"
          value={p.metrics ? `${p.metrics.mape_pct}%` : 'N/A'}
          sub={p.metrics ? `MAE ${formatCompact(p.metrics.mae)} · ${p.metrics.holdout_months}m test split` : 'Requires 8+ months'}
        />
      </div>

      <div className="card p-5">
        <h3 className="mb-4 text-sm font-semibold text-slate-900">Historical Actuals vs. Forecasted Revenue (with uncertainty band)</h3>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={combined}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="month" tick={{ fontSize: 10 }} />
              <YAxis tickFormatter={(v) => formatCompact(v)} tick={{ fontSize: 11 }} width={70} />
              <Tooltip formatter={(v: any) => Array.isArray(v) ? `${formatCurrency(v[0])} – ${formatCurrency(v[1])}` : formatCurrency(v)} />
              <Legend />
              <Area isAnimationActive={false} type="monotone" dataKey="range" name="80% Uncertainty Band" stroke="none" fill="#bfdbfe" fillOpacity={0.6} />
              <Line isAnimationActive={false} type="monotone" dataKey="actual" name="Actual Revenue" stroke="#0f172a" strokeWidth={2.5} dot={{ r: 3 }} connectNulls={false} />
              <Line isAnimationActive={false} type="monotone" dataKey="forecast" name="Forecast" stroke="#2563eb" strokeDasharray="5 5" strokeWidth={2.5} dot={{ r: 4 }} connectNulls={false} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        {p.seasonality?.length > 0 && (
          <div className="card p-5">
            <h3 className="mb-3 text-sm font-semibold text-slate-900">Seasonality Index (1.0 = average month)</h3>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={p.seasonality}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar isAnimationActive={false} dataKey="index" fill="#0d9488" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        <div className="card overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-slate-900">Product Momentum (Early vs Recent Half)</div>
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr><th className="px-4 py-2.5">Product</th><th className="px-4 py-2.5">Change %</th><th className="px-4 py-2.5">Status</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {(p.product_trends || []).map((pt: any) => (
                  <tr key={pt.product_name}>
                    <td className="px-4 py-2.5 font-medium text-slate-900">{pt.product_name}</td>
                    <td className={`px-4 py-2.5 font-semibold ${pt.change_pct < 0 ? 'text-rose-700' : 'text-emerald-700'}`}>{pt.change_pct > 0 ? '+' : ''}{pt.change_pct}%</td>
                    <td className="px-4 py-2.5 text-xs">{pt.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {p.forecast?.length > 0 && (
        <div className="card overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-slate-900">Forecast Schedule (Revenue &amp; Unit Demand)</div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr><th className="px-4 py-3">Month</th><th className="px-4 py-3">Forecast Revenue</th><th className="px-4 py-3">Lower Bound</th><th className="px-4 py-3">Upper Bound</th><th className="px-4 py-3">Forecast Units</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {p.forecast.map((fc: any) => (
                  <tr key={fc.month}>
                    <td className="px-4 py-3 font-semibold text-slate-900">{fc.month}</td>
                    <td className="px-4 py-3 font-semibold text-blue-700">{formatCurrency(fc.revenue_forecast)}</td>
                    <td className="px-4 py-3 text-slate-600">{formatCurrency(fc.lower_bound)}</td>
                    <td className="px-4 py-3 text-slate-600">{formatCurrency(fc.upper_bound)}</td>
                    <td className="px-4 py-3">{fc.units_forecast} units</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
