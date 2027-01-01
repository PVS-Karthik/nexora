import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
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
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useWorkspace } from '../context/WorkspaceContext';

const NAV_ITEMS = [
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
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const { activeBusiness, running, runAnalysis, loadDemoWorkspace } = useWorkspace();
  const navigate = useNavigate();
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

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col bg-sidebar text-slate-300 lg:flex">
        <div className="flex h-16 items-center gap-2.5 border-b border-slate-800 px-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-sm font-extrabold text-white">
            N
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-white">NEXORA</div>
            <div className="text-[10px] uppercase tracking-wider text-slate-400">Business Intelligence</div>
          </div>
        </div>

        <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-4">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                  isActive
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-300 hover:bg-sidebar-hover hover:text-white'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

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
            <LogOut className="h-3.5 w-3.5" />
            Sign out
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-950/60" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 flex w-64 flex-col bg-sidebar text-slate-300">
            <div className="flex h-16 items-center justify-between border-b border-slate-800 px-5">
              <span className="font-bold text-white">NEXORA</span>
              <button type="button" onClick={() => setMobileOpen(false)} aria-label="Close menu">
                <X className="h-5 w-5 text-slate-300" />
              </button>
            </div>
            <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-4">
              {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/'}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium ${
                      isActive ? 'bg-blue-600 text-white' : 'text-slate-300 hover:bg-sidebar-hover'
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </NavLink>
              ))}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white/95 px-4 backdrop-blur lg:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              onClick={() => setMobileOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold text-slate-900">
                  {activeBusiness ? activeBusiness.name : 'No Workspace Selected'}
                </span>
                {activeBusiness?.is_demo ? (
                  <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-amber-700 border border-amber-200">
                    Demo Data
                  </span>
                ) : null}
              </div>
              <div className="text-xs text-slate-500">
                {activeBusiness ? activeBusiness.industry : 'Load demo workspace or create a business profile'}
              </div>
            </div>
          </div>

          <button type="button" className="btn-brand" onClick={handleRun} disabled={running}>
            <Play className="h-3.5 w-3.5" />
            {running ? 'Analyzing...' : activeBusiness ? 'Run Complete Analysis' : 'Load & Run Demo'}
          </button>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 lg:p-8">{children}</main>
      </div>
    </div>
  );
};
