import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Sparkles, ShieldCheck, BarChart3 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { api } from '../lib/api';
import { extractErrorMessage } from '../lib/format';

export const LoginPage: React.FC = () => {
  const { login, demoLogin } = useAuth();
  const { loadDemoWorkspace } = useWorkspace();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [busy, setBusy] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await login(email, password);
      navigate('/');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleDemo = async () => {
    setError('');
    setBusy(true);
    setDemoLoading(true);
    try {
      await demoLogin();
      try {
        await loadDemoWorkspace(true);
      } catch {
        // Still proceed into app even if demo analysis takes longer on cold start
      }
      navigate('/');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
      setDemoLoading(false);
    }
  };

  const handleRecover = async () => {
    if (!email.trim()) {
      setError('Enter your email address first to request password recovery.');
      return;
    }
    setError('');
    try {
      const res = await api.post('/api/auth/recover', { email });
      setInfo(res.data.message);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="hidden flex-col justify-between bg-sidebar p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-lg font-extrabold">N</div>
          <div>
            <div className="text-lg font-bold tracking-tight">NEXORA</div>
            <div className="text-xs text-slate-400">AI Business Intelligence SaaS</div>
          </div>
        </div>

        <div className="max-w-md space-y-6">
          <h1 className="text-4xl font-bold leading-tight tracking-tight">
            Turn raw business CSVs into executive decisions.
          </h1>
          <p className="text-sm leading-relaxed text-slate-300">
            Automated KPI analytics, customer sentiment NLP, competitor positioning, statistical forecasting,
            financial scenario modeling, grounded BI chat, and downloadable PDF reports — all in one workspace.
          </p>
          <div className="space-y-3 text-sm text-slate-300">
            <div className="flex items-center gap-2.5"><BarChart3 className="h-4 w-4 text-blue-400" /> 100% calculated from real datasets — zero hardcoded KPIs</div>
            <div className="flex items-center gap-2.5"><Sparkles className="h-4 w-4 text-blue-400" /> No paid LLM API required for core analytics &amp; chat</div>
            <div className="flex items-center gap-2.5"><ShieldCheck className="h-4 w-4 text-blue-400" /> Tenant-isolated auth &amp; Supabase RLS schema included</div>
          </div>
        </div>

        <div className="text-xs text-slate-500">Demo workspace uses fictional Nexora Electronics data (Jul 2025 – Dec 2026).</div>
      </div>

      <div className="flex items-center justify-center bg-slate-50 p-6">
        <div className="card w-full max-w-md p-8">
          <h2 className="text-2xl font-bold text-slate-900">Sign in to NEXORA</h2>
          <p className="mt-1 text-sm text-slate-500">Access your analytics workspace or explore the live demo.</p>

          <button type="button" onClick={handleDemo} disabled={busy} className="btn-brand mt-5 w-full py-3 text-sm font-semibold shadow-sm">
            <Sparkles className="h-4 w-4" />
            {demoLoading ? 'Launching Demo & Running Analysis...' : '1-Click Try Demo Workspace'}
          </button>
          <p className="mt-1.5 text-center text-[11px] text-slate-500">
            Instant access to <strong>Nexora Electronics</strong> + <strong>112 Global MNCs</strong> · No login or API key needed
          </p>

          <div className="my-5 flex items-center gap-3 text-xs text-slate-400">
            <div className="h-px flex-1 bg-slate-200" />
            <span>or sign in with email</span>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          {error && <div className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</div>}
          {info && <div className="mb-4 rounded-lg border border-blue-200 bg-blue-50 px-3 py-2 text-xs text-blue-700">{info}</div>}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700" htmlFor="login-email">Email</label>
              <input id="login-email" type="email" required className="input-field" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="analyst@company.com" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700" htmlFor="login-password">Password</label>
              <input id="login-password" type="password" required className="input-field" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" />
            </div>
            <button type="submit" disabled={busy} className="btn-primary w-full py-2.5">
              {busy ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <div className="mt-4 flex items-center justify-between text-xs text-slate-600">
            <button type="button" onClick={handleRecover} className="text-blue-600 hover:underline">
              Forgot password?
            </button>
            <Link to="/register" className="font-semibold text-slate-900 hover:underline">
              Create account →
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await register(name, email, password);
      navigate('/businesses');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
      <div className="card w-full max-w-md p-8">
        <h2 className="text-2xl font-bold text-slate-900">Create your NEXORA account</h2>
        <p className="mt-1 text-sm text-slate-500">Your private workspaces and uploaded datasets stay isolated to your account.</p>

        {error && <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</div>}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Full Name</label>
            <input type="text" required minLength={2} className="input-field" value={name} onChange={(e) => setName(e.target.value)} placeholder="Alex Rivera" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Email</label>
            <input type="email" required className="input-field" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="alex@company.com" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Password</label>
            <input type="password" required minLength={8} className="input-field" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Minimum 8 characters" />
          </div>
          <button type="submit" disabled={busy} className="btn-primary w-full py-2.5">
            {busy ? 'Creating account...' : 'Create Account'}
          </button>
        </form>

        <p className="mt-4 text-center text-xs text-slate-600">
          Already have an account? <Link to="/login" className="font-semibold text-blue-600 hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
};
