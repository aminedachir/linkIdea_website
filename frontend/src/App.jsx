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
import Inbox from './pages/dashboard/owner/Inbox';
import SavedProjects from './pages/dashboard/investor/SavedProjects';
import Outbox from './pages/dashboard/investor/Outbox';
import AdminProjects from './pages/admin/AdminProjects';
import AdminProjectDetail from './pages/admin/AdminProjectDetail';
import AdminUsers from './pages/admin/AdminUsers';
import ProjectsList from './pages/projects/ProjectsList';
import ProjectDetail from './pages/projects/ProjectDetail';
import InvestorsList from './pages/investors/InvestorsList';
import InvestorDetail from './pages/investors/InvestorDetail';

export default function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route index element={<Home />} />
        <Route path="login" element={<Login />} />
        <Route path="register/investor" element={<RegisterInvestor />} />
        <Route path="register/owner" element={<RegisterOwner />} />

        <Route path="projects" element={<ProjectsList />} />
        <Route path="projects/:id" element={<ProjectDetail />} />
        <Route path="investors" element={<InvestorsList />} />
        <Route path="investors/:id" element={<InvestorDetail />} />

        <Route element={<ProtectedRoute />}>
          <Route path="dashboard" element={<DashboardHome />} />

          <Route element={<RoleRoute roles={['owner']} />}>
            <Route path="dashboard/owner/projects" element={<MyProjects />} />
            <Route path="dashboard/owner/projects/new" element={<ProjectForm />} />
            <Route path="dashboard/owner/projects/:id" element={<OwnerProjectDetail />} />
            <Route path="dashboard/owner/projects/:id/edit" element={<ProjectForm />} />
            <Route path="dashboard/owner/contacts" element={<Inbox />} />
          </Route>

          <Route element={<RoleRoute roles={['investor']} />}>
            <Route path="dashboard/investor/saved" element={<SavedProjects />} />
            <Route path="dashboard/investor/contacts" element={<Outbox />} />
          </Route>

          <Route element={<RoleRoute roles={['admin']} />}>
            <Route path="admin/projects" element={<AdminProjects />} />
            <Route path="admin/projects/:id" element={<AdminProjectDetail />} />
            <Route path="admin/users" element={<AdminUsers />} />
          </Route>
        </Route>

        <Route path="articles/:id" element={<PendingPage />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}