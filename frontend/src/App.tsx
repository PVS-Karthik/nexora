import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { WorkspaceProvider } from './context/WorkspaceContext';
import { Layout } from './components/Layout';
import { LoginPage, RegisterPage } from './pages/AuthPages';
import { DashboardPage } from './pages/DashboardPage';
import { BusinessesPage } from './pages/BusinessesPage';
import { DatasetsPage } from './pages/DatasetsPage';
import { ConsumerPage } from './pages/ConsumerPage';
import { CompetitorPage } from './pages/CompetitorPage';
import { PredictivePage } from './pages/PredictivePage';
import { MarketingPage } from './pages/MarketingPage';
import { FinancialPage } from './pages/FinancialPage';
import { DecisionPage } from './pages/DecisionPage';
import { ChatPage } from './pages/ChatPage';
import { ReportsPage } from './pages/ReportsPage';
import { SettingsPage } from './pages/SettingsPage';

const ProtectedLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="flex min-h-screen items-center justify-center text-sm text-slate-500">Loading NEXORA...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <Layout>{children}</Layout>;
};

export default function App() {
  return (
    <AuthProvider>
      <WorkspaceProvider>
        <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/" element={<ProtectedLayout><DashboardPage /></ProtectedLayout>} />
            <Route path="/businesses" element={<ProtectedLayout><BusinessesPage /></ProtectedLayout>} />
            <Route path="/datasets" element={<ProtectedLayout><DatasetsPage /></ProtectedLayout>} />
            <Route path="/consumer" element={<ProtectedLayout><ConsumerPage /></ProtectedLayout>} />
            <Route path="/competitors" element={<ProtectedLayout><CompetitorPage /></ProtectedLayout>} />
            <Route path="/predictive" element={<ProtectedLayout><PredictivePage /></ProtectedLayout>} />
            <Route path="/marketing" element={<ProtectedLayout><MarketingPage /></ProtectedLayout>} />
            <Route path="/financial" element={<ProtectedLayout><FinancialPage /></ProtectedLayout>} />
            <Route path="/decisions" element={<ProtectedLayout><DecisionPage /></ProtectedLayout>} />
            <Route path="/chat" element={<ProtectedLayout><ChatPage /></ProtectedLayout>} />
            <Route path="/reports" element={<ProtectedLayout><ReportsPage /></ProtectedLayout>} />
            <Route path="/settings" element={<ProtectedLayout><SettingsPage /></ProtectedLayout>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </WorkspaceProvider>
    </AuthProvider>
  );
}
