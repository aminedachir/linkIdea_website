import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth, ROLE } from '../../context/AuthContext';

function ComingSoon() {
  const { t } = useTranslation();
  return (
    <span className="ms-2 inline-block rounded-full bg-brand-mist px-2 py-0.5 text-xs font-medium text-brand-deep">
      {t('dashboard.comingSoon')}
    </span>
  );
}

function ActionCard({ title, description, to, disabled, soon }) {
  const inner = (
    <div
      className={
        'flex h-full flex-col justify-between rounded-2xl border border-brand-mist bg-white p-6 shadow-soft transition ' +
        (disabled ? 'cursor-not-allowed opacity-70' : 'hover:-translate-y-0.5 hover:shadow-lift')
      }
    >
      <div>
        <div className="flex items-start justify-between gap-2">
          <h3 className="text-lg font-bold text-brand-ink">{title}</h3>
          {soon && <ComingSoon />}
        </div>
        <p className="mt-2 text-sm text-brand-muted">{description}</p>
      </div>
      {!disabled && to && (
        <span className="mt-4 inline-flex items-center text-sm font-semibold text-brand">
          {/* eslint-disable-next-line react/jsx-no-undef */}
          <span aria-hidden="true">→</span>
        </span>
      )}
    </div>
  );

  if (!disabled && to) {
    return <Link to={to} className="block h-full">{inner}</Link>;
  }
  return <div className="block h-full">{inner}</div>;
}

function OwnerDashboard() {
  const { t } = useTranslation();
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      <ActionCard
        title={t('dashboard.owner.myProjects')}
        description={t('dashboard.owner.myProjectsDesc')}
        disabled
        soon
      />
      <ActionCard
        title={t('dashboard.owner.addProject')}
        description={t('dashboard.owner.addProjectDesc')}
        disabled
        soon
      />
    </div>
  );
}

function InvestorDashboard() {
  const { t } = useTranslation();
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      <ActionCard
        title={t('dashboard.investor.savedProjects')}
        description={t('dashboard.investor.savedProjectsDesc')}
        to="/projects"
        soon
      />
      <ActionCard
        title={t('dashboard.investor.exploreProjects')}
        description={t('dashboard.investor.exploreProjectsDesc')}
        to="/projects"
      />
    </div>
  );
}

function AdminDashboard() {
  const { t } = useTranslation();
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      <ActionCard
        title={t('dashboard.admin.manageProjects')}
        description={t('dashboard.admin.manageProjectsDesc')}
        disabled
        soon
      />
      <ActionCard
        title={t('dashboard.admin.manageUsers')}
        description={t('dashboard.admin.manageUsersDesc')}
        to="/dashboard"
        soon
      />
    </div>
  );
}

export default function DashboardHome() {
  const { t } = useTranslation();
  const { user, logout } = useAuth();

  const roleLabel = user?.role ? t(`dashboard.roles.${user.role}`, user.role) : '';

  return (
    <section className="container-x py-12">
      <div className="rounded-3xl bg-brand-gradient p-8 text-white shadow-lift sm:p-10">
        <p className="text-sm opacity-80">{t('dashboard.greeting')}</p>
        <h1 className="mt-1 text-3xl font-extrabold sm:text-4xl">{user?.full_name || ''}</h1>
        {roleLabel && (
          <span className="mt-3 inline-block rounded-full bg-white/15 px-3 py-1 text-sm">
            {roleLabel}
          </span>
        )}
        <div className="mt-6 flex flex-wrap gap-3">
          <button
            type="button"
            onClick={logout}
            className="rounded-lg bg-white/15 px-4 py-2 text-sm font-semibold text-white backdrop-blur transition hover:bg-white/25"
          >
            {t('nav.logout')}
          </button>
        </div>
      </div>

      <div className="mt-8">
        {user?.role === ROLE.OWNER && <OwnerDashboard />}
        {user?.role === ROLE.INVESTOR && <InvestorDashboard />}
        {user?.role === ROLE.ADMIN && <AdminDashboard />}
        {!user?.role && (
          <p className="text-brand-muted">{t('dashboard.unknownRole')}</p>
        )}
      </div>
    </section>
  );
}