import { Routes, Route } from 'react-router-dom';
import MainLayout from './components/layout/MainLayout';
import Home from './pages/Home';
import PendingPage from './pages/PendingPage';
import NotFound from './pages/NotFound';
import Login from './pages/auth/Login';
import RegisterInvestor from './pages/auth/RegisterInvestor';
import RegisterOwner from './pages/auth/RegisterOwner';
import DashboardHome from './pages/dashboard/DashboardHome';
import ProtectedRoute from './components/auth/ProtectedRoute';

export default function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route index element={<Home />} />
        {/* Built in later phases: auth (2), listings and details (3) */}
        <Route path="login" element={<Login />} />
        <Route path="register/investor" element={<RegisterInvestor />} />
        <Route path="register/owner" element={<RegisterOwner />} />

        {/* Protected: requires authentication */}
        <Route element={<ProtectedRoute />}>
          <Route path="dashboard" element={<DashboardHome />} />
        </Route>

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