import React, { useState, useEffect } from 'react';
import { Newspaper, ExternalLink } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { api } from '../lib/api';
import { extractErrorMessage } from '../lib/format';
import { PageHeader } from '../components/Ui';

export const SettingsPage: React.FC = () => {
  const { user, authMode } = useAuth();
  const { notify } = useWorkspace();
  const [currency, setCurrency] = useState('INR');
  const [horizon, setHorizon] = useState(3);
  const [newsEnabled, setNewsEnabled] = useState(true);
  const [news, setNews] = useState<any | null>(null);
  const [loadingNews, setLoadingNews] = useState(false);

  useEffect(() => {
    api.get('/api/auth/me').then((r) => {
      const p = r.data.preferences;
      if (p) {
        setCurrency(p.default_currency || 'INR');
        setHorizon(p.forecast_horizon_months || 3);
        setNewsEnabled(Boolean(p.news_enabled));
      }
    }).catch(() => {});
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.put('/api/auth/preferences', {
        default_currency: currency,
        forecast_horizon_months: horizon,
        news_enabled: newsEnabled,
      });
      notify('Preferences saved.');
    } catch (err) {
      notify(extractErrorMessage(err));
    }
  };

  const fetchNews = async () => {
    setLoadingNews(true);
    try {
      const res = await api.get('/api/news?query=consumer%20electronics%20retail%20India');
      setNews(res.data);
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setLoadingNews(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Workspace Settings & External Integrations" subtitle={`Account: ${user?.email} · Auth mode: ${authMode}`} />

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-4 text-sm font-semibold text-slate-900">Analysis Preferences</h3>
          <form onSubmit={handleSave} className="space-y-4">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Default Currency</label>
              <select className="input-field" value={currency} onChange={(e) => setCurrency(e.target.value)}>
                <option value="INR">INR (₹)</option>
                <option value="USD">USD ($)</option>
                <option value="EUR">EUR (€)</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Default Forecast Horizon (Months)</label>
              <input type="number" min={1} max={12} className="input-field" value={horizon} onChange={(e) => setHorizon(Number(e.target.value))} />
            </div>
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input type="checkbox" checked={newsEnabled} onChange={(e) => setNewsEnabled(e.target.checked)} />
              Enable optional GDELT public market news integration
            </label>
            <button type="submit" className="btn-primary">Save Preferences</button>
          </form>
        </div>

        <div className="card p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
              <Newspaper className="h-4 w-4 text-blue-600" />
              Market News Feed (GDELT Public API)
            </h3>
            <button type="button" className="btn-secondary text-xs" onClick={fetchNews} disabled={loadingNews}>
              {loadingNews ? 'Fetching...' : 'Fetch Latest News'}
            </button>
          </div>
          {!news ? (
            <p className="text-xs text-slate-500">Click fetch to query live GDELT news headlines. Gracefully falls back if offline or rate-limited — never fabricates headlines.</p>
          ) : !news.available ? (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">{news.reason}</div>
          ) : (
            <div className="space-y-2.5 text-sm">
              {(news.articles || []).map((a: any, i: number) => (
                <a key={i} href={a.url} target="_blank" rel="noreferrer" className="flex items-start justify-between gap-2 rounded-lg border border-slate-200 p-3 hover:bg-slate-50">
                  <div>
                    <div className="font-medium text-slate-900">{a.title}</div>
                    <div className="text-xs text-slate-500">{a.source} {news.cached ? '· cached' : ''}</div>
                  </div>
                  <ExternalLink className="h-4 w-4 shrink-0 text-slate-400" />
                </a>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
