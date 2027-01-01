import React, { createContext, useContext, useEffect, useState, useRef } from 'react';
import { api } from '../lib/api';
import { useAuth } from './AuthContext';

export interface LiveEvent {
  id: number;
  company_id: number;
  company_name: string;
  country_code?: string;
  industry?: string;
  event_category: string;
  importance: string;
  title: string;
  description: string;
  event_date?: string;
  published_at?: string;
  retrieved_at: string;
  source_provider: string;
  source_url?: string;
  verification_status: string;
  is_simulated: boolean;
}

interface LiveCtx {
  status: 'live' | 'reconnecting' | 'offline';
  clock: string;
  lastHeartbeatAt: string | null;
  lastEventAt: string | null;
  incomingEvents: LiveEvent[];
  unreadCount: number;
  refreshUnread: () => Promise<void>;
}

const LiveStreamContext = createContext<LiveCtx | null>(null);

export const LiveStreamProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const [status, setStatus] = useState<'live' | 'reconnecting' | 'offline'>('offline');
  const [clock, setClock] = useState(() => new Date().toLocaleTimeString('en-IN', { hour12: false }));
  const [lastHeartbeatAt, setLastHeartbeatAt] = useState<string | null>(null);
  const [lastEventAt, setLastEventAt] = useState<string | null>(null);
  const [incomingEvents, setIncomingEvents] = useState<LiveEvent[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const seenIds = useRef<Set<number>>(new Set());

  // 1-second visible clock tick (no full page reload!)
  useEffect(() => {
    const id = window.setInterval(() => {
      setClock(new Date().toLocaleTimeString('en-IN', { hour12: false }));
    }, 1000);
    return () => window.clearInterval(id);
  }, []);

  const refreshUnread = async () => {
    if (!user) return;
    try {
      const r = await api.get('/api/global/notifications');
      setUnreadCount(Number(r.data.unread_count || 0));
    } catch {
      // ignore transient error
    }
  };

  useEffect(() => {
    if (!user) {
      setStatus('offline');
      return;
    }
    refreshUnread();

    let es: EventSource | null = null;
    let retryTimer: number | null = null;
    let backoff = 1500;
    let closed = false;

    const connect = () => {
      if (closed) return;
      const base = import.meta.env.VITE_API_URL || '';
      es = new EventSource(`${base}/api/global/stream`);

      es.addEventListener('connected', (e) => {
        setStatus('live');
        backoff = 1500;
        try {
          const data = JSON.parse((e as MessageEvent).data);
          setLastHeartbeatAt(data.server_ts);
        } catch {}
      });

      es.addEventListener('heartbeat', (e) => {
        setStatus('live');
        try {
          const data = JSON.parse((e as MessageEvent).data);
          setLastHeartbeatAt(data.server_ts);
          if (data.last_event_at) setLastEventAt(data.last_event_at);
        } catch {}
      });

      es.addEventListener('company_event', (e) => {
        try {
          const ev: LiveEvent = JSON.parse((e as MessageEvent).data);
          if (!seenIds.current.has(ev.id)) {
            seenIds.current.add(ev.id);
            setLastEventAt(ev.retrieved_at || new Date().toISOString());
            setIncomingEvents((prev) => [ev, ...prev].slice(0, 60));
            refreshUnread();
          }
        } catch {}
      });

      es.onerror = () => {
        if (closed) return;
        setStatus('reconnecting');
        es?.close();
        retryTimer = window.setTimeout(connect, backoff);
        backoff = Math.min(15000, backoff * 1.8);
      };
    };

    connect();
    return () => {
      closed = true;
      if (retryTimer) window.clearTimeout(retryTimer);
      es?.close();
    };
  }, [user]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <LiveStreamContext.Provider
      value={{ status, clock, lastHeartbeatAt, lastEventAt, incomingEvents, unreadCount, refreshUnread }}
    >
      {children}
    </LiveStreamContext.Provider>
  );
};

export function useLiveStream(): LiveCtx {
  const ctx = useContext(LiveStreamContext);
  if (!ctx) throw new Error('useLiveStream must be used inside LiveStreamProvider');
  return ctx;
}
