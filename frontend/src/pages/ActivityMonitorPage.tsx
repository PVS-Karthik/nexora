import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { Radio, Sparkles, ExternalLink } from 'lucide-react';
import { api } from '../lib/api';
import { useLiveStream } from '../context/LiveStreamContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { PageHeader, PriorityBadge } from '../components/Ui';

export const ActivityMonitorPage: React.FC = () => {
  const { status, lastHeartbeatAt, lastEventAt, incomingEvents } = useLiveStream();
  const { notify } = useWorkspace();
  const [stored, setStored] = useState<any[]>([]);
  const [includeSimulated, setIncludeSimulated] = useState(true);
  const [category, setCategory] = useState('ALL');
  const [importance, setImportance] = useState('ALL');
  const [country, setCountry] = useState('');
  const [emitting, setEmitting] = useState(false);

  const load = useCallback(async () => {
    const params = new URLSearchParams({
      include_simulated: String(includeSimulated),
      category,
      importance,
    });
    if (country.trim()) params.set('country', country.trim().toUpperCase());
    const r = await api.get(`/api/global/activity?${params.toString()}`);
    setStored(r.data.events || []);
  }, [includeSimulated, category, importance, country]);

  useEffect(() => {
    load();
  }, [load]);

  // Merge live incoming SSE events (deduped by id!)
  const mergedMap = new Map<number, any>();
  for (const ev of incomingEvents) {
    if (!includeSimulated && ev.is_simulated) continue;
    if (category !== 'ALL' && ev.event_category !== category) continue;
    if (importance !== 'ALL' && ev.importance !== importance) continue;
    if (country.trim() && (ev.country_code || '').toUpperCase() !== country.trim().toUpperCase()) continue;
    mergedMap.set(ev.id, ev);
  }
  for (const ev of stored) {
    if (!mergedMap.has(ev.id)) mergedMap.set(ev.id, ev);
  }
  const events = Array.from(mergedMap.values()).sort((a, b) => b.id - a.id);

  const handleEmitDemo = async () => {
    setEmitting(true);
    try {
      await api.post('/api/global/demo/emit', {});
      notify('Emitted SIMULATED DEMO event over live SSE stream!');
    } finally {
      setEmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Global Real-Time Activity Monitor"
        subtitle="Live Server-Sent Events stream — real provider updates and clearly labelled simulated demo events never mixed."
        actions={
          <button type="button" onClick={handleEmitDemo} disabled={emitting} className="btn-brand">
            <Sparkles className="h-4 w-4" />
            {emitting ? 'Emitting...' : 'Emit Simulated Demo Event'}
          </button>
        }
      />

      <div className="card flex flex-wrap items-center justify-between gap-4 p-4 text-xs">
        <div className="flex items-center gap-3">
          <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 font-bold ${status === 'live' ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'}`}>
            <Radio className="h-3.5 w-3.5" /> {status.toUpperCase()}
          </span>
          <span className="text-slate-600">Heartbeat: <strong>{lastHeartbeatAt ? lastHeartbeatAt.slice(11, 19) + ' UTC' : '—'}</strong></span>
          <span className="text-slate-600">Last Event: <strong>{lastEventAt ? lastEventAt.slice(11, 19) + ' UTC' : 'None yet'}</strong></span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input className="input-field w-24 py-1 text-xs" placeholder="ISO (US)" maxLength={2} value={country} onChange={(e) => setCountry(e.target.value)} />
          <select className="input-field w-36 py-1 text-xs" value={category} onChange={(e) => setCategory(e.target.value)}>
            {['ALL', 'Filing', 'Financial', 'Product Launch', 'Leadership Change', 'Partnership', 'Regulatory', 'M&A', 'Corporate'].map((c) => <option key={c}>{c}</option>)}
          </select>
          <select className="input-field w-28 py-1 text-xs" value={importance} onChange={(e) => setImportance(e.target.value)}>
            {['ALL', 'Critical', 'High', 'Medium', 'Low'].map((i) => <option key={i}>{i}</option>)}
          </select>
          <label className="inline-flex items-center gap-1.5 text-slate-700">
            <input type="checkbox" checked={includeSimulated} onChange={(e) => setIncludeSimulated(e.target.checked)} />
            Show Simulated Demo
          </label>
        </div>
      </div>

      {events.length === 0 ? (
        <div className="card p-10 text-center text-sm text-slate-500">
          No events match your filters yet. Refresh a company in <Link to="/global/discover" className="text-blue-600 underline">Global Discovery</Link> or click <strong>Emit Simulated Demo Event</strong> above to test live SSE delivery.
        </div>
      ) : (
        <div className="space-y-3">
          {events.map((ev) => (
            <div key={ev.id} className="card p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <PriorityBadge priority={ev.importance} />
                  <Link to={`/global/companies/${ev.company_id}`} className="text-sm font-bold text-slate-900 hover:text-blue-600">
                    {ev.company_name}
                  </Link>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">{ev.event_category}</span>
                  {ev.is_simulated ? (
                    <span className="rounded border border-amber-300 bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-900">SIMULATED DEMO</span>
                  ) : (
                    <span className="rounded bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">REAL · {ev.source_provider}</span>
                  )}
                </div>
                {ev.source_url && (
                  <a href={ev.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs text-blue-600 hover:underline">
                    Source <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
              <div className="mt-2 text-sm font-semibold text-slate-900">{ev.title}</div>
              <p className="mt-0.5 text-xs text-slate-600">{ev.description}</p>
              <div className="mt-2 text-[10px] text-slate-400">
                Retrieved: {String(ev.retrieved_at).replace('T', ' ').slice(0, 19)} UTC · Published: {ev.published_at || 'N/A'}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
