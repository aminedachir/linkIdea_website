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
import RoleRoute from './components/auth/RoleRoute';
import MyProjects from './pages/dashboard/owner/MyProjects';
import ProjectForm from './pages/dashboard/owner/ProjectForm';
import OwnerProjectDetail from './pages/dashboard/owner/OwnerProjectDetail';

// Pass 4 — الصفحات العامة للمشاريع
import ProjectsList from './pages/projects/ProjectsList';
import ProjectDetail from './pages/projects/ProjectDetail';

export default function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route index element={<Home />} />
        <Route path="login" element={<Login />} />
        <Route path="register/investor" element={<RegisterInvestor />} />
        <Route path="register/owner" element={<RegisterOwner />} />

        {/* Pass 4: public projects */}
        <Route path="projects" element={<ProjectsList />} />
        <Route path="projects/:id" element={<ProjectDetail />} />

        <Route element={<ProtectedRoute />}>
          <Route path="dashboard" element={<DashboardHome />} />

          {/* Pass 5: owner dashboard */}
          <Route element={<RoleRoute roles={['owner']} />}>
            <Route path="dashboard/owner/projects" element={<MyProjects />} />
            <Route path="dashboard/owner/projects/new" element={<ProjectForm />} />
            <Route path="dashboard/owner/projects/:id" element={<OwnerProjectDetail />} />
            <Route path="dashboard/owner/projects/:id/edit" element={<ProjectForm />} />
          </Route>
        </Route>

        {/* Pending — لم تُبنَ بعد */}
        <Route path="investors" element={<PendingPage />} />
        <Route path="investors/:id" element={<PendingPage />} />
        <Route path="articles/:id" element={<PendingPage />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}