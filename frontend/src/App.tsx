import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { WorkspaceProvider } from './context/WorkspaceContext';
import { LiveStreamProvider } from './context/LiveStreamContext';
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
import { GlobalDiscoveryPage } from './pages/GlobalDiscoveryPage';
import { CompanyProfilePage } from './pages/CompanyProfilePage';
import { ActivityMonitorPage } from './pages/ActivityMonitorPage';
import { CompareCompaniesPage } from './pages/CompareCompaniesPage';
import { WatchlistsPage } from './pages/WatchlistsPage';
import { ProvidersPage } from './pages/ProvidersPage';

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
        <LiveStreamProvider>
          <BrowserRouter basename={import.meta.env.BASE_URL} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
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
              <Route path="/global/discover" element={<ProtectedLayout><GlobalDiscoveryPage /></ProtectedLayout>} />
              <Route path="/global/companies/:id" element={<ProtectedLayout><CompanyProfilePage /></ProtectedLayout>} />
              <Route path="/global/activity" element={<ProtectedLayout><ActivityMonitorPage /></ProtectedLayout>} />
              <Route path="/global/compare" element={<ProtectedLayout><CompareCompaniesPage /></ProtectedLayout>} />
              <Route path="/global/watchlists" element={<ProtectedLayout><WatchlistsPage /></ProtectedLayout>} />
              <Route path="/global/providers" element={<ProtectedLayout><ProvidersPage /></ProtectedLayout>} />
              <Route path="/settings" element={<ProtectedLayout><SettingsPage /></ProtectedLayout>} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </LiveStreamProvider>
      </WorkspaceProvider>
    </AuthProvider>
  );
}
