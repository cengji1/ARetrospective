/*
 * 文件说明：前端应用总路由组件。
 * 作用：负责组织页面路由、懒加载页面、全局搜索和时间机器上下文。
 */

import React, { Suspense, useCallback, useEffect, useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import PageLoading from './components/common/PageLoading';
import QuickSearch from './components/common/QuickSearch';
import { TimeMachineProvider } from './context/TimeMachineContext';

const HomePage = React.lazy(() => import('./pages/HomePage'));
const ReviewPage = React.lazy(() => import('./pages/ReviewPage'));
const DragonTigerPage = React.lazy(() => import('./pages/DragonTigerPage'));
const AnalysisPage = React.lazy(() => import('./pages/AnalysisPage'));
const MyPage = React.lazy(() => import('./pages/MyPage'));
const NewsNowPage = React.lazy(() => import('./pages/NewsNowPage'));
const ExternalWindPage = React.lazy(() => import('./pages/ExternalWindPage'));
const AuctionPage = React.lazy(() => import('./pages/AuctionPage'));
const AdminPage = React.lazy(() => import('./pages/AdminPage'));
const PerformanceTestPage = React.lazy(() => import('./pages/PerformanceTestPage'));

const App: React.FC = () => {
  const [isSearchOpen, setIsSearchOpen] = useState(false);

  const handleKeyDown = useCallback((event: KeyboardEvent) => {
    if ((event.ctrlKey || event.metaKey) && event.key === 'k') {
      event.preventDefault();
      setIsSearchOpen(true);
    }
  }, []);

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  return (
    <BrowserRouter>
      <TimeMachineProvider>
        <div className="app-root w-full h-screen overflow-hidden">
          <div className="ink-backdrop ink-blob-a" />
          <div className="ink-backdrop ink-blob-b" />
          <div className="ink-backdrop ink-grain" />
          <Suspense fallback={<PageLoading />}>
            <Routes>
              <Route
                path="/"
                element={<HomePage onSearchClick={() => setIsSearchOpen(true)} />}
              />
              <Route
                path="/review"
                element={<ReviewPage onSearchClick={() => setIsSearchOpen(true)} />}
              />
              <Route
                path="/dragon"
                element={<DragonTigerPage onSearchClick={() => setIsSearchOpen(true)} />}
              />
              <Route
                path="/analysis"
                element={<AnalysisPage onSearchClick={() => setIsSearchOpen(true)} />}
              />
              <Route
                path="/my"
                element={<MyPage onSearchClick={() => setIsSearchOpen(true)} />}
              />
              <Route
                path="/newsnow"
                element={<NewsNowPage onSearchClick={() => setIsSearchOpen(true)} />}
              />
              <Route path="/external" element={<ExternalWindPage />} />
              <Route
                path="/auction"
                element={<AuctionPage onSearchClick={() => setIsSearchOpen(true)} />}
              />
              <Route
                path="/admin"
                element={<AdminPage onSearchClick={() => setIsSearchOpen(true)} />}
              />
              <Route
                path="/performance"
                element={<PerformanceTestPage onSearchClick={() => setIsSearchOpen(true)} />}
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>

          <QuickSearch
            isOpen={isSearchOpen}
            onClose={() => setIsSearchOpen(false)}
          />
        </div>
      </TimeMachineProvider>
    </BrowserRouter>
  );
};

export default App;
