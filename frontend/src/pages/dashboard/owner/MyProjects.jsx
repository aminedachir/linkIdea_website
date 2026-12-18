import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import api from '../../../api/client';
import ProjectStatusBadge from '../../../components/projects/ProjectStatusBadge';

const PER_PAGE = 10;

function formatMoney(value, lang) {
  if (value == null) return '—';
  try {
    return new Intl.NumberFormat(lang, { style: 'currency', currency: 'DZD', maximumFractionDigits: 0 }).format(Number(value));
  } catch {
    return `${value} DA`;
  }
}

export default function MyProjects() {
  const { t, i18n } = useTranslation();
  const [items, setItems] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, per_page: PER_PAGE, total: 0, pages: 0 });
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    const params = { page, per_page: PER_PAGE };
    if (status) params.status = status;
    api.get('/projects/mine', { params })
      .then(({ data }) => {
        if (cancelled) return;
        setItems(data.projects || []);
        setPagination(data.pagination || { page, per_page: PER_PAGE, total: 0, pages: 0 });
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err?.response?.data?.error?.message || t('ownerProjects.errors.loadFailed'));
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [page, status, t]);

  return (
    <section className="container-x py-10">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-extrabold text-brand-ink">{t('ownerProjects.list.title')}</h1>
        <Link to="/dashboard/owner/projects/new"
          className="rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white transition hover:bg-brand-deep">
          + {t('ownerProjects.list.new')}
        </Link>
      </div>

      <div className="mt-6 flex flex-wrap items-center gap-2">
        {['', 'pending', 'approved', 'rejected'].map((s) => (
          <button key={s || 'all'}
            onClick={() => { setStatus(s); setPage(1); }}
            className={
              'rounded-full border px-3 py-1.5 text-sm font-medium transition ' +
              (status === s
                ? 'border-brand bg-brand text-white'
                : 'border-brand-mist bg-white text-brand-ink hover:border-brand')
            }>
            {s ? t(`ownerProjects.status.${s}`) : t('ownerProjects.filters.all')}
          </button>
        ))}
      </div>

      {error && (
        <div role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>
      )}

      {loading ? (
        <div className="mt-8 rounded-2xl border border-brand-mist bg-white p-10 text-center text-brand-muted">
          {t('ownerProjects.list.loading')}
        </div>
      ) : items.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-brand-mist bg-white p-10 text-center">
          <p className="text-brand-muted">{t('ownerProjects.list.empty')}</p>
          <Link to="/dashboard/owner/projects/new"
            className="mt-4 inline-block rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-deep">
            {t('ownerProjects.list.new')}
          </Link>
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
                    {p.status === 'rejected' && p.rejection_reason && (
                      <p className="mt-2 rounded-lg bg-red-50 p-2 text-xs text-red-700">
                        {t('ownerProjects.list.reason')}: {p.rejection_reason}
                      </p>
                    )}
                    <div className="mt-2 flex flex-wrap gap-3 text-xs text-brand-muted">
                      <span>{t(`taxonomy.categories.${p.category?.slug}`, p.category?.slug)}</span>
                      <span>·</span>
                      <span>{t(`taxonomy.stages.${p.stage}`, p.stage)}</span>
                      <span>·</span>
                      <span>{formatMoney(p.amount_required, i18n.language)}</span>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <Link to={`/dashboard/owner/projects/${p.id}`}
                      className="rounded-lg border border-brand-mist px-3 py-1.5 text-sm font-medium text-brand-ink hover:border-brand">
                      {t('common.viewDetails')}
                    </Link>
                    {(p.status === 'pending' || p.status === 'rejected') && (
                      <Link to={`/dashboard/owner/projects/${p.id}/edit`}
                        className="rounded-lg bg-brand px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-deep">
                        {t('ownerProjects.list.edit')}
                      </Link>
                    )}
                  </div>
                </div>
              </li>
            ))}
          </ul>

          {pagination.pages > 1 && (
            <div className="mt-6 flex items-center justify-center gap-2">
              <button disabled={page <= 1} onClick={() => setPage((n) => Math.max(1, n - 1))}
                className="rounded-lg border border-brand-mist px-3 py-1.5 text-sm disabled:opacity-40">
                ←
              </button>
              <span className="text-sm text-brand-muted">
                {t('ownerProjects.list.pageOf', { page: pagination.page, pages: pagination.pages })}
              </span>
              <button disabled={page >= pagination.pages} onClick={() => setPage((n) => n + 1)}
                className="rounded-lg border border-brand-mist px-3 py-1.5 text-sm disabled:opacity-40">
                →
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}