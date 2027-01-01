import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../lib/api';
import { useWorkspace } from '../context/WorkspaceContext';
import { extractErrorMessage } from '../lib/format';
import { PageHeader } from '../components/Ui';

export const CompareCompaniesPage: React.FC = () => {
  const { notify } = useWorkspace();
  const [companies, setCompanies] = useState<any[]>([]);
  const [selected, setSelected] = useState<number[]>([]);
  const [comparison, setComparison] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.get('/api/global/companies?include_simulated=false&limit=200').then((r) => setCompanies(r.data.companies || [])).catch(() => {});
  }, []);

  const toggle = (id: number) => {
    setSelected((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 4 ? [...prev, id] : prev
    );
  };

  const runCompare = async () => {
    if (selected.length < 2) {
      notify('Select 2 to 4 companies to compare.');
      return;
    }
    setBusy(true);
    try {
      const r = await api.post('/api/global/compare', { company_ids: selected });
      setComparison(r.data.companies || []);
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Global Company Comparison" subtitle="Select 2–4 discovered companies to compare identifiers, filings, XBRL revenue, sentiment, and risk side by side." />

      <div className="card p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold text-slate-600">Selected: {selected.length} / 4</span>
          <button type="button" onClick={runCompare} disabled={busy || selected.length < 2} className="btn-brand">
            {busy ? 'Comparing...' : 'Compare Selected'}
          </button>
        </div>
        {companies.length === 0 ? (
          <p className="text-sm text-slate-500">No indexed companies yet — search real companies on <Link to="/global/discover" className="text-blue-600 underline">Global Discovery</Link> first.</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {companies.map((c) => {
              const active = selected.includes(c.id);
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => toggle(c.id)}
                  className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                    active ? 'border-blue-600 bg-blue-600 text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-blue-500'
                  }`}
                >
                  {c.canonical_name} ({c.country_code || '—'})
                </button>
              );
            })}
          </div>
        )}
      </div>

      {comparison.length > 0 && (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Metric</th>
                  {comparison.map((item) => (
                    <th key={item.company.id} className="px-4 py-3 text-slate-900">
                      <Link to={`/global/companies/${item.company.id}`} className="text-blue-600 hover:underline">{item.company.canonical_name}</Link>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 text-xs">
                <tr><td className="px-4 py-2.5 font-semibold">Entity Type</td>{comparison.map((i) => <td key={i.company.id} className="px-4 py-2.5 uppercase">{i.company.entity_type}</td>)}</tr>
                <tr><td className="px-4 py-2.5 font-semibold">Country</td>{comparison.map((i) => <td key={i.company.id} className="px-4 py-2.5">{i.company.country_code || '—'}</td>)}</tr>
                <tr><td className="px-4 py-2.5 font-semibold">Status</td>{comparison.map((i) => <td key={i.company.id} className="px-4 py-2.5">{i.company.status}</td>)}</tr>
                <tr><td className="px-4 py-2.5 font-semibold">Risk Level</td>{comparison.map((i) => <td key={i.company.id} className="px-4 py-2.5 font-semibold">{i.intelligence.risk_level}</td>)}</tr>
                <tr><td className="px-4 py-2.5 font-semibold">Latest SEC Revenue</td>{comparison.map((i) => {
                  const rev = (i.financials || []).find((f: any) => f.metric_name === 'Revenue');
                  return <td key={i.company.id} className="px-4 py-2.5">{rev ? `$${Number(rev.metric_value).toLocaleString('en-US')} (${rev.reporting_period})` : 'Unavailable'}</td>;
                })}</tr>
                <tr><td className="px-4 py-2.5 font-semibold">Indexed Filings</td>{comparison.map((i) => <td key={i.company.id} className="px-4 py-2.5">{i.filings.length}</td>)}</tr>
                <tr><td className="px-4 py-2.5 font-semibold">News Sentiment</td>{comparison.map((i) => <td key={i.company.id} className="px-4 py-2.5">+{i.intelligence.news_sentiment.positive} / {i.intelligence.news_sentiment.neutral} / -{i.intelligence.news_sentiment.negative}</td>)}</tr>
                <tr><td className="px-4 py-2.5 font-semibold">Data Mode</td>{comparison.map((i) => <td key={i.company.id} className="px-4 py-2.5">{i.company.is_simulated ? 'Simulated Demo' : 'Real Registry Data'}</td>)}</tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
