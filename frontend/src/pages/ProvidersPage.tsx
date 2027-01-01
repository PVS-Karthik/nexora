import React, { useState, useEffect, useCallback } from 'react';
import { Activity, CheckCircle2, XCircle } from 'lucide-react';
import { api } from '../lib/api';
import { useWorkspace } from '../context/WorkspaceContext';
import { PageHeader } from '../components/Ui';

export const ProvidersPage: React.FC = () => {
  const { notify } = useWorkspace();
  const [providers, setProviders] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [testingKey, setTestingKey] = useState<string | null>(null);

  const load = useCallback(async () => {
    const r = await api.get('/api/global/providers');
    setProviders(r.data.providers || []);
    setHistory(r.data.refresh_history || []);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleToggle = async (p: any) => {
    await api.patch(`/api/global/providers/${p.provider_key}`, { enabled: !p.enabled });
    notify(`${p.display_name} ${!p.enabled ? 'enabled' : 'disabled'}.`);
    load();
  };

  const handleTest = async (p: any) => {
    setTestingKey(p.provider_key);
    try {
      const r = await api.post(`/api/global/providers/${p.provider_key}/test`);
      notify(`${p.display_name}: ${r.data.ok ? 'OK ✅' : (r.data.error || r.data.message || 'Unavailable ⚠️')}`);
      load();
    } finally {
      setTestingKey(null);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Data-Source Health & Provider Monitor"
        subtitle="Independently enable, disable, test, and inspect coverage limitations for every global registry, filing, news, and market-data provider."
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {providers.map((p) => (
          <div key={p.provider_key} className="card space-y-2.5 p-5 text-xs">
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <Activity className="h-4 w-4 text-blue-600" />
                  <h3 className="text-sm font-bold text-slate-900">{p.display_name}</h3>
                </div>
                <div className="mt-0.5 text-slate-500">{p.category} · Refresh: {p.freshness_policy}</div>
              </div>
              {p.requires_api_key && !p.api_key_configured ? (
                <span className="rounded-full bg-amber-100 px-2 py-0.5 font-semibold text-amber-800">API Key Required</span>
              ) : p.enabled ? (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-700"><CheckCircle2 className="h-3 w-3" /> Active</span>
              ) : (
                <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-0.5 font-semibold text-slate-600"><XCircle className="h-3 w-3" /> Disabled</span>
              )}
            </div>

            <p className="text-slate-600">{p.coverage_note}</p>
            <div className="text-[11px] text-slate-500"><strong>Rate limit:</strong> {p.rate_limit_note}</div>

            <div className="grid grid-cols-3 gap-2 rounded-lg bg-slate-50 p-2.5 text-[11px]">
              <div><strong>Requests:</strong> {p.total_requests}</div>
              <div><strong>Errors:</strong> {p.total_errors}</div>
              <div><strong>Last OK:</strong> {p.last_success_at ? String(p.last_success_at).slice(11, 19) : '—'}</div>
            </div>
            {p.last_error_message && (
              <div className="rounded bg-rose-50 px-2.5 py-1.5 text-[11px] text-rose-700">Last error: {p.last_error_message}</div>
            )}

            <div className="flex gap-2 pt-1">
              <button type="button" onClick={() => handleTest(p)} disabled={testingKey === p.provider_key} className="btn-brand px-3 py-1 text-xs">
                {testingKey === p.provider_key ? 'Testing...' : 'Test Connection'}
              </button>
              <button type="button" onClick={() => handleToggle(p)} className="btn-secondary px-3 py-1 text-xs">
                {p.enabled ? 'Disable' : 'Enable'}
              </button>
            </div>
          </div>
        ))}
      </div>

      <div className="card overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-slate-900">Recent Refresh History ({history.length})</div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500">
              <tr><th className="px-4 py-2.5">Provider</th><th className="px-4 py-2.5">Status</th><th className="px-4 py-2.5">Records</th><th className="px-4 py-2.5">Latency</th><th className="px-4 py-2.5">Timestamp</th><th className="px-4 py-2.5">Error</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {history.map((h) => (
                <tr key={h.id}>
                  <td className="px-4 py-2 font-semibold">{h.provider_key}</td>
                  <td className={`px-4 py-2 font-semibold ${h.status === 'ok' ? 'text-emerald-700' : 'text-rose-700'}`}>{h.status}</td>
                  <td className="px-4 py-2">{h.records_fetched}</td>
                  <td className="px-4 py-2">{h.duration_ms} ms</td>
                  <td className="px-4 py-2">{String(h.started_at).slice(0, 19)}</td>
                  <td className="px-4 py-2 text-rose-600">{h.error_message || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
