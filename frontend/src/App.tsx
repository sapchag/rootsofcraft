import { Route, Routes } from 'react-router-dom';
import { Header } from './components/Header';
import { CatalogPage } from './pages/CatalogPage';
import { ProgramPage } from './pages/ProgramPage';
import { MatchPage } from './pages/MatchPage';
import { ChatPage } from './pages/ChatPage';
import { ReturnPage } from './pages/ReturnPage';
import { ReportPage } from './pages/ReportPage';
import { LoginPage } from './pages/LoginPage';
import { AdminPage } from './pages/AdminPage';
import { useAuth } from './hooks/useAuth';

export default function App() {
  useAuth();
  return (
    <>
      <Header />
      <main>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<CatalogPage />} />
          <Route path="/programs/:id" element={<ProgramPage />} />
          <Route path="/programs/:id/materials" element={<ReturnPage />} />
          <Route path="/match" element={<MatchPage />} />
          <Route path="/chat" element={<ChatPage />} />
          <Route path="/report" element={<ReportPage />} />
          <Route path="/admin" element={<AdminPage />} />
        </Routes>
      </main>
    </>
  );
}