import React, { useState, useEffect } from 'react';
import { Download, FileText } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { api, downloadBlob } from '../lib/api';
import { extractErrorMessage, formatCurrency, formatPct } from '../lib/format';
import { EmptyState, PageHeader, PriorityBadge } from '../components/Ui';

const CSV_TABLES = [
  ['top_products', 'Top Products'],
  ['categories', 'Category Revenue'],
  ['sentiment_products', 'Product Sentiment'],
  ['competitors', 'Competitor Comparison'],
  ['forecast', 'Sales Forecast'],
  ['marketing_channels', 'Marketing Channels'],
  ['product_profitability', 'Product Profitability'],
  ['recommendations', 'AI Recommendations'],
];

export const ReportsPage: React.FC = () => {
  const { activeBusiness, latestRun, notify } = useWorkspace();
  const [saved, setSaved] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!activeBusiness) return;
    api.get(`/api/reports?business_id=${activeBusiness.id}`).then((r) => setSaved(r.data.reports || [])).catch(() => {});
  }, [activeBusiness, latestRun?.id]);

  if (!activeBusiness || !latestRun) {
    return (
      <div>
        <PageHeader title="Report Centre" subtitle="Download complete PDF executive reports and processed CSV tables." />
        <EmptyState title="No analysis report available" description="Run a Complete Analysis first to generate downloadable PDF & CSV outputs." />
      </div>
    );
  }

  const handlePdf = async () => {
    setBusy(true);
    try {
      await downloadBlob(`/api/reports/pdf/${latestRun.id}`, `nexora-report-run-${latestRun.id}.pdf`);
      await api.post('/api/reports', {
        analysis_run_id: latestRun.id,
        title: `${activeBusiness.name} — Run #${latestRun.id} PDF Report`,
        format: 'pdf',
      });
      const r = await api.get(`/api/reports?business_id=${activeBusiness.id}`);
      setSaved(r.data.reports || []);
      notify('PDF report downloaded & saved to history!');
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const ov = latestRun.results?.overview || {};
  const fin = latestRun.results?.financial || {};
  const con = latestRun.results?.consumer || {};

  return (
    <div className="space-y-6">
      <PageHeader
        title="Automated Report Centre"
        subtitle={`Executive report preview for ${activeBusiness.name} (Run #${latestRun.id})`}
        actions={
          <button type="button" className="btn-brand" onClick={handlePdf} disabled={busy}>
            <Download className="h-4 w-4" />
            {busy ? 'Generating PDF...' : 'Download Full PDF Report'}
          </button>
        }
      />

      {/* CSV Exports */}
      <div className="card p-5">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">Export Processed Tables (CSV)</h3>
        <div className="flex flex-wrap gap-2">
          {CSV_TABLES.map(([key, label]) => (
            <button
              key={key}
              type="button"
              className="btn-secondary text-xs"
              onClick={() => downloadBlob(`/api/reports/csv/${latestRun.id}/${key}`, `nexora-${key}-run-${latestRun.id}.csv`).then(() => notify(`Exported ${label} CSV.`))}
            >
              <FileText className="h-3.5 w-3.5" />
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* In-browser Report Preview */}
      <div className="card p-6 space-y-5">
        <div className="border-b border-slate-200 pb-4">
          <h2 className="text-xl font-bold text-slate-900">NEXORA Executive Report — {activeBusiness.name}</h2>
          <p className="mt-1 text-xs text-slate-500">
            Period: {ov.date_range} · Analysis Run #{latestRun.id} · {activeBusiness.is_demo ? 'Fictional Demonstration Data' : 'User Workspace Data'}
          </p>
        </div>

        <div className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-4">
          <div className="rounded-lg bg-slate-50 p-3"><div className="text-xs text-slate-500">Revenue</div><strong className="text-slate-900">{formatCurrency(ov.total_revenue)}</strong></div>
          <div className="rounded-lg bg-slate-50 p-3"><div className="text-xs text-slate-500">Gross Margin</div><strong className="text-slate-900">{formatPct(fin.gross_margin_pct)}</strong></div>
          <div className="rounded-lg bg-slate-50 p-3"><div className="text-xs text-slate-500">Net Profit Est.</div><strong className="text-slate-900">{formatCurrency(fin.net_profit)}</strong></div>
          <div className="rounded-lg bg-slate-50 p-3"><div className="text-xs text-slate-500">Satisfaction</div><strong className="text-slate-900">{con.available ? `${con.satisfaction_index}%` : 'N/A'}</strong></div>
        </div>

        <div>
          <h3 className="mb-2 text-sm font-semibold text-slate-900">Key Findings &amp; Prioritized Recommendations</h3>
          <div className="space-y-2">
            {(latestRun.recommendations || []).slice(0, 5).map((r: any, idx: number) => (
              <div key={idx} className="rounded-lg border border-slate-200 p-3 text-sm">
                <div className="flex items-center gap-2"><PriorityBadge priority={r.priority} /><strong>{r.title}</strong></div>
                <p className="mt-1 text-xs text-slate-600">{r.explanation} — <em>{r.suggested_action}</em></p>
              </div>
            ))}
          </div>
        </div>

        <p className="border-t border-slate-100 pt-3 text-xs text-slate-400">
          Limitations: Financial outputs are management estimates from uploaded/sample datasets, not audited accounting statements. Forecasts are statistical projections excluding external market shocks.
        </p>
      </div>

      {saved.length > 0 && (
        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Saved Report History</h3>
          <div className="space-y-2 text-xs">
            {saved.map((s) => (
              <div key={s.id} className="flex items-center justify-between rounded-md bg-slate-50 px-3 py-2">
                <span className="font-medium text-slate-800">{s.title}</span>
                <span className="text-slate-500">{String(s.created_at).slice(0, 19)}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
