import React, { useState } from 'react';
import { NavLink, Link, useNavigate, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Building2,
  Database,
  MessageSquareHeart,
  Swords,
  TrendingUp,
  Megaphone,
  Wallet,
  Sparkles,
  Bot,
  FileText,
  Settings,
  LogOut,
  Menu,
  X,
  Play,
  Globe2,
  Radio,
  Scale,
  BookmarkCheck,
  Activity,
  Bell,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { useLiveStream } from '../context/LiveStreamContext';

const BI_NAV = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/businesses', label: 'Businesses', icon: Building2 },
  { to: '/datasets', label: 'Datasets', icon: Database },
  { to: '/consumer', label: 'Consumer BI', icon: MessageSquareHeart },
  { to: '/competitors', label: 'Competitors', icon: Swords },
  { to: '/predictive', label: 'Predictive', icon: TrendingUp },
  { to: '/marketing', label: 'Marketing', icon: Megaphone },
  { to: '/financial', label: 'Financial', icon: Wallet },
  { to: '/decisions', label: 'Decision AI', icon: Sparkles },
  { to: '/chat', label: 'BI Assistant', icon: Bot },
  { to: '/reports', label: 'Reports', icon: FileText },
];

const GLOBAL_NAV = [
  { to: '/global/discover', label: 'Global Discovery', icon: Globe2 },
  { to: '/global/activity', label: 'Live Activity', icon: Radio },
  { to: '/global/compare', label: 'Compare Companies', icon: Scale },
  { to: '/global/watchlists', label: 'Watchlists & Alerts', icon: BookmarkCheck },
  { to: '/global/providers', label: 'Data Sources', icon: Activity },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const { activeBusiness, running, runAnalysis, loadDemoWorkspace } = useWorkspace();
  const { status, clock, unreadCount } = useLiveStream();
  const navigate = useNavigate();
  const location = useLocation();
  const isGlobalRoute = location.pathname.startsWith('/global');
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const handleRun = async () => {
    if (!activeBusiness) {
      await loadDemoWorkspace(true);
    } else {
      await runAnalysis();
    }
  };

  const renderLinks = (closeOnClick = false) => (
    <>
      <div className="px-3 pb-1 text-[10px] font-bold uppercase tracking-wider text-slate-500">Internal BI Suite</div>
      {BI_NAV.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === '/'}
          onClick={() => closeOnClick && setMobileOpen(false)}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-lg px-3 py-1.5 text-sm font-medium transition ${
              isActive ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-300 hover:bg-sidebar-hover hover:text-white'
            }`
          }
        >
          <Icon className="h-4 w-4 shrink-0" />
          <span>{label}</span>
        </NavLink>
      ))}
      <div className="mt-4 px-3 pb-1 text-[10px] font-bold uppercase tracking-wider text-slate-500">Global Real-Time Intel</div>
      {GLOBAL_NAV.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          onClick={() => closeOnClick && setMobileOpen(false)}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-lg px-3 py-1.5 text-sm font-medium transition ${
              isActive ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-300 hover:bg-sidebar-hover hover:text-white'
            }`
          }
        >
          <Icon className="h-4 w-4 shrink-0" />
          <span>{label}</span>
        </NavLink>
      ))}
    </>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      <aside className="hidden w-64 shrink-0 flex-col bg-sidebar text-slate-300 lg:flex">
        <div className="flex h-16 items-center gap-2.5 border-b border-slate-800 px-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-sm font-extrabold text-white">N</div>
          <div>
            <div className="text-sm font-bold tracking-tight text-white">NEXORA v2.0</div>
            <div className="text-[10px] uppercase tracking-wider text-slate-400">Global Intelligence</div>
          </div>
        </div>

        <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-3">{renderLinks(false)}</nav>

        <div className="border-t border-slate-800 p-4">
          <div className="mb-3 rounded-lg bg-slate-800/70 px-3 py-2">
            <div className="truncate text-xs font-semibold text-white">{user?.name}</div>
            <div className="truncate text-[11px] text-slate-400">{user?.email}</div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-300 transition hover:bg-slate-800 hover:text-white"
          >
            <LogOut className="h-3.5 w-3.5" /> Sign out
          </button>
        </div>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-950/60" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 flex w-64 flex-col bg-sidebar text-slate-300">
            <div className="flex h-16 items-center justify-between border-b border-slate-800 px-5">
              <span className="font-bold text-white">NEXORA v2.0</span>
              <button type="button" onClick={() => setMobileOpen(false)} aria-label="Close menu"><X className="h-5 w-5 text-slate-300" /></button>
            </div>
            <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-3">{renderLinks(true)}</nav>
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white/95 px-4 backdrop-blur lg:px-8">
          <div className="flex items-center gap-3">
            <button type="button" className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden" onClick={() => setMobileOpen(true)} aria-label="Open menu">
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold text-slate-900">
                  {isGlobalRoute ? 'Global MNC Intelligence' : activeBusiness ? activeBusiness.name : 'Global Workspace'}
                </span>
                {isGlobalRoute ? (
                  <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-emerald-700">Real Public Data</span>
                ) : activeBusiness?.is_demo ? (
                  <span className="rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-amber-700">Demo Data</span>
                ) : null}
              </div>
              <div className="flex items-center gap-2 text-[11px] text-slate-500">
                <span className={`inline-flex items-center gap-1 font-semibold ${status === 'live' ? 'text-emerald-600' : 'text-amber-600'}`}>
                  <span className={`h-1.5 w-1.5 rounded-full ${status === 'live' ? 'bg-emerald-500' : 'bg-amber-500'}`} />
                  {status.toUpperCase()}
                </span>
                <span>·</span>
                <span className="font-mono">{clock}</span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Link to="/global/watchlists" className="relative rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50" aria-label="Notifications">
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-rose-600 px-1 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </Link>
            <button type="button" className="btn-brand whitespace-nowrap" onClick={handleRun} disabled={running}>
              <Play className="h-3.5 w-3.5" />
              {running ? 'Analyzing...' : activeBusiness ? 'Run Analysis' : 'Load Demo'}
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 lg:p-8">{children}</main>
      </div>
    </div>
  );
};
