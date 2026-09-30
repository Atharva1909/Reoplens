import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import MainLayout from './layouts/MainLayout';
import Dashboard from './pages/Dashboard';
import Repository from './pages/Repository';
import Explorer from './pages/Explorer';
import GraphView from './pages/GraphView';
import QueryPage from './pages/QueryPage';
import EntityDetail from './pages/EntityDetail';
import Settings from './pages/Settings';

const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<MainLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="repository" element={<Repository />} />
          <Route path="explorer" element={<Explorer />} />
          <Route path="graph" element={<GraphView />} />
          <Route path="query" element={<QueryPage />} />
          <Route path="entity/:repoId/:entityId" element={<EntityDetail />} />
          <Route path="settings" element={<Settings />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
};

export default App;