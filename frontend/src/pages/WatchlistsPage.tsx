import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { Bell, Plus, Trash2, CheckCheck } from 'lucide-react';
import { api } from '../lib/api';
import { useLiveStream } from '../context/LiveStreamContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { extractErrorMessage } from '../lib/format';
import { PageHeader, PriorityBadge } from '../components/Ui';

export const WatchlistsPage: React.FC = () => {
  const { notify } = useWorkspace();
  const { refreshUnread } = useLiveStream();
  const [watchlists, setWatchlists] = useState<any[]>([]);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [wlName, setWlName] = useState('');
  const [alertCat, setAlertCat] = useState('ALL');
  const [alertImp, setAlertImp] = useState('High');

  const load = useCallback(async () => {
    const [w, a, n] = await Promise.all([
      api.get('/api/global/watchlists'),
      api.get('/api/global/alerts'),
      api.get('/api/global/notifications'),
    ]);
    setWatchlists(w.data.watchlists || []);
    setAlerts(a.data.alerts || []);
    setNotifications(n.data.notifications || []);
    refreshUnread();
  }, [refreshUnread]);

  useEffect(() => {
    load();
  }, [load]);

  const createWl = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/api/global/watchlists', { name: wlName.trim() });
      setWlName('');
      notify('Watchlist created.');
      load();
    } catch (err) {
      notify(extractErrorMessage(err));
    }
  };

  const removeItem = async (wlId: number, companyId: number) => {
    await api.delete(`/api/global/watchlists/${wlId}/items/${companyId}`);
    notify('Removed company from watchlist.');
    load();
  };

  const createAlert = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post('/api/global/alerts', { event_category: alertCat, min_importance: alertImp });
    notify('Alert rule activated!');
    load();
  };

  const deleteAlert = async (id: number) => {
    await api.delete(`/api/global/alerts/${id}`);
    load();
  };

  const markAllRead = async () => {
    await api.post('/api/global/notifications/read-all');
    notify('All notifications marked read.');
    load();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Watchlists, Alert Rules & Notifications"
        subtitle="Track global companies, configure custom event triggers, and review real-time alert notifications."
        actions={
          <button type="button" onClick={markAllRead} className="btn-secondary">
            <CheckCheck className="h-4 w-4" /> Mark All Read
          </button>
        }
      />

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="card p-5 space-y-4">
          <h3 className="text-sm font-semibold text-slate-900">Your Watchlists ({watchlists.length})</h3>
          <form onSubmit={createWl} className="flex gap-2">
            <input className="input-field flex-1" required placeholder="New watchlist name..." value={wlName} onChange={(e) => setWlName(e.target.value)} />
            <button type="submit" className="btn-primary"><Plus className="h-4 w-4" /> Create</button>
          </form>
          {watchlists.length === 0 ? (
            <p className="text-xs text-slate-500">Follow companies from <Link to="/global/discover" className="text-blue-600 underline">Global Discovery</Link> or create a watchlist above.</p>
          ) : watchlists.map((w) => (
            <div key={w.id} className="rounded-lg border border-slate-200 p-3.5">
              <div className="mb-2 font-semibold text-slate-900">{w.name} ({w.items.length})</div>
              {w.items.length === 0 ? (
                <p className="text-xs text-slate-400">Empty watchlist.</p>
              ) : (
                <div className="space-y-1.5 text-xs">
                  {w.items.map((it: any) => (
                    <div key={it.id} className="flex items-center justify-between rounded bg-slate-50 px-3 py-1.5">
                      <Link to={`/global/companies/${it.id}`} className="font-semibold text-blue-600 hover:underline">
                        {it.canonical_name} ({it.country_code || '—'})
                      </Link>
                      <button type="button" onClick={() => removeItem(w.id, it.id)} className="text-rose-600 hover:underline"><Trash2 className="h-3.5 w-3.5" /></button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>

        <div className="card p-5 space-y-4">
          <h3 className="text-sm font-semibold text-slate-900">Custom Alert Rules ({alerts.length})</h3>
          <form onSubmit={createAlert} className="flex flex-wrap gap-2">
            <select className="input-field flex-1" value={alertCat} onChange={(e) => setAlertCat(e.target.value)}>
              {['ALL', 'Filing', 'Financial', 'Regulatory', 'Product Launch', 'Leadership Change', 'Partnership', 'M&A'].map((c) => <option key={c}>{c}</option>)}
            </select>
            <select className="input-field w-32" value={alertImp} onChange={(e) => setAlertImp(e.target.value)}>
              {['Critical', 'High', 'Medium', 'Low'].map((i) => <option key={i}>{i}</option>)}
            </select>
            <button type="submit" className="btn-brand">Add Rule</button>
          </form>
          <div className="space-y-2 text-xs">
            {alerts.map((a) => (
              <div key={a.id} className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                <span><strong>{a.event_category}</strong> · Min: {a.min_importance} · {a.company_name || 'All companies'}</span>
                <button type="button" onClick={() => deleteAlert(a.id)} className="text-rose-600"><Trash2 className="h-3.5 w-3.5" /></button>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Bell className="h-4 w-4 text-blue-600" /> Notification History ({notifications.length})
        </h3>
        {notifications.length === 0 ? (
          <p className="text-xs text-slate-500">No notifications yet. Add an alert rule and emit a simulated demo event on the Activity Monitor (or refresh a watched SEC company).</p>
        ) : (
          <div className="space-y-2">
            {notifications.map((n) => (
              <div key={n.id} className={`rounded-lg border p-3 text-xs ${n.is_read ? 'border-slate-200 bg-white' : 'border-blue-200 bg-blue-50/50'}`}>
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <PriorityBadge priority={n.importance} />
                    <strong className="text-slate-900">{n.title}</strong>
                    {n.is_simulated ? <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800">SIMULATED</span> : null}
                  </div>
                  <span className="text-slate-400">{String(n.created_at).slice(0, 19)}</span>
                </div>
                <p className="mt-1 text-slate-600">{n.body}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
