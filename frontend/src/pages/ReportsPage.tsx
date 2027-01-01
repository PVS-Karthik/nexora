import React, { useState, useEffect } from 'react';
import { Download, FileText, Printer, Trash2 } from 'lucide-react';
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

  const loadSaved = () => {
    if (!activeBusiness) return;
    api.get(`/api/reports?business_id=${activeBusiness.id}`).then((r) => setSaved(r.data.reports || [])).catch(() => {});
  };

  useEffect(() => {
    loadSaved();
  }, [activeBusiness, latestRun?.id]); // eslint-disable-line react-hooks/exhaustive-deps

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
      loadSaved();
      notify('PDF report downloaded & saved to history!');
    } catch (err) {
      notify(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteSaved = async (id: number) => {
    try {
      await api.delete(`/api/reports/${id}`);
      loadSaved();
      notify('Saved report removed.');
    } catch (err) {
      notify(extractErrorMessage(err));
    }
  };

  const r = latestRun.results || {};
  const ov = r.overview || {};
  const con = r.consumer || {};
  const comp = r.competitor || {};
  const pred = r.predictive || {};
  const mkt = r.marketing || {};
  const fin = r.financial || {};
  const dsSum = r.datasets_summary || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Automated Report Centre"
        subtitle={`Complete 11-section executive report for ${activeBusiness.name} (Run #${latestRun.id})`}
        actions={
          <div className="flex flex-wrap gap-2">
            <button type="button" className="btn-secondary" onClick={() => window.print()}>
              <Printer className="h-4 w-4" /> Print View
            </button>
            <button type="button" className="btn-brand" onClick={handlePdf} disabled={busy}>
              <Download className="h-4 w-4" />
              {busy ? 'Generating PDF...' : 'Download Full PDF Report'}
            </button>
          </div>
        }
      />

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
              <FileText className="h-3.5 w-3.5" /> {label}
            </button>
          ))}
        </div>
      </div>

      {/* Full 11-Section In-Browser Executive Report */}
      <article className="card space-y-6 p-6 text-sm">
        <div className="border-b border-slate-200 pb-4">
          <h2 className="text-2xl font-bold text-slate-900">1. Business Overview — {activeBusiness.name}</h2>
          <p className="mt-1 text-xs text-slate-500">
            Industry: {activeBusiness.industry} · Period: {ov.date_range} · Run #{latestRun.id} · {activeBusiness.is_demo ? 'Fictional Demonstration Data' : 'User Workspace Data'}
          </p>
        </div>

        <section>
          <h3 className="mb-2 text-base font-bold text-slate-900">2. Dataset Summary</h3>
          <div className="flex flex-wrap gap-2 text-xs">
            {dsSum.map((d: any) => (
              <span key={d.dataset_type} className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1">
                <strong className="capitalize">{d.dataset_type}:</strong> {d.row_count} rows (Quality {d.quality_score}%)
              </span>
            ))}
          </div>
        </section>

        <section>
          <h3 className="mb-2 text-base font-bold text-slate-900">3. Key Performance Indicators</h3>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-lg bg-slate-50 p-3"><div className="text-xs text-slate-500">Revenue</div><strong>{formatCurrency(ov.total_revenue)}</strong></div>
            <div className="rounded-lg bg-slate-50 p-3"><div className="text-xs text-slate-500">Orders / Customers</div><strong>{ov.total_orders} / {ov.customer_count}</strong></div>
            <div className="rounded-lg bg-slate-50 p-3"><div className="text-xs text-slate-500">Gross Margin</div><strong>{formatPct(fin.gross_margin_pct)}</strong></div>
            <div className="rounded-lg bg-slate-50 p-3"><div className="text-xs text-slate-500">Satisfaction</div><strong>{con.available ? `${con.satisfaction_index}%` : 'N/A'}</strong></div>
          </div>
        </section>

        <section>
          <h3 className="mb-1 text-base font-bold text-slate-900">4. Consumer Insights</h3>
          <p className="text-slate-600">{con.available ? `${con.total_reviews} reviews analyzed (${con.model_used}). Avg rating ${con.avg_rating}/5. Top complaint: ${con.common_complaints?.[0]?.topic || 'None'}.` : con.reason}</p>
        </section>

        <section>
          <h3 className="mb-1 text-base font-bold text-slate-900">5. Competitor Analysis</h3>
          <p className="text-slate-600">{comp.available ? `${comp.competitor_count} competitors tracked (${comp.competitor_products_count} SKUs). ${(comp.advantages || []).join(' ')} ${(comp.weaknesses || []).join(' ')}` : comp.reason}</p>
        </section>

        <section>
          <h3 className="mb-1 text-base font-bold text-slate-900">6. Sales &amp; Demand Forecast</h3>
          <p className="text-slate-600">{pred.available && pred.forecast?.length ? `Projected ${pred.horizon_months}-month revenue: ${formatCurrency(pred.total_forecast_revenue)} via ${pred.method}. ${pred.metrics ? `Holdout MAPE: ${pred.metrics.mape_pct}%.` : ''}` : (pred.limitation_note || pred.reason)}</p>
        </section>

        <section>
          <h3 className="mb-1 text-base font-bold text-slate-900">7. Marketing Performance</h3>
          <p className="text-slate-600">{mkt.available ? `Spend: ${formatCurrency(mkt.overview.spend)}, Conversions: ${mkt.overview.conversions}, CTR: ${mkt.overview.ctr_pct}%, CVR: ${mkt.overview.cvr_pct}%, Blended ROAS: ${mkt.overview.roas}x.` : mkt.reason}</p>
        </section>

        <section>
          <h3 className="mb-1 text-base font-bold text-slate-900">8. Financial Overview</h3>
          <p className="text-slate-600">{fin.available ? `Gross Profit: ${formatCurrency(fin.gross_profit)} (${formatPct(fin.gross_margin_pct)}). Fixed Costs (OpEx + Marketing): ${formatCurrency(fin.total_fixed_costs)}. Net Profit Estimate: ${formatCurrency(fin.net_profit)}. Break-even Revenue: ${formatCurrency(fin.break_even_revenue)}.` : fin.reason}</p>
        </section>

        <section>
          <h3 className="mb-2 text-base font-bold text-slate-900">9 &amp; 10. Key Findings &amp; Prioritized Recommendations</h3>
          <div className="space-y-2">
            {(latestRun.recommendations || []).map((rec: any, idx: number) => (
              <div key={idx} className="rounded-lg border border-slate-200 p-3">
                <div className="flex items-center gap-2"><PriorityBadge priority={rec.priority} /><strong>{rec.title}</strong></div>
                <p className="mt-1 text-xs text-slate-600">{rec.explanation} — <em>Action: {rec.suggested_action}</em> ({rec.expected_implication})</p>
              </div>
            ))}
          </div>
        </section>

        <section className="border-t border-slate-100 pt-3">
          <h3 className="mb-1 text-xs font-bold uppercase text-slate-500">11. Data Limitations &amp; Disclaimers</h3>
          <p className="text-xs text-slate-500">
            Financial metrics are management estimates derived from uploaded or fictional demonstration datasets, not audited accounting statements. Forecasts are statistical projections excluding external shocks. Competitor data reflects imported/sample datasets only (no live scraping).
          </p>
        </section>
      </article>

      {saved.length > 0 && (
        <div className="card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Saved Report History</h3>
          <div className="space-y-2 text-xs">
            {saved.map((s) => (
              <div key={s.id} className="flex items-center justify-between rounded-md bg-slate-50 px-3 py-2">
                <span className="font-medium text-slate-800">{s.title}</span>
                <div className="flex items-center gap-3">
                  <span className="text-slate-500">{String(s.created_at).slice(0, 19)}</span>
                  <button type="button" onClick={() => handleDeleteSaved(s.id)} className="text-rose-600 hover:underline" aria-label="Delete report">
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
