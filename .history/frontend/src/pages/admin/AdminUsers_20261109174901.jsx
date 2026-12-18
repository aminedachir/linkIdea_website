import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import api from '../../api/client';
import AdminTabs from '../../components/admin/AdminTabs';

const PER_PAGE = 15;
const ROLES = ['investor', 'owner', 'admin'];

export default function AdminUsers() {
  const { t } = useTranslation();
  const [items, setItems] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, per_page: PER_PAGE, total: 0, pages: 0 });
  const [role, setRole] = useState('');
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [acting, setActing] = useState({});

  const load = () => {
    setLoading(true);
    setError(null);
    const params = { page, per_page: PER_PAGE };
    if (role) params.role = role;
    if (q.trim()) params.q = q.trim();
    api.get('/admin/users', { params })
      .then(({ data }) => {
        setItems(data.users || []);
        setPagination(data.pagination || { page, per_page: PER_PAGE, total: 0, pages: 0 });
      })
      .catch((err) => setError(err?.response?.data?.error?.message || t('admin.users.loadFailed')))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [page, role]);

  const toggle = async (user) => {
    const action = user.is_active ? 'deactivate' : 'activate';
    setActing((a) => ({ ...a, [user.id]: action }));
    try {
      await api.post(`/admin/users/${user.id}/${action}`);
      load();
    } catch (err) {
      alert(err?.response?.data?.error?.message || t('admin.users.actionFailed'));
    } finally {
      setActing((a) => { const n = { ...a }; delete n[user.id]; return n; });
    }
  };

  return (
    <section className="container-x py-10">
      <h1 className="text-2xl font-extrabold text-brand-ink">{t('admin.title')}</h1>
      <AdminTabs />

      <div className="flex flex-wrap items-center gap-2">
        <select value={role} onChange={(e) => { setRole(e.target.value); setPage(1); }}
          className="rounded-lg border border-brand-mist bg-white px-3 py-1.5 text-sm">
          <option value="">{t('admin.users.allRoles')}</option>
          {ROLES.map((r) => <option key={r} value={r}>{t(`dashboard.roles.${r}`)}</option>)}
        </select>
        <div className="ms-auto flex gap-2">
          <input value={q} onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter') { setPage(1); load(); } }}
            placeholder={t('admin.users.search')}
            className="rounded-lg border border-brand-mist bg-white px-3 py-1.5 text-sm" />
          <button onClick={() => { setPage(1); load(); }}
            className="rounded-lg bg-brand px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-deep">
            {t('admin.users.searchBtn')}
          </button>
        </div>
      </div>

      {error && <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      {loading ? (
        <div className="mt-8 rounded-2xl border border-brand-mist bg-white p-10 text-center text-brand-muted">
          {t('admin.users.loading')}
        </div>
      ) : items.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-brand-mist bg-white p-10 text-center text-brand-muted">
          {t('admin.users.empty')}
        </div>
      ) : (
        <>
          <div className="mt-6 overflow-hidden rounded-2xl border border-brand-mist bg-white shadow-soft">
            <table className="w-full text-sm">
              <thead className="bg-brand-mist text-left text-brand-ink">
                <tr>
                  <th className="px-4 py-3">{t('admin.users.name')}</th>
                  <th className="px-4 py-3">{t('admin.users.email')}</th>
                  <th className="px-4 py-3">{t('admin.users.role')}</th>
                  <th className="px-4 py-3">{t('admin.users.status')}</th>
                  <th className="px-4 py-3">{t('admin.users.actions')}</th>
                </tr>
              </thead>
              <tbody>
                {items.map((u) => (
                  <tr key={u.id} className="border-t border-brand-mist">
                    <td className="px-4 py-3 font-medium text-brand-ink">{u.full_name}</td>
                    <td className="px-4 py-3 text-brand-muted">{u.email}</td>
                    <td className="px-4 py-3">{t(`dashboard.roles.${u.role}`, u.role)}</td>
                    <td className="px-4 py-3">
                      {u.is_active ? (
                        <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs font-semibold text-green-800">
                          {t('admin.users.active')}
                        </span>
                      ) : (
                        <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs font-semibold text-gray-700">
                          {t('admin.users.inactive')}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <button onClick={() => toggle(u)} disabled={!!acting[u.id]}
                        className={
                          'rounded-lg px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-60 ' +
                          (u.is_active ? 'bg-red-600 hover:bg-red-700' : 'bg-green-600 hover:bg-green-700')
                        }>
                        {acting[u.id]
                          ? '…'
                          : (u.is_active ? t('admin.users.deactivate') : t('admin.users.activate'))}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {pagination.pages > 1 && (
            <div className="mt-6 flex items-center justify-center gap-2">
              <button disabled={page <= 1} onClick={() => setPage((n) => Math.max(1, n - 1))}
                className="rounded-lg border border-brand-mist px-3 py-1.5 text-sm disabled:opacity-40">←</button>
              <span className="text-sm text-brand-muted">
                {t('ownerProjects.list.pageOf', { page: pagination.page, pages: pagination.pages })}
              </span>
              <button disabled={page >= pagination.pages} onClick={() => setPage((n) => n + 1)}
                className="rounded-lg border border-brand-mist px-3 py-1.5 text-sm disabled:opacity-40">→</button>
            </div>
          )}
        </>
      )}
    </section>
  );
}