import { Link, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';

export default function AdminTabs() {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const tabs = [
    { to: '/admin/projects', label: t('admin.tabs.projects') },
    { to: '/admin/users', label: t('admin.tabs.users') },
  ];

  return (
    <nav className="mb-6 flex gap-2 border-b border-brand-mist">
      {tabs.map((tab) => {
        const active = pathname === tab.to || pathname.startsWith(tab.to + '/');
        return (
          <Link key={tab.to} to={tab.to}
            className={
              'px-4 py-2 text-sm font-semibold transition border-b-2 -mb-px ' +
              (active
                ? 'border-brand text-brand'
                : 'border-transparent text-brand-muted hover:text-brand-ink')
            }>
            {tab.label}
          </Link>
        );
      })}
    </nav>
  );
}