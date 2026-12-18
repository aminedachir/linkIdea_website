import { Routes, Route } from 'react-router-dom';
import MainLayout from './components/layout/MainLayout';
import Home from './pages/Home';
import PendingPage from './pages/PendingPage';
import NotFound from './pages/NotFound';

export default function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route index element={<Home />} />
        {/* Built in later phases: auth (2), listings and details (3) */}
        <Route path="login" element={<PendingPage />} />
        <Route path="register/investor" element={<PendingPage />} />
        <Route path="register/owner" element={<PendingPage />} />
        <Route path="projects" element={<PendingPage />} />
        <Route path="projects/:id" element={<PendingPage />} />
        <Route path="investors" element={<PendingPage />} />
        <Route path="investors/:id" element={<PendingPage />} />
        <Route path="articles/:id" element={<PendingPage />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
