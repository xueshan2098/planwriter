import { useEffect, useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider, Spin } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import ErrorBoundary from './components/shared/ErrorBoundary';
import LoginPage from './pages/Login';
import ChatPage from './pages/Chat';
import TemplatePage from './pages/Template';
import SkillMarketPage from './pages/SkillMarket';
import SettingsPage from './pages/Settings';
import { useAuthStore } from './stores/authStore';

function AuthGuard({ children }: { children: React.ReactNode }) {
  const isAuth = useAuthStore((s) => s.isAuthenticated());
  if (!isAuth) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function AppInit({ children }: { children: React.ReactNode }) {
  const token = useAuthStore((s) => s.token);
  const fetchUser = useAuthStore((s) => s.fetchUser);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (token) {
      fetchUser().finally(() => setReady(true));
    } else {
      setReady(true);
    }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  if (!ready) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh' }}>
        <Spin size="large" />
      </div>
    );
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <ConfigProvider locale={zhCN}>
      <ErrorBoundary>
        <BrowserRouter>
          <AppInit>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/chat" element={<AuthGuard><ChatPage /></AuthGuard>} />
              <Route path="/templates" element={<AuthGuard><TemplatePage /></AuthGuard>} />
              <Route path="/skills" element={<AuthGuard><SkillMarketPage /></AuthGuard>} />
              <Route path="/settings" element={<AuthGuard><SettingsPage /></AuthGuard>} />
              <Route path="*" element={<Navigate to="/chat" replace />} />
            </Routes>
          </AppInit>
        </BrowserRouter>
      </ErrorBoundary>
    </ConfigProvider>
  );
}
