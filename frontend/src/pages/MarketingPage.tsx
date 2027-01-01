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
import { formatCompact, formatCurrency, formatNum, formatPct } from '../lib/format';
import { EmptyState, KpiCard, PageHeader } from '../components/Ui';

export const MarketingPage: React.FC = () => {
  const { latestRun } = useWorkspace();
  const m = latestRun?.results?.marketing;
  const [channelFilter, setChannelFilter] = useState('');
  const [searchQ, setSearchQ] = useState('');

  if (!m?.available) {
    return (
      <div>
        <PageHeader title="Marketing Intelligence" subtitle="Spend, CTR, CVR, CPC, CPA, and ROAS campaign analytics." />
        <EmptyState title="Marketing data unavailable" description={m?.reason || 'Upload a marketing campaigns CSV and run analysis.'} icon="warning" />
      </div>
    );
  }

  const ov = m.overview;
  const matchCamp = (c: any) =>
    (!channelFilter || c.channel === channelFilter) &&
    (!searchQ.trim() || c.campaign_name.toLowerCase().includes(searchQ.trim().toLowerCase()));
  const filteredTop = (m.top_campaigns || []).filter(matchCamp);
  const filteredBottom = (m.bottom_campaigns || []).filter(matchCamp);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Marketing Intelligence"
        subtitle={m.has_revenue_attribution ? 'Actual attributed revenue metrics calculated from uploaded/sample campaigns.' : 'Attribution revenue not present — ROAS disabled honestly.'}
        actions={
          <div className="flex flex-wrap gap-2">
            <input className="input-field w-44" placeholder="Search campaign..." value={searchQ} onChange={(e) => setSearchQ(e.target.value)} />
            <select className="input-field w-44" value={channelFilter} onChange={(e) => setChannelFilter(e.target.value)}>
              <option value="">All Channels</option>
              {(m.by_channel || []).map((c: any) => <option key={c.channel} value={c.channel}>{c.channel}</option>)}
            </select>
          </div>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Total Ad Spend" value={formatCompact(ov.spend)} sub={formatCurrency(ov.spend)} />
        <KpiCard label="Conversions" value={formatNum(ov.conversions)} sub={`${formatNum(ov.clicks)} clicks · CTR ${formatPct(ov.ctr_pct)}`} />
        <KpiCard label="Blended CPA" value={ov.cpa != null ? formatCurrency(ov.cpa) : 'N/A'} sub={`CPC: ${ov.cpc != null ? formatCurrency(ov.cpc) : 'N/A'} · CVR ${formatPct(ov.cvr_pct)}`} />
        <KpiCard label="Blended ROAS" value={ov.roas != null ? `${ov.roas}x` : 'N/A'} sub={ov.attributed_revenue ? formatCompact(ov.attributed_revenue) : 'No revenue column'} tone={ov.roas >= 3 ? 'positive' : ov.roas < 1.5 ? 'negative' : 'warning'} />
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Channel Spend vs Attributed Revenue</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={m.by_channel || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="channel" tick={{ fontSize: 10 }} />
                <YAxis tickFormatter={(v) => formatCompact(v)} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v: number) => formatCurrency(v)} />
                <Legend />
                <Bar isAnimationActive={false} dataKey="spend" name="Spend" fill="#64748b" radius={[4, 4, 0, 0]} />
                {m.has_revenue_attribution && <Bar isAnimationActive={false} dataKey="attributed_revenue" name="Attributed Revenue" fill="#2563eb" radius={[4, 4, 0, 0]} />}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Monthly Spend &amp; Conversions Trend</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={m.trend || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 10 }} />
                <YAxis yAxisId="left" tickFormatter={(v) => formatCompact(v)} tick={{ fontSize: 11 }} />
                <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line isAnimationActive={false} yAxisId="left" type="monotone" dataKey="spend" name="Spend (INR)" stroke="#0f172a" strokeWidth={2} />
                <Line isAnimationActive={false} yAxisId="right" type="monotone" dataKey="conversions" name="Conversions" stroke="#0d9488" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-slate-900">Channel Efficiency Breakdown</div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Channel</th>
                <th className="px-4 py-3">Spend</th>
                <th className="px-4 py-3">CTR</th>
                <th className="px-4 py-3">CVR</th>
                <th className="px-4 py-3">CPC</th>
                <th className="px-4 py-3">CPA</th>
                <th className="px-4 py-3">ROAS</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {(m.by_channel || []).map((c: any) => (
                <tr key={c.channel}>
                  <td className="px-4 py-3 font-semibold text-slate-900">{c.channel}</td>
                  <td className="px-4 py-3">{formatCurrency(c.spend)} ({c.spend_share_pct}%)</td>
                  <td className="px-4 py-3">{c.ctr_pct}%</td>
                  <td className="px-4 py-3">{c.cvr_pct}%</td>
                  <td className="px-4 py-3">{c.cpc != null ? formatCurrency(c.cpc) : 'N/A'}</td>
                  <td className="px-4 py-3">{c.cpa != null ? formatCurrency(c.cpa) : 'N/A'}</td>
                  <td className={`px-4 py-3 font-bold ${c.roas >= 3 ? 'text-emerald-700' : c.roas < 1.5 ? 'text-rose-700' : 'text-slate-900'}`}>
                    {c.roas != null ? `${c.roas}x` : 'N/A'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        {filteredTop.length > 0 && (
          <div className="card overflow-hidden">
            <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-emerald-800">Top Campaigns {channelFilter ? `(${channelFilter})` : ''}</div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr><th className="px-4 py-2.5">Campaign</th><th className="px-4 py-2.5">Spend</th><th className="px-4 py-2.5">Conv.</th><th className="px-4 py-2.5">ROAS</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {filteredTop.slice(0, 6).map((c: any) => (
                    <tr key={c.campaign_name}>
                      <td className="px-4 py-2.5 font-medium text-slate-900">{c.campaign_name}</td>
                      <td className="px-4 py-2.5">{formatCurrency(c.spend)}</td>
                      <td className="px-4 py-2.5">{c.conversions}</td>
                      <td className="px-4 py-2.5 font-semibold text-emerald-700">{c.roas != null ? `${c.roas}x` : 'N/A'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {filteredBottom.length > 0 && (
          <div className="card overflow-hidden">
            <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-rose-800">Lowest-ROAS Campaigns (Needs Review)</div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr><th className="px-4 py-2.5">Campaign</th><th className="px-4 py-2.5">Spend</th><th className="px-4 py-2.5">Conv.</th><th className="px-4 py-2.5">ROAS</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {filteredBottom.slice(0, 6).map((c: any) => (
                    <tr key={c.campaign_name}>
                      <td className="px-4 py-2.5 font-medium text-slate-900">{c.campaign_name}</td>
                      <td className="px-4 py-2.5">{formatCurrency(c.spend)}</td>
                      <td className="px-4 py-2.5">{c.conversions}</td>
                      <td className="px-4 py-2.5 font-semibold text-rose-700">{c.roas != null ? `${c.roas}x` : 'N/A'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
