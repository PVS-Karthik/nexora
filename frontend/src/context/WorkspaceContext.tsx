import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { api } from '../lib/api';
import { useAuth } from './AuthContext';

export interface Business {
  id: number;
  name: string;
  industry: string;
  currency: string;
  description: string;
  is_demo: number;
  dataset_count?: number;
  analysis_count?: number;
}

export interface AnalysisRun {
  id: number;
  business_id: number;
  status: string;
  current_stage: string;
  progress_pct: number;
  stages: { name: string; status: string }[];
  filters: Record<string, string>;
  summary: Record<string, number | null>;
  results: Record<string, any>;
  recommendations: any[];
  started_at?: string;
  completed_at?: string;
}

interface WorkspaceCtx {
  businesses: Business[];
  activeBusiness: Business | null;
  latestRun: AnalysisRun | null;
  running: boolean;
  loadingWorkspace: boolean;
  toast: string;
  notify: (msg: string) => void;
  selectBusiness: (biz: Business) => void;
  refreshBusinesses: () => Promise<Business[]>;
  refreshLatestRun: (bizId?: number) => Promise<void>;
  loadDemoWorkspace: (runAnalysis?: boolean) => Promise<void>;
  runAnalysis: (filters?: Record<string, string | number | undefined>) => Promise<AnalysisRun | null>;
}

const WorkspaceContext = createContext<WorkspaceCtx | null>(null);

export const WorkspaceProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [activeBusiness, setActiveBusiness] = useState<Business | null>(null);
  const [latestRun, setLatestRun] = useState<AnalysisRun | null>(null);
  const [running, setRunning] = useState(false);
  const [loadingWorkspace, setLoadingWorkspace] = useState(false);
  const [toast, setToast] = useState('');

  const notify = useCallback((msg: string) => {
    setToast(msg);
    window.setTimeout(() => setToast(''), 3600);
  }, []);

  const refreshLatestRun = useCallback(async (bizId?: number) => {
    const id = bizId ?? activeBusiness?.id;
    if (!id || !user) {
      setLatestRun(null);
      return;
    }
    try {
      const res = await api.get(`/api/analysis/latest?business_id=${id}`);
      setLatestRun(res.data.run || null);
    } catch {
      setLatestRun(null);
    }
  }, [activeBusiness?.id, user]);

  const refreshBusinesses = useCallback(async (): Promise<Business[]> => {
    if (!user) {
      setBusinesses([]);
      setActiveBusiness(null);
      setLatestRun(null);
      return [];
    }
    setLoadingWorkspace(true);
    try {
      const res = await api.get('/api/businesses');
      const list: Business[] = res.data.businesses || [];
      setBusinesses(list);
      const savedId = Number(localStorage.getItem('nexora_active_biz'));
      const chosen = list.find((b) => b.id === savedId) || list[0] || null;
      setActiveBusiness(chosen);
      if (chosen) {
        localStorage.setItem('nexora_active_biz', String(chosen.id));
        await refreshLatestRun(chosen.id);
      } else {
        setLatestRun(null);
      }
      return list;
    } finally {
      setLoadingWorkspace(false);
    }
  }, [user, refreshLatestRun]);

  useEffect(() => {
    if (user) {
      refreshBusinesses();
    } else {
      setBusinesses([]);
      setActiveBusiness(null);
      setLatestRun(null);
    }
  }, [user]); // eslint-disable-line react-hooks/exhaustive-deps

  const selectBusiness = (biz: Business) => {
    setActiveBusiness(biz);
    localStorage.setItem('nexora_active_biz', String(biz.id));
    refreshLatestRun(biz.id);
  };

  const loadDemoWorkspace = async (runAnalysisFlag = true) => {
    setRunning(runAnalysisFlag);
    try {
      const res = await api.post(`/api/businesses/load-demo-workspace?run_analysis=${runAnalysisFlag}`);
      const biz: Business = res.data.business;
      localStorage.setItem('nexora_active_biz', String(biz.id));
      // Immediately populate React state so 1-click Demo Login never flashes an empty dashboard
      setBusinesses((prev) => (prev.some((b) => b.id === biz.id) ? prev : [biz, ...prev]));
      setActiveBusiness(biz);
      if (res.data.analysis) {
        setLatestRun(res.data.analysis);
        notify('Nexora Electronics demo loaded & full analysis completed!');
      } else {
        notify('Nexora Electronics demo datasets loaded.');
      }
      refreshBusinesses().catch(() => {});
    } finally {
      setRunning(false);
    }
  };

  const runAnalysis = async (filters: Record<string, string | number | undefined> = {}): Promise<AnalysisRun | null> => {
    if (!activeBusiness) {
      notify('Select or create a business workspace first.');
      return null;
    }
    setRunning(true);
    try {
      const res = await api.post('/api/analysis/run', {
        business_id: activeBusiness.id,
        ...filters,
      });
      setLatestRun(res.data);
      notify('Complete analysis finished & saved.');
      await refreshBusinesses();
      return res.data;
    } finally {
      setRunning(false);
    }
  };

  return (
    <WorkspaceContext.Provider
      value={{
        businesses,
        activeBusiness,
        latestRun,
        running,
        loadingWorkspace,
        toast,
        notify,
        selectBusiness,
        refreshBusinesses,
        refreshLatestRun,
        loadDemoWorkspace,
        runAnalysis,
      }}
    >
      {children}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 rounded-lg bg-slate-900 px-4 py-2.5 text-sm font-medium text-white shadow-lg">
          {toast}
        </div>
      )}
    </WorkspaceContext.Provider>
  );
};

export function useWorkspace(): WorkspaceCtx {
  const ctx = useContext(WorkspaceContext);
  if (!ctx) throw new Error('useWorkspace must be used inside WorkspaceProvider');
  return ctx;
}
