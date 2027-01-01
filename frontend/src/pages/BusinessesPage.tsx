import React, { useState } from 'react';
import { Building2, Sparkles, Trash2, CheckCircle2, Pencil } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { api } from '../lib/api';
import { extractErrorMessage } from '../lib/format';
import { PageHeader } from '../components/Ui';

export const BusinessesPage: React.FC = () => {
  const { businesses, activeBusiness, selectBusiness, refreshBusinesses, loadDemoWorkspace, notify, running } = useWorkspace();
  const [editingId, setEditingId] = useState<number | null>(null);
  const [name, setName] = useState('');
  const [industry, setIndustry] = useState('Consumer Electronics');
  const [currency, setCurrency] = useState('INR');
  const [description, setDescription] = useState('');
  const [busy, setBusy] = useState(false);

  const resetForm = () => {
    setEditingId(null);
    setName('');
    setIndustry('Consumer Electronics');
    setCurrency('INR');
    setDescription('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      if (editingId) {
        const res = await api.put(`/api/businesses/${editingId}`, { name, industry, currency, description });
        notify(`Updated "${res.data.business.name}".`);
        resetForm();
        await refreshBusinesses();
      } else {
        const res = await api.post('/api/businesses', { name, industry, currency, description });
        resetForm();
        await refreshBusinesses();
        selectBusiness(res.data.business);
        notify(`Workspace "${res.data.business.name}" created.`);
      }
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const startEdit = (b: any) => {
    setEditingId(b.id);
    setName(b.name);
    setIndustry(b.industry);
    setCurrency(b.currency);
    setDescription(b.description || '');
  };

  const handleDelete = async (id: number, bname: string) => {
    try {
      await api.delete(`/api/businesses/${id}`);
      if (editingId === id) resetForm();
      await refreshBusinesses();
      notify(`Deleted "${bname}".`);
    } catch (err) {
      notify(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Business Workspaces"
        subtitle="Create, edit, select, or delete business profiles — or load the fictional Nexora Electronics demonstration environment."
        actions={
          <button type="button" className="btn-brand" onClick={() => loadDemoWorkspace(true)} disabled={running}>
            <Sparkles className="h-4 w-4" />
            {running ? 'Loading Demo...' : 'Load Demo Workspace'}
          </button>
        }
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="card p-5 lg:col-span-2">
          <h3 className="mb-4 text-sm font-semibold text-slate-900">Your Workspaces ({businesses.length})</h3>
          {businesses.length === 0 ? (
            <p className="text-sm text-slate-500">No businesses yet. Load the demo workspace or create a new profile.</p>
          ) : (
            <div className="space-y-3">
              {businesses.map((b) => {
                const isActive = activeBusiness?.id === b.id;
                return (
                  <div
                    key={b.id}
                    className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4 transition ${
                      isActive ? 'border-blue-500 bg-blue-50/40' : 'border-slate-200 bg-white'
                    }`}
                  >
                    <div className="flex items-start gap-3">
                      <div className="rounded-lg bg-slate-100 p-2 text-slate-600"><Building2 className="h-5 w-5" /></div>
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-semibold text-slate-900">{b.name}</span>
                          {b.is_demo ? <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">Demo</span> : null}
                          {isActive && <CheckCircle2 className="h-4 w-4 text-blue-600" />}
                        </div>
                        <div className="text-xs text-slate-500">{b.industry} · {b.currency} · {b.dataset_count ?? 0} datasets · {b.analysis_count ?? 0} analyses</div>
                        {b.description && <p className="mt-1 max-w-lg text-xs text-slate-500">{b.description}</p>}
                      </div>
                    </div>
                    <div className="flex gap-2">
                      {!isActive && (
                        <button type="button" className="btn-secondary text-xs" onClick={() => selectBusiness(b)}>Select</button>
                      )}
                      <button type="button" className="btn-secondary text-xs" onClick={() => startEdit(b)} aria-label={`Edit ${b.name}`}>
                        <Pencil className="h-3.5 w-3.5" />
                      </button>
                      <button type="button" className="btn-secondary text-xs text-rose-600 hover:bg-rose-50" onClick={() => handleDelete(b.id, b.name)} aria-label={`Delete ${b.name}`}>
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">{editingId ? 'Edit Business' : 'Create New Business'}</h3>
            {editingId && <button type="button" className="text-xs text-slate-500 hover:underline" onClick={resetForm}>Cancel</button>}
          </div>
          <form onSubmit={handleSubmit} className="space-y-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Business Name</label>
              <input className="input-field" required value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g., Horizon Retail Co." />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Industry</label>
              <input className="input-field" value={industry} onChange={(e) => setIndustry(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Currency</label>
              <select className="input-field" value={currency} onChange={(e) => setCurrency(e.target.value)}>
                <option value="INR">INR (₹)</option>
                <option value="USD">USD ($)</option>
                <option value="EUR">EUR (€)</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Description</label>
              <textarea className="input-field" rows={3} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Brief context for reports..." />
            </div>
            <button type="submit" disabled={busy} className="btn-primary w-full">
              {editingId ? 'Save Changes' : 'Create Workspace'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
