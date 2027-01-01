import React, { useState } from 'react';
import { Send, Bot } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { api } from '../lib/api';
import { extractErrorMessage } from '../lib/format';
import { EmptyState, PageHeader } from '../components/Ui';

interface Message {
  role: 'user' | 'assistant';
  text: string;
  meta?: string;
}

const SUGGESTIONS = [
  'What were the best-performing products?',
  'Why did revenue decline?',
  'Which category generated the most revenue?',
  'What are the most common customer complaints?',
  'Which marketing campaign performed best?',
  'What is the forecast for the next three months?',
  'What should the business investigate first?',
  'Show financial profitability and break-even',
];

export const ChatPage: React.FC = () => {
  const { activeBusiness, latestRun } = useWorkspace();
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      text: 'Ask me any question about your analyzed workspace. Every numerical answer is pulled directly from backend calculations — no hallucinated figures.',
      meta: 'Grounded Rule-Based BI Engine',
    },
  ]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);

  const ask = async (question: string) => {
    if (!activeBusiness || !question.trim()) return;
    setMessages((prev) => [...prev, { role: 'user', text: question }]);
    setInput('');
    setBusy(true);
    try {
      const res = await api.post('/api/chat', {
        business_id: activeBusiness.id,
        analysis_run_id: latestRun?.id,
        question,
      });
      const d = res.data;
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: d.answer,
          meta: `${d.source} · ${d.date_range}${d.is_estimate ? ' · Contains Estimate' : ''}`,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [...prev, { role: 'assistant', text: extractErrorMessage(err) }]);
    } finally {
      setBusy(false);
    }
  };

  if (!activeBusiness || !latestRun) {
    return (
      <div>
        <PageHeader title="BI Chat Assistant" subtitle="Data-grounded Q&A powered by your analyzed datasets." />
        <EmptyState title="Analysis required" description="Load the demo workspace or run a complete analysis so the assistant has verified data to query." />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Business Intelligence Chat Assistant" subtitle={`Grounded in ${activeBusiness.name} · Run #${latestRun.id}`} />

      <div className="flex flex-wrap gap-2">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => ask(s)}
            className="rounded-full border border-slate-300 bg-white px-3 py-1 text-xs font-medium text-slate-700 transition hover:border-blue-500 hover:text-blue-600"
          >
            {s}
          </button>
        ))}
      </div>

      <div className="card flex h-[500px] flex-col overflow-hidden">
        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[82%] rounded-xl px-4 py-3 text-sm leading-relaxed whitespace-pre-line ${
                  m.role === 'user' ? 'bg-slate-900 text-white' : 'border border-slate-200 bg-slate-50 text-slate-800'
                }`}
              >
                {m.role === 'assistant' && (
                  <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold text-blue-600">
                    <Bot className="h-3.5 w-3.5" /> NEXORA Assistant
                  </div>
                )}
                {m.text}
                {m.meta && <div className="mt-2 border-t border-slate-200/80 pt-1 text-[10px] text-slate-500">Evidence: {m.meta}</div>}
              </div>
            </div>
          ))}
          {busy && <div className="text-xs text-slate-400">Querying analyzed metrics...</div>}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask(input);
          }}
          className="flex gap-2 border-t border-slate-200 bg-white p-3"
        >
          <input
            className="input-field flex-1"
            placeholder="Ask about revenue, products, complaints, ROAS, forecasts..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={busy}
          />
          <button type="submit" disabled={busy || !input.trim()} className="btn-brand">
            <Send className="h-4 w-4" />
            Ask
          </button>
        </form>
      </div>
    </div>
  );
};
