import React, { useState, useEffect, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { RefreshCw, ExternalLink, AlertTriangle, ArrowLeft } from 'lucide-react';
import { api } from '../lib/api';
import { extractErrorMessage } from '../lib/format';
import { useWorkspace } from '../context/WorkspaceContext';
import { PageHeader, PriorityBadge } from '../components/Ui';

export const CompanyProfilePage: React.FC = () => {
  const { id } = useParams();
  const { notify } = useWorkspace();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const r = await api.get(`/api/global/companies/${id}`);
      setData(r.data);
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [id, notify]);

  useEffect(() => {
    load();
  }, [load]);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      const r = await api.post(`/api/global/companies/${id}/refresh`);
      notify(`Refreshed: +${r.data.new_filings} filings, +${r.data.new_financials} financials, +${r.data.new_news} news${r.data.news_warning ? ` (${r.data.news_warning})` : ''}`);
      await load();
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setRefreshing(false);
    }
  };

  if (loading || !data) {
    return <div className="card p-10 text-center text-sm text-slate-500">Loading company intelligence profile...</div>;
  }

  const { company, field_freshness, identifiers, aliases, conflicts_count, filings, financials, news, events, intelligence } = data;
  const revSeries = financials
    .filter((f: any) => f.metric_name === 'Revenue')
    .sort((a: any, b: any) => a.reporting_period.localeCompare(b.reporting_period));

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2 text-xs text-slate-500">
        <Link to="/global/discover" className="inline-flex items-center gap-1 hover:text-blue-600"><ArrowLeft className="h-3.5 w-3.5" /> Back to Discovery</Link>
      </div>

      <PageHeader
        title={company.canonical_name}
        subtitle={`${company.entity_type.toUpperCase()} · ${company.country_name || company.country_code || 'Global'} · ${company.industry || 'Industry pending refresh'} · Status: ${company.status}`}
        actions={
          <button type="button" onClick={handleRefresh} disabled={refreshing} className="btn-brand">
            <RefreshCw className={`h-4 w-4 ${refreshing ? 'animate-spin' : ''}`} />
            {refreshing ? 'Refreshing SEC / GDELT...' : 'Live Refresh Filings & News'}
          </button>
        }
      />

      {company.is_simulated ? (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-2 text-xs font-semibold text-amber-900">
          SIMULATED DEMONSTRATION ENTITY — Not real market or filing data.
        </div>
      ) : null}

      {/* Field-level Freshness Strip */}
      <div className="card grid grid-cols-2 gap-3 p-4 text-xs sm:grid-cols-5">
        {Object.entries(field_freshness).map(([k, v]) => (
          <div key={k} className="rounded-lg bg-slate-50 p-2.5">
            <div className="uppercase text-[10px] font-semibold text-slate-500">{k.replace('_', ' ')}</div>
            <div className="mt-0.5 font-semibold text-slate-900">{String(v)}</div>
          </div>
        ))}
      </div>

      {conflicts_count > 0 && (
        <div className="flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <strong>{conflicts_count} cross-provider field conflict(s) preserved</strong> for audit transparency (authoritative sources prioritized).
        </div>
      )}

      {/* AI Evidence-Linked Summary & SWOT */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Evidence-Linked Intelligence Summary</h3>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-semibold text-slate-700">Risk: {intelligence.risk_level}</span>
          </div>
          <p className="text-sm leading-relaxed text-slate-700">{intelligence.summary}</p>
          <div className="flex flex-wrap gap-1.5 text-[11px]">
            {identifiers.map((i: any) => (
              <span key={`${i.id_type}-${i.id_value}`} className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-slate-700">
                {i.id_type}: {i.id_value} ({i.source_provider})
              </span>
            ))}
          </div>
          {aliases.length > 0 && (
            <div className="text-xs text-slate-500"><strong>Aliases:</strong> {aliases.map((a: any) => a.alias_name).join(', ')}</div>
          )}
        </div>

        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Grounded SWOT Snapshot</h3>
          <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-2">
            <div className="rounded-lg bg-emerald-50 p-3"><strong className="text-emerald-900">Strengths</strong>{intelligence.swot.strengths.length ? intelligence.swot.strengths.map((s: string, i: number) => <div key={i} className="mt-1">• {s}</div>) : <div className="mt-1 text-slate-500">No strengths indexed yet.</div>}</div>
            <div className="rounded-lg bg-amber-50 p-3"><strong className="text-amber-900">Weaknesses / Gaps</strong>{intelligence.swot.weaknesses.length ? intelligence.swot.weaknesses.map((s: string, i: number) => <div key={i} className="mt-1">• {s}</div>) : <div className="mt-1 text-slate-500">No major gaps flagged from indexed records.</div>}</div>
            <div className="rounded-lg bg-blue-50 p-3"><strong className="text-blue-900">Opportunities</strong>{intelligence.swot.opportunities.length ? intelligence.swot.opportunities.map((s: string, i: number) => <div key={i} className="mt-1">• {s}</div>) : <div className="mt-1 text-slate-500">No opportunities indexed yet.</div>}</div>
            <div className="rounded-lg bg-rose-50 p-3"><strong className="text-rose-900">Threats</strong>{intelligence.swot.threats.length ? intelligence.swot.threats.map((s: string, i: number) => <div key={i} className="mt-1">• {s}</div>) : <div className="mt-1 text-slate-500">No elevated threats detected.</div>}</div>
          </div>
        </div>
      </div>

      {/* Real Reported XBRL Financials */}
      <div className="card p-5">
        <h3 className="mb-2 text-sm font-semibold text-slate-900">Reported Annual Revenue (SEC EDGAR XBRL 10-K)</h3>
        {revSeries.length > 0 ? (
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={revSeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="reporting_period" tick={{ fontSize: 11 }} />
                <YAxis tickFormatter={(v) => `$${(v / 1e9).toFixed(0)}B`} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v: number) => `$${v.toLocaleString('en-US')}`} />
                <Bar isAnimationActive={false} dataKey="metric_value" name="Revenue (USD)" fill="#0f172a" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <p className="text-xs text-slate-500">No public XBRL financial statements loaded yet. For US public companies with a CIK, click <strong>Live Refresh Filings &amp; News</strong> above. Private companies do not disclose financials publicly.</p>
        )}
      </div>

      {/* Official Filings + News + Timeline */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="card overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-slate-900">Official SEC Filings ({filings.length})</div>
          <div className="max-h-80 overflow-y-auto divide-y divide-slate-100 text-xs">
            {filings.length === 0 ? (
              <div className="p-5 text-slate-500">No filings indexed yet.</div>
            ) : filings.map((fl: any) => (
              <a key={fl.accession_no} href={fl.document_url} target="_blank" rel="noreferrer" className="flex items-center justify-between gap-2 px-4 py-3 hover:bg-slate-50">
                <div>
                  <span className="rounded bg-slate-900 px-1.5 py-0.5 text-[10px] font-bold text-white">{fl.form_type}</span>{' '}
                  <strong className="text-slate-800">{fl.description}</strong>
                  <div className="mt-0.5 text-slate-500">Filed: {fl.filing_date} · Period: {fl.report_date || 'N/A'}</div>
                </div>
                <ExternalLink className="h-3.5 w-3.5 shrink-0 text-slate-400" />
              </a>
            ))}
          </div>
        </div>

        <div className="card overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-slate-900">Company News ({news.length})</div>
          <div className="max-h-80 overflow-y-auto divide-y divide-slate-100 text-xs">
            {news.length === 0 ? (
              <div className="p-5 text-slate-500">No news retrieved yet (GDELT may be rate-limited or timed out — no headlines fabricated).</div>
            ) : news.map((n: any) => (
              <a key={n.id} href={n.url} target="_blank" rel="noreferrer" className="block px-4 py-3 hover:bg-slate-50">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-slate-900">{n.title}</span>
                  <span className="shrink-0 rounded-full bg-slate-100 px-2 py-0.5 text-[10px]">{n.sentiment}</span>
                </div>
                <div className="mt-0.5 text-slate-500">{n.source_name} · {n.category} · Published: {n.published_at || 'N/A'}</div>
              </a>
            ))}
          </div>
        </div>
      </div>

      {/* Activity Timeline (Event Date vs Published Date vs Retrieved Time) */}
      <div className="card p-5">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">Company Activity Timeline ({events.length})</h3>
        {events.length === 0 ? (
          <p className="text-xs text-slate-500">No timeline events yet. Click Live Refresh above or emit a clearly labelled Simulated Demo Event on the Activity Monitor.</p>
        ) : (
          <div className="space-y-3">
            {events.map((ev: any) => (
              <div key={ev.id} className="rounded-lg border border-slate-200 p-3.5 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <PriorityBadge priority={ev.importance} />
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-medium">{ev.event_category}</span>
                    {ev.is_simulated ? <span className="rounded bg-amber-100 px-2 py-0.5 font-bold text-amber-800">SIMULATED DEMO</span> : <span className="rounded bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-700">{ev.verification_status}</span>}
                  </div>
                  {ev.source_url && (
                    <a href={ev.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-blue-600 hover:underline">
                      {ev.source_provider} <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>
                <div className="mt-2 text-sm font-semibold text-slate-900">{ev.title}</div>
                <p className="mt-0.5 text-slate-600">{ev.description}</p>
                <div className="mt-2 flex flex-wrap gap-4 text-[10px] text-slate-400">
                  <span>Event date: {ev.event_date || 'N/A'}</span>
                  <span>Published: {ev.published_at || 'N/A'}</span>
                  <span>Retrieved: {String(ev.retrieved_at).replace('T', ' ').slice(0, 19)} UTC</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
