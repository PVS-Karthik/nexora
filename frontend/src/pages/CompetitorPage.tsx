import React, { useState } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ScatterChart,
  Scatter,
  ZAxis,
} from 'recharts';
import { useWorkspace } from '../context/WorkspaceContext';
import { api } from '../lib/api';
import { extractErrorMessage, formatCurrency } from '../lib/format';
import { EmptyState, PageHeader } from '../components/Ui';

export const CompetitorPage: React.FC = () => {
  const { activeBusiness, latestRun, runAnalysis, notify } = useWorkspace();
  const comp = latestRun?.results?.competitor;
  const [catFilter, setCatFilter] = useState('');
  const [form, setForm] = useState({ competitor_name: '', product_name: '', category: 'Smartphones', unit_price: '', rating: '4.2', key_features: '', positioning_note: '' });
  const [saving, setSaving] = useState(false);

  const handleDelete = async (id: number) => {
    try {
      await api.delete(`/api/competitors/${id}`);
      notify('Manual competitor removed — re-running analysis...');
      await runAnalysis();
    } catch (err) {
      notify(extractErrorMessage(err));
    }
  };

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeBusiness) return;
    setSaving(true);
    try {
      await api.post('/api/competitors', {
        business_id: activeBusiness.id,
        ...form,
        unit_price: Number(form.unit_price),
        rating: Number(form.rating),
      });
      setForm({ competitor_name: '', product_name: '', category: 'Smartphones', unit_price: '', rating: '4.2', key_features: '', positioning_note: '' });
      notify('Competitor added — re-running analysis...');
      await runAnalysis();
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (!comp?.available) {
    return (
      <div>
        <PageHeader title="Competitor Intelligence" subtitle="Structured product, pricing, and market positioning comparison." />
        <EmptyState title="No competitor data analyzed" description={comp?.reason || 'Upload competitors CSV or run demo analysis.'} icon="warning" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader title="Competitor Intelligence" subtitle={comp.data_notice} />

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Average Price by Category (Nexora vs Competitors)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={comp.category_comparison || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                <YAxis tickFormatter={(v) => `₹${Math.round(v / 1000)}k`} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v: number) => formatCurrency(v)} />
                <Legend />
                <Bar isAnimationActive={false} dataKey="our_avg_price" name="Nexora Avg" fill="#2563eb" radius={[4, 4, 0, 0]} />
                <Bar isAnimationActive={false} dataKey="competitor_avg_price" name="Competitor Avg" fill="#64748b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Market Positioning (Price vs Rating)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" dataKey="price" name="Price" tickFormatter={(v) => `₹${Math.round(v / 1000)}k`} tick={{ fontSize: 11 }} />
                <YAxis type="number" dataKey="rating" name="Rating" domain={[2, 5]} tick={{ fontSize: 11 }} />
                <ZAxis range={[70, 70]} />
                <Tooltip cursor={{ strokeDasharray: '3 3' }} formatter={(v: number, name: string) => name === 'Price' ? formatCurrency(v) : v} />
                <Legend />
                <Scatter isAnimationActive={false} name="Nexora" data={(comp.positioning || []).filter((p: any) => p.is_ours)} fill="#2563eb" />
                <Scatter isAnimationActive={false} name="Competitors" data={(comp.positioning || []).filter((p: any) => !p.is_ours)} fill="#e11d48" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-2 text-sm font-semibold text-emerald-800">Competitive Advantages</h3>
          <ul className="space-y-1.5 text-sm text-slate-700">
            {comp.advantages.map((a: string, i: number) => <li key={i}>• {a}</li>)}
          </ul>
          <h3 className="mb-2 mt-5 text-sm font-semibold text-amber-800">Pricing Watchouts</h3>
          <ul className="space-y-1.5 text-sm text-slate-700">
            {comp.weaknesses.map((w: string, i: number) => <li key={i}>• {w}</li>)}
          </ul>
        </div>

        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Add Competitor Product</h3>
          <form onSubmit={handleAdd} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <input className="input-field" required placeholder="Competitor Brand" value={form.competitor_name} onChange={(e) => setForm({ ...form, competitor_name: e.target.value })} />
            <input className="input-field" required placeholder="Product Name" value={form.product_name} onChange={(e) => setForm({ ...form, product_name: e.target.value })} />
            <select className="input-field" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              {['Smartphones', 'Laptops', 'Audio', 'Wearables', 'Accessories'].map((c) => <option key={c}>{c}</option>)}
            </select>
            <input className="input-field" type="number" required placeholder="Unit Price (INR)" value={form.unit_price} onChange={(e) => setForm({ ...form, unit_price: e.target.value })} />
            <input className="input-field" type="number" step="0.1" min="1" max="5" placeholder="Rating (1–5)" value={form.rating} onChange={(e) => setForm({ ...form, rating: e.target.value })} />
            <input className="input-field" placeholder="Key Features" value={form.key_features} onChange={(e) => setForm({ ...form, key_features: e.target.value })} />
            <button type="submit" disabled={saving} className="btn-primary sm:col-span-2">{saving ? 'Saving...' : 'Add & Re-analyze'}</button>
          </form>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-3">
          <span className="text-sm font-semibold text-slate-900">Competitor Product &amp; Feature Comparison</span>
          <select className="input-field w-44 py-1 text-xs" value={catFilter} onChange={(e) => setCatFilter(e.target.value)}>
            <option value="">All Categories</option>
            {['Smartphones', 'Laptops', 'Audio', 'Wearables', 'Accessories'].map((c) => <option key={c}>{c}</option>)}
          </select>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr><th className="px-4 py-3">Brand</th><th className="px-4 py-3">Product</th><th className="px-4 py-3">Category</th><th className="px-4 py-3">Price</th><th className="px-4 py-3">Rating</th><th className="px-4 py-3">Features / Positioning</th><th className="px-4 py-3">Source</th><th className="px-4 py-3">Action</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {(comp.table || []).filter((r: any) => !catFilter || r.category === catFilter).map((row: any, idx: number) => (
                <tr key={idx}>
                  <td className="px-4 py-3 font-semibold text-slate-900">{row.competitor_name}</td>
                  <td className="px-4 py-3">{row.product_name}</td>
                  <td className="px-4 py-3">{row.category}</td>
                  <td className="px-4 py-3">{formatCurrency(row.unit_price)}</td>
                  <td className="px-4 py-3">{row.rating}</td>
                  <td className="max-w-xs px-4 py-3 text-xs text-slate-600">{row.key_features || row.positioning_note || '—'}</td>
                  <td className="px-4 py-3 text-xs text-slate-500">{row.data_source}</td>
                  <td className="px-4 py-3">
                    {row.id ? (
                      <button type="button" className="text-xs font-semibold text-rose-600 hover:underline" onClick={() => handleDelete(row.id)}>Delete</button>
                    ) : <span className="text-[11px] text-slate-400">CSV</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
