import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Search, Globe2, BookmarkPlus, ExternalLink, RefreshCw } from 'lucide-react';
import { api } from '../lib/api';
import { extractErrorMessage } from '../lib/format';
import { useWorkspace } from '../context/WorkspaceContext';
import { PageHeader } from '../components/Ui';

export const GlobalDiscoveryPage: React.FC = () => {
  const { notify } = useWorkspace();
  const [query, setQuery] = useState('');
  const [country, setCountry] = useState('');
  const [entityType, setEntityType] = useState('all');
  const [results, setResults] = useState<any[]>([]);
  const [providersUsed, setProvidersUsed] = useState<string[]>([]);
  const [coverageNote, setCoverageNote] = useState('');
  const [loading, setLoading] = useState(false);
  const [seeding, setSeeding] = useState(false);
  const [countryFilter, setCountryFilter] = useState('ALL');

  const loadExisting = async () => {
    try {
      const r = await api.get('/api/global/companies?include_simulated=false&limit=200');
      setResults(r.data.companies || []);
    } catch {}
  };

  useEffect(() => {
    loadExisting();
  }, []);

  const handleLoadMncs = async () => {
    setSeeding(true);
    try {
      const r = await api.post('/api/global/seed-mncs', {});
      notify(`Loaded ${r.data.companies_seeded} real global MNCs (${r.data.new_filings} filings, ${r.data.new_financials} XBRL observations).`);
      await loadExisting();
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setSeeding(false);
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    try {
      const params = new URLSearchParams({ q: query.trim(), enrich_live: 'true' });
      if (country.trim()) params.set('country', country.trim().toUpperCase());
      if (entityType !== 'all') params.set('entity_type', entityType);
      const r = await api.get(`/api/global/search?${params.toString()}`);
      setResults(r.data.companies || []);
      setProvidersUsed(r.data.providers_used || []);
      setCoverageNote(r.data.coverage_note || '');
      notify(`Discovered ${r.data.count} entities via ${(r.data.providers_used || ['local index']).join(', ')}`);
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const quickFollow = async (companyId: number, cname: string) => {
    try {
      const wRes = await api.get('/api/global/watchlists');
      let wl = wRes.data.watchlists?.[0];
      if (!wl) {
        const created = await api.post('/api/global/watchlists', { name: 'Global Tracked Companies', description: 'Primary monitored companies' });
        wl = created.data.watchlist;
      }
      await api.post(`/api/global/watchlists/${wl.id}/items`, { company_id: companyId });
      notify(`Added "${cname}" to "${wl.name}"`);
    } catch (err) {
      notify(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Global Company Discovery"
        subtitle="Real multinational corporations indexed live from SEC EDGAR (US & ADRs), GLEIF Global LEI Registry, and Wikidata."
        actions={
          <button type="button" onClick={handleLoadMncs} disabled={seeding} className="btn-secondary whitespace-nowrap">
            <RefreshCw className={`h-4 w-4 ${seeding ? 'animate-spin' : ''}`} />
            {seeding ? 'Syncing Top MNCs...' : 'Sync Top Global MNCs'}
          </button>
        }
      />

      <div className="card p-5">
        <form onSubmit={handleSearch} className="flex flex-wrap items-end gap-3">
          <div className="min-w-[240px] flex-1">
            <label className="mb-1 block text-xs font-semibold text-slate-600">Company Name, Ticker, CIK, or LEI</label>
            <input className="input-field" required placeholder="e.g., Apple, Microsoft, NVIDIA, Amazon, Infosys, TCS, Reliance, Tesla..." value={query} onChange={(e) => setQuery(e.target.value)} />
          </div>
          <div className="w-28">
            <label className="mb-1 block text-xs font-semibold text-slate-600">Country (ISO)</label>
            <input className="input-field" maxLength={2} placeholder="US / IN" value={country} onChange={(e) => setCountry(e.target.value)} />
          </div>
          <div className="w-36">
            <label className="mb-1 block text-xs font-semibold text-slate-600">Type</label>
            <select className="input-field" value={entityType} onChange={(e) => setEntityType(e.target.value)}>
              <option value="all">All Types</option>
              <option value="public">Public</option>
              <option value="corporation">Corporation</option>
              <option value="private">Private</option>
              <option value="startup">Startup</option>
            </select>
          </div>
          <button type="submit" disabled={loading} className="btn-brand">
            <Search className="h-4 w-4" />
            {loading ? 'Searching live APIs...' : 'Discover'}
          </button>
        </form>
        <div className="mt-3 flex flex-wrap gap-2 text-xs">
          {['Apple', 'Microsoft', 'NVIDIA', 'Alphabet', 'Amazon', 'Oracle', 'Broadcom', 'Tesla', 'Infosys', 'Tata Consultancy', 'Reliance Industries', 'HDFC', 'Toyota', 'ASML', 'Siemens', 'Samsung'].map((chip) => (
            <button key={chip} type="button" onClick={() => setQuery(chip)} className="rounded-full border border-slate-300 bg-slate-50 px-2.5 py-0.5 text-slate-700 hover:border-blue-500 hover:text-blue-600">
              {chip}
            </button>
          ))}
        </div>
        {providersUsed.length > 0 && (
          <p className="mt-2 text-xs text-slate-500">
            Queried live: <strong>{providersUsed.join(', ')}</strong> · {coverageNote}
          </p>
        )}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex flex-wrap items-center gap-1.5">
          {['ALL', ...Array.from(new Set(results.map((r) => r.country_code).filter(Boolean))).sort()].map((cc) => {
            const cnt = cc === 'ALL' ? results.length : results.filter((r) => r.country_code === cc).length;
            const active = countryFilter === cc;
            return (
              <button
                key={cc}
                type="button"
                onClick={() => setCountryFilter(cc)}
                className={`rounded-full border px-2.5 py-1 font-semibold transition ${
                  active ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-blue-500'
                }`}
              >
                {cc === 'ALL' ? 'All Countries' : cc} ({cnt})
              </button>
            );
          })}
        </div>
        <span className="font-medium text-slate-500">
          Showing {countryFilter === 'ALL' ? results.length : results.filter((r) => r.country_code === countryFilter).length} real companies
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {(countryFilter === 'ALL' ? results : results.filter((c) => c.country_code === countryFilter)).map((c) => (
          <div key={c.id} className="card flex flex-col gap-2.5 p-5">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <Globe2 className="h-4 w-4 shrink-0 text-blue-600" />
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-700">
                  {c.entity_type}
                </span>
                {c.is_simulated ? (
                  <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">Simulated</span>
                ) : (
                  <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">{c.freshness}</span>
                )}
              </div>
              <span className="text-xs font-semibold text-slate-500">{c.country_code || '—'}</span>
            </div>

            <Link to={`/global/companies/${c.id}`} className="text-base font-bold text-slate-900 hover:text-blue-600">
              {c.canonical_name}
            </Link>
            <p className="line-clamp-2 text-xs text-slate-500">{c.industry || c.headquarters || c.summary || c.status_evidence || 'Official registry record'}</p>

            {c.latest_revenue ? (
              <div className="flex items-center justify-between rounded-lg bg-slate-50 px-2.5 py-1.5 text-xs">
                <span className="text-slate-500">Revenue ({c.latest_revenue_period})</span>
                <span className="font-bold text-slate-900">${(Number(c.latest_revenue) / 1e9).toFixed(2)}B</span>
              </div>
            ) : null}

            <div className="flex flex-wrap gap-1.5 text-[10px]">
              {(c.identifiers || []).slice(0, 3).map((i: any, idx: number) => (
                <span key={idx} className="rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 font-mono text-slate-600">
                  {i.id_type}:{i.id_value}
                </span>
              ))}
              {c.filings_count > 0 && (
                <span className="rounded border border-blue-200 bg-blue-50 px-1.5 py-0.5 font-semibold text-blue-700">
                  {c.filings_count} filings
                </span>
              )}
            </div>

            <div className="mt-auto flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
              <button type="button" onClick={() => quickFollow(c.id, c.canonical_name)} className="btn-secondary px-2.5 py-1 text-xs">
                <BookmarkPlus className="h-3.5 w-3.5" /> Follow
              </button>
              <Link to={`/global/companies/${c.id}`} className="btn-primary px-3 py-1 text-xs">
                Intelligence Profile <ExternalLink className="h-3 w-3" />
              </Link>
            </div>
          </div>
        ))}
      </div>
      {results.length === 0 && !loading && (
        <div className="card p-10 text-center text-sm text-slate-500">
          Click <strong>Sync Top Global MNCs</strong> above or search any real company (e.g., <strong>Apple</strong>, <strong>Microsoft</strong>, <strong>Infosys</strong>).
        </div>
      )}
    </div>
  );
};
