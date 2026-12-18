import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import api from '../../api/client';
import AdminTabs from '../../components/admin/AdminTabs';
import ProjectStatusBadge from '../../components/projects/ProjectStatusBadge';

const PER_PAGE = 15;

function formatMoney(value, lang) {
  if (value == null) return '—';
  try {
    return new Intl.NumberFormat(lang, { style: 'currency', currency: 'DZD', maximumFractionDigits: 0 }).format(Number(value));
  } catch { return `${value} DA`; }
}

export default function AdminProjects() {
  const { t, i18n } = useTranslation();
  const [items, setItems] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, per_page: PER_PAGE, total: 0, pages: 0 });
  const [status, setStatus] = useState('pending');
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [acting, setActing] = useState({});

  const load = () => {
    setLoading(true);
    setError(null);
    const params = { page, per_page: PER_PAGE, status };
    if (q.trim()) params.q = q.trim();
    api.get('/admin/projects', { params })
      .then(({ data }) => {
        setItems(data.projects || []);
        setPagination(data.pagination || { page, per_page: PER_PAGE, total: 0, pages: 0 });
      })
      .catch((err) => setError(err?.response?.data?.error?.message || t('admin.projects.loadFailed')))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [page, status]);

  const approve = async (id) => {
    setActing((a) => ({ ...a, [id]: 'approve' }));
    try {
      await api.post(`/admin/projects/${id}/approve`);
      load();
    } catch (err) {
      alert(err?.response?.data?.error?.message || t('admin.projects.actionFailed'));
    } finally {
      setActing((a) => { const n = { ...a }; delete n[id]; return n; });
    }
  };

  const reject = async (id) => {
    const reason = window.prompt(t('admin.projects.rejectPrompt'));
    if (reason == null) return;
    if (!reason.trim()) return;
    setActing((a) => ({ ...a, [id]: 'reject' }));
    try {
      await api.post(`/admin/projects/${id}/reject`, { reason: reason.trim() });
      load();
    } catch (err) {
      alert(err?.response?.data?.error?.message || t('admin.projects.actionFailed'));
    } finally {
      setActing((a) => { const n = { ...a }; delete n[id]; return n; });
    }
  };

  return (
    <section className="container-x py-10">
      <h1 className="text-2xl font-extrabold text-brand-ink">{t('admin.title')}</h1>
      <AdminTabs />

      <div className="flex flex-wrap items-center gap-2">
        {['pending', 'approved', 'rejected', 'hidden'].map((s) => (
          <button key={s}
            onClick={() => { setStatus(s); setPage(1); }}
            className={
              'rounded-full border px-3 py-1.5 text-sm font-medium transition ' +
              (status === s
                ? 'border-brand bg-brand text-white'
                : 'border-brand-mist bg-white text-brand-ink hover:border-brand')
            }>
            {t(`ownerProjects.status.${s}`)}
          </button>
        ))}
        <div className="ms-auto flex gap-2">
          <input value={q} onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter') { setPage(1); load(); } }}
            placeholder={t('admin.projects.search')}
            className="rounded-lg border border-brand-mist bg-white px-3 py-1.5 text-sm" />
          <button onClick={() => { setPage(1); load(); }}
            className="rounded-lg bg-brand px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-deep">
            {t('admin.projects.searchBtn')}
          </button>
        </div>
      </div>

      {error && <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      {loading ? (
        <div className="mt-8 rounded-2xl border border-brand-mist bg-white p-10 text-center text-brand-muted">
          {t('admin.projects.loading')}
        </div>
      ) : items.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-brand-mist bg-white p-10 text-center text-brand-muted">
          {t('admin.projects.empty')}
        </div>
      ) : (
        <>
          <ul className="mt-6 space-y-3">
            {items.map((p) => (
              <li key={p.id} className="rounded-2xl border border-brand-mist bg-white p-5 shadow-soft">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="truncate text-lg font-bold text-brand-ink">{p.title}</h2>
                      <ProjectStatusBadge status={p.status} />
                    </div>
                    <p className="mt-1 line-clamp-2 text-sm text-brand-muted">{p.summary}</p>
                    <div className="mt-2 flex flex-wrap gap-3 text-xs text-brand-muted">
                      <span>{p.owner?.full_name}</span>
                      <span>·</span>
                      <span>{t(`taxonomy.categories.${p.category?.slug}`, p.category?.slug)}</span>
                      <span>·</span>
                      <span>{t(`taxonomy.stages.${p.stage}`, p.stage)}</span>
                      <span>·</span>
                      <span>{formatMoney(p.amount_required, i18n.language)}</span>
                    </div>
                    {p.status === 'rejected' && p.rejection_reason && (
                      <p className="mt-2 rounded bg-red-50 px-2 py-1 text-xs text-red-700">
                        {t('admin.projects.reason')}: {p.rejection_reason}
                      </p>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Link to={`/admin/projects/${p.id}`}
                      className="rounded-lg border border-brand-mist px-3 py-1.5 text-sm font-medium text-brand-ink hover:border-brand">
                      {t('common.viewDetails')}
                    </Link>
                    {p.status === 'pending' && (
                      <>
                        <button onClick={() => approve(p.id)} disabled={!!acting[p.id]}
                          className="rounded-lg bg-green-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-green-700 disabled:opacity-60">
                          {acting[p.id] === 'approve' ? '…' : t('admin.projects.approve')}
                        </button>
                        <button onClick={() => reject(p.id)} disabled={!!acting[p.id]}
                          className="rounded-lg bg-red-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-60">
                          {acting[p.id] === 'reject' ? '…' : t('admin.projects.reject')}
                        </button>
                      </>
                    )}
                  </div>
                </div>
              </li>
            ))}
          </ul>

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