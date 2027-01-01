import React, { useState } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { useWorkspace } from '../context/WorkspaceContext';
import { api } from '../lib/api';
import { extractErrorMessage, formatCompact, formatCurrency, formatPct } from '../lib/format';
import { EmptyState, KpiCard, PageHeader } from '../components/Ui';

export const FinancialPage: React.FC = () => {
  const { activeBusiness, latestRun, notify } = useWorkspace();
  const f = latestRun?.results?.financial;

  const [pricePct, setPricePct] = useState(0);
  const [costPct, setCostPct] = useState(0);
  const [mktPct, setMktPct] = useState(0);
  const [volPct, setVolPct] = useState(0);
  const [opexPct, setOpexPct] = useState(0);
  const [scenario, setScenario] = useState<any | null>(null);
  const [simBusy, setSimBusy] = useState(false);

  if (!f?.available) {
    return (
      <div>
        <PageHeader title="Financial Intelligence" subtitle="Gross/net profitability, break-even analysis, and what-if scenario modeling." />
        <EmptyState title="Financial analysis unavailable" description={f?.reason || 'Upload sales transactions CSV first.'} icon="warning" />
      </div>
    );
  }

  const runScenario = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeBusiness) return;
    setSimBusy(true);
    try {
      const res = await api.post('/api/analysis/financial/scenario', {
        business_id: activeBusiness.id,
        selling_price_change_pct: pricePct,
        unit_cost_change_pct: costPct,
        marketing_budget_change_pct: mktPct,
        volume_change_pct: volPct,
        opex_change_pct: opexPct,
      });
      setScenario(res.data);
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setSimBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Financial Intelligence" subtitle={f.disclaimer} />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Total Revenue" value={formatCompact(f.total_revenue)} sub={formatCurrency(f.total_revenue)} />
        <KpiCard label="Gross Profit" value={formatCompact(f.gross_profit)} sub={`Margin: ${formatPct(f.gross_margin_pct)}`} tone={f.gross_margin_pct >= 30 ? 'positive' : 'warning'} />
        <KpiCard label="Net Profit Est." value={formatCompact(f.net_profit)} sub={`Margin: ${formatPct(f.net_margin_pct)}`} tone={(f.net_profit ?? 0) >= 0 ? 'positive' : 'negative'} />
        <KpiCard label="Break-Even Revenue" value={formatCompact(f.break_even_revenue)} sub={f.break_even_units ? `${f.break_even_units.toLocaleString('en-IN')} units` : 'Needs COGS & OpEx'} />
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="card p-5 xl:col-span-2">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Monthly Revenue, Gross Profit &amp; Net Profit</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={f.monthly_pnl || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 10 }} />
                <YAxis tickFormatter={(v) => formatCompact(v)} tick={{ fontSize: 11 }} width={70} />
                <Tooltip formatter={(v: number) => formatCurrency(v)} />
                <Legend />
                <Line isAnimationActive={false} type="monotone" dataKey="revenue" name="Revenue" stroke="#0f172a" strokeWidth={2} />
                <Line isAnimationActive={false} type="monotone" dataKey="gross_profit" name="Gross Profit" stroke="#2563eb" strokeWidth={2} />
                <Line isAnimationActive={false} type="monotone" dataKey="net_profit" name="Net Profit" stroke="#10b981" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Operating Expenses Breakdown</h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={f.opex_breakdown || []} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tickFormatter={(v) => formatCompact(v)} tick={{ fontSize: 10 }} />
                <YAxis type="category" dataKey="category" width={115} tick={{ fontSize: 10 }} />
                <Tooltip formatter={(v: number) => formatCurrency(v)} />
                <Bar isAnimationActive={false} dataKey="amount" fill="#0f172a" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 text-xs text-slate-500">
            Total OpEx: <strong>{formatCurrency(f.total_opex)}</strong> · Marketing: <strong>{formatCurrency(f.marketing_spend)}</strong>
          </div>
        </div>
      </div>

      {/* Scenario Simulator */}
      <div className="card p-5">
        <h3 className="mb-1 text-base font-semibold text-slate-900">Interactive What-If Scenario Simulator</h3>
        <p className="mb-4 text-xs text-slate-500">Adjust assumptions to see linear sensitivity impact on projected revenue and profitability.</p>

        <form onSubmit={runScenario} className="grid grid-cols-1 gap-4 md:grid-cols-5">
          {[
            ['Selling Price %', pricePct, setPricePct],
            ['Unit Cost %', costPct, setCostPct],
            ['Sales Volume %', volPct, setVolPct],
            ['Marketing Budget %', mktPct, setMktPct],
            ['Operating Exp %', opexPct, setOpexPct],
          ].map(([label, val, setter]) => (
            <div key={label as string}>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{label as string}: {val as number > 0 ? '+' : ''}{val as number}%</label>
              <input
                type="range"
                min={-30}
                max={30}
                step={1}
                value={val as number}
                onChange={(e) => (setter as (n: number) => void)(Number(e.target.value))}
                className="w-full accent-blue-600"
              />
            </div>
          ))}
          <div className="md:col-span-5 flex items-center gap-3">
            <button type="submit" disabled={simBusy} className="btn-brand">
              {simBusy ? 'Simulating...' : 'Simulate Scenario'}
            </button>
            <button type="button" className="btn-secondary" onClick={() => { setPricePct(0); setCostPct(0); setVolPct(0); setMktPct(0); setOpexPct(0); setScenario(null); }}>
              Reset Assumptions
            </button>
          </div>
        </form>

        {scenario && (
          <div className="mt-5 grid grid-cols-1 gap-4 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:grid-cols-3">
            <div>
              <div className="text-xs font-semibold uppercase text-slate-500">Projected Revenue</div>
              <div className="mt-1 text-xl font-bold text-slate-900">{formatCompact(scenario.projected.revenue)}</div>
              <div className={`text-xs font-semibold ${scenario.delta.revenue >= 0 ? 'text-emerald-700' : 'text-rose-700'}`}>
                Delta: {scenario.delta.revenue >= 0 ? '+' : ''}{formatCompact(scenario.delta.revenue)}
              </div>
            </div>
            <div>
              <div className="text-xs font-semibold uppercase text-slate-500">Projected Gross Profit</div>
              <div className="mt-1 text-xl font-bold text-slate-900">{formatCompact(scenario.projected.gross_profit)}</div>
              <div className="text-xs text-slate-600">Margin: {scenario.projected.gross_margin_pct}%</div>
            </div>
            <div>
              <div className="text-xs font-semibold uppercase text-slate-500">Projected Net Profit</div>
              <div className="mt-1 text-xl font-bold text-slate-900">{formatCompact(scenario.projected.net_profit)}</div>
              <div className={`text-xs font-semibold ${scenario.delta.net_profit >= 0 ? 'text-emerald-700' : 'text-rose-700'}`}>
                Delta: {scenario.delta.net_profit >= 0 ? '+' : ''}{formatCompact(scenario.delta.net_profit)} ({scenario.projected.net_margin_pct}% margin)
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Traceable Break-Even Formula Breakdown */}
      <div className="card grid grid-cols-2 gap-4 p-5 text-xs sm:grid-cols-5">
        <div><span className="text-slate-500">Avg. Unit Price</span><div className="mt-1 text-base font-bold text-slate-900">{formatCurrency(f.avg_unit_price)}</div></div>
        <div><span className="text-slate-500">Avg. Unit Cost</span><div className="mt-1 text-base font-bold text-slate-900">{formatCurrency(f.avg_unit_cost)}</div></div>
        <div><span className="text-slate-500">Contribution / Unit</span><div className="mt-1 text-base font-bold text-emerald-700">{formatCurrency(f.contribution_per_unit)}</div></div>
        <div><span className="text-slate-500">Total Fixed Costs</span><div className="mt-1 text-base font-bold text-slate-900">{formatCompact(f.total_fixed_costs)}</div></div>
        <div><span className="text-slate-500">Total Units Sold</span><div className="mt-1 text-base font-bold text-slate-900">{Number(f.total_units || 0).toLocaleString('en-IN')}</div></div>
      </div>

      {/* Product Profitability */}
      <div className="card overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-slate-900">Product Profitability Matrix</div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr><th className="px-4 py-3">Product</th><th className="px-4 py-3">Category</th><th className="px-4 py-3">Units</th><th className="px-4 py-3">Revenue</th><th className="px-4 py-3">Gross Profit</th><th className="px-4 py-3">Margin %</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {(f.product_profitability || []).map((p: any) => (
                <tr key={p.product_name}>
                  <td className="px-4 py-3 font-medium text-slate-900">{p.product_name}</td>
                  <td className="px-4 py-3">{p.category}</td>
                  <td className="px-4 py-3">{p.units}</td>
                  <td className="px-4 py-3">{formatCurrency(p.revenue)}</td>
                  <td className="px-4 py-3">{formatCurrency(p.gross_profit)}</td>
                  <td className="px-4 py-3 font-semibold">{p.gross_margin_pct != null ? `${p.gross_margin_pct}%` : 'N/A'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
