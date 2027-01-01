import React, { useState, useEffect, useCallback } from 'react';
import { Upload, Trash2, CheckCircle2, AlertTriangle, Save, Download } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { api } from '../lib/api';
import { extractErrorMessage } from '../lib/format';
import { EmptyState, PageHeader } from '../components/Ui';

const DATASET_TYPES = [
  { value: 'sales', label: 'Sales Transactions', sample: 'order_id,order_date,customer_id,customer_segment,city,product_id,product_name,category,quantity,unit_price,discount_pct,revenue,cogs,acquisition_channel\nORD-1,2026-10-01,CUST-1,Tech Enthusiast,Bengaluru,SKU-1,Phone X,Smartphones,1,40000,0,40000,26000,Google Search\n' },
  { value: 'products', label: 'Product Catalogue', sample: 'product_id,product_name,category,unit_price,unit_cost,stock_qty,launch_year,active\nSKU-1,Phone X,Smartphones,40000,26000,50,2026,Yes\n' },
  { value: 'reviews', label: 'Customer Reviews', sample: 'review_id,review_date,customer_id,product_id,product_name,category,rating,review_text\nREV-1,2026-10-05,CUST-1,SKU-1,Phone X,Smartphones,5,Excellent performance and battery backup.\n' },
  { value: 'competitors', label: 'Competitor Products & Prices', sample: 'competitor_id,competitor_name,product_name,category,unit_price,rating,key_features,positioning_note,data_source\nCMP-1,RivalCo,Rival X,Smartphones,41999,4.2,120Hz OLED 5000mAh,Strong retail presence,Manual Sample\n' },
  { value: 'marketing', label: 'Marketing Campaigns', sample: 'campaign_id,campaign_date,campaign_name,channel,spend,impressions,clicks,conversions,attributed_revenue\nMKT-1,2026-10-01,Festive Search,Google Search,50000,250000,7500,220,380000\n' },
  { value: 'expenses', label: 'Business Expenses', sample: 'expense_id,expense_date,expense_category,amount,notes\nEXP-1,2026-10-15,Salaries & Payroll,250000,Monthly payroll\n' },
  { value: 'customers', label: 'Customers (Synthetic)', sample: 'customer_id,customer_name,email,city,segment,signup_date\nCUST-1,Sample User,user1@example.invalid,Hyderabad,Value Seeker,2026-01-10\n' },
];

export const DatasetsPage: React.FC = () => {
  const { activeBusiness, notify, refreshBusinesses } = useWorkspace();
  const [datasets, setDatasets] = useState<any[]>([]);
  const [selectedDs, setSelectedDs] = useState<any | null>(null);
  const [mappingDraft, setMappingDraft] = useState<Record<string, string>>({});
  const [savingMap, setSavingMap] = useState(false);
  const [uploadType, setUploadType] = useState('sales');
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);

  const load = useCallback(async () => {
    if (!activeBusiness) return;
    const res = await api.get(`/api/datasets?business_id=${activeBusiness.id}`);
    setDatasets(res.data.datasets || []);
  }, [activeBusiness]);

  useEffect(() => {
    load();
  }, [load]);

  const openInspect = (d: any) => {
    setSelectedDs(d);
    setMappingDraft({ ...(d.column_mapping || {}) });
  };

  const downloadTemplate = () => {
    const info = DATASET_TYPES.find((t) => t.value === uploadType);
    if (!info) return;
    const blob = new Blob([info.sample], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `nexora-${uploadType}-template.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeBusiness || !file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append('business_id', String(activeBusiness.id));
      fd.append('dataset_type', uploadType);
      fd.append('file', file);
      const res = await api.post('/api/datasets/upload', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      openInspect(res.data.dataset);
      setFile(null);
      notify(`Uploaded & validated ${res.data.dataset.original_filename} (Quality: ${res.data.dataset.quality_score}%)`);
      await load();
      await refreshBusinesses();
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const handleSaveMapping = async () => {
    if (!selectedDs) return;
    setSavingMap(true);
    try {
      const res = await api.put(`/api/datasets/${selectedDs.id}/mapping`, { mapping: mappingDraft });
      const updated = {
        ...selectedDs,
        validation: res.data.validation,
        column_mapping: res.data.column_mapping,
        quality_score: res.data.validation.quality_score,
      };
      setSelectedDs(updated);
      notify(`Column mapping saved! New Quality Score: ${updated.quality_score}%`);
      await load();
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setSavingMap(false);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await api.delete(`/api/datasets/${id}`);
      if (selectedDs?.id === id) setSelectedDs(null);
      notify('Dataset removed.');
      await load();
      await refreshBusinesses();
    } catch (err) {
      notify(extractErrorMessage(err));
    }
  };

  if (!activeBusiness) {
    return <EmptyState title="Select a workspace first" description="Go to Businesses to load the Nexora Electronics demo or create a custom workspace." />;
  }

  const allCanonicalFields = selectedDs
    ? [...(selectedDs.validation?.expected_required || []), ...(selectedDs.validation?.expected_optional || [])]
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Dataset Management & Column Mapping"
        subtitle="Upload CSV files with automated validation, quality scoring, duplicate detection, preview, and manual field mapping."
      />

      <div className="card p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-slate-900">Upload CSV Dataset</h3>
          <button type="button" onClick={downloadTemplate} className="btn-secondary text-xs">
            <Download className="h-3.5 w-3.5" /> Download {uploadType} CSV Template
          </button>
        </div>
        <form onSubmit={handleUpload} className="flex flex-wrap items-end gap-3">
          <div className="min-w-[200px]">
            <label className="mb-1 block text-xs font-semibold text-slate-600">Dataset Type</label>
            <select className="input-field" value={uploadType} onChange={(e) => setUploadType(e.target.value)}>
              {DATASET_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
            </select>
          </div>
          <div className="min-w-[240px] flex-1">
            <label className="mb-1 block text-xs font-semibold text-slate-600">CSV File (max 15 MB)</label>
            <input type="file" accept=".csv" className="input-field" onChange={(e) => setFile(e.target.files?.[0] || null)} required />
          </div>
          <button type="submit" className="btn-brand" disabled={uploading || !file}>
            <Upload className="h-4 w-4" />
            {uploading ? 'Validating...' : 'Upload & Validate'}
          </button>
        </form>
      </div>

      <div className="card overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3 text-sm font-semibold text-slate-900">
          Workspace Datasets ({datasets.length})
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">File</th>
                <th className="px-4 py-3">Rows × Cols</th>
                <th className="px-4 py-3">Quality Score</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {datasets.map((d) => (
                <tr key={d.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium capitalize text-slate-900">{d.dataset_type}</td>
                  <td className="px-4 py-3 text-slate-600">{d.original_filename}</td>
                  <td className="px-4 py-3 text-slate-600">{d.row_count} × {d.column_count}</td>
                  <td className="px-4 py-3">
                    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${d.quality_score >= 90 ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'}`}>
                      {d.quality_score >= 90 ? <CheckCircle2 className="h-3.5 w-3.5" /> : <AlertTriangle className="h-3.5 w-3.5" />}
                      {d.quality_score}%
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-500">{d.is_sample ? 'Sample Demo' : 'User Upload'}</td>
                  <td className="flex gap-2 px-4 py-3">
                    <button type="button" className="btn-secondary px-2.5 py-1 text-xs" onClick={() => openInspect(d)}>Inspect &amp; Map</button>
                    <button type="button" className="btn-secondary px-2.5 py-1 text-xs text-rose-600" onClick={() => handleDelete(d.id)}>
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
              {datasets.length === 0 && (
                <tr><td colSpan={6} className="px-4 py-8 text-center text-slate-500">No datasets uploaded yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {selectedDs && (
        <div className="card space-y-5 p-5">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold text-slate-900">Data Quality, Manual Mapping &amp; Preview: {selectedDs.original_filename}</h3>
            <button type="button" className="btn-secondary text-xs" onClick={() => setSelectedDs(null)}>Close</button>
          </div>

          {selectedDs.validation?.warnings?.length > 0 && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
              {selectedDs.validation.warnings.map((w: string, i: number) => <div key={i}>• {w}</div>)}
            </div>
          )}

          <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
            <div className="rounded-lg bg-slate-50 p-3"><strong>Missing %:</strong> {selectedDs.validation?.missing_pct ?? 0}%</div>
            <div className="rounded-lg bg-slate-50 p-3"><strong>Duplicates:</strong> {selectedDs.validation?.duplicate_rows ?? 0}</div>
            <div className="rounded-lg bg-slate-50 p-3"><strong>Mapped Fields:</strong> {Object.keys(selectedDs.column_mapping || {}).length}</div>
            <div className="rounded-lg bg-slate-50 p-3"><strong>Quality Score:</strong> {selectedDs.quality_score}%</div>
          </div>

          {/* Interactive Column Mapping */}
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <strong className="text-xs uppercase tracking-wide text-slate-600">Manual Column Mapping</strong>
              <button type="button" onClick={handleSaveMapping} disabled={savingMap} className="btn-primary px-3 py-1.5 text-xs">
                <Save className="h-3.5 w-3.5" /> {savingMap ? 'Saving...' : 'Save Mapping & Re-validate'}
              </button>
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {allCanonicalFields.map((field) => {
                const isReq = (selectedDs.validation?.expected_required || []).includes(field);
                return (
                  <div key={field}>
                    <label className="mb-1 block text-xs font-medium text-slate-700">
                      {field} {isReq && <span className="text-rose-600">*</span>}
                    </label>
                    <select
                      className="input-field py-1.5 text-xs"
                      value={mappingDraft[field] || ''}
                      onChange={(e) => setMappingDraft((prev) => ({ ...prev, [field]: e.target.value }))}
                    >
                      <option value="">— Unmapped —</option>
                      {(selectedDs.validation?.columns || []).map((col: string) => (
                        <option key={col} value={col}>{col}</option>
                      ))}
                    </select>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="overflow-x-auto rounded-lg border border-slate-200">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  {(selectedDs.validation?.columns || []).map((col: string) => <th key={col} className="whitespace-nowrap px-3 py-2">{col}</th>)}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(selectedDs.validation?.preview || []).map((row: Record<string, string>, idx: number) => (
                  <tr key={idx}>
                    {(selectedDs.validation?.columns || []).map((col: string) => <td key={col} className="whitespace-nowrap px-3 py-2 text-slate-600">{row[col]}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
