import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import api from '../../../api/client';

const PER_PAGE = 15;

const STATUS_STYLES = {
  pending: 'bg-amber-100 text-amber-800',
  accepted: 'bg-green-100 text-green-800',
  declined: 'bg-red-100 text-red-800',
};

export default function Outbox() {
  const { t } = useTranslation();
  const [items, setItems] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, per_page: PER_PAGE, total: 0, pages: 0 });
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const params = { page, per_page: PER_PAGE };
    if (status) params.status = status;
    api.get('/contacts/outbox', { params })
      .then(({ data }) => {
        setItems(data.contacts || []);
        setPagination(data.pagination || { page, per_page: PER_PAGE, total: 0, pages: 0 });
      })
      .catch((err) => setError(err?.response?.data?.error?.message || t('contacts.loadFailed')))
      .finally(() => setLoading(false));
  }, [page, status, t]);

  return (
    <section className="container-x py-10">
      <h1 className="text-2xl font-extrabold text-brand-ink">{t('contacts.outbox.title')}</h1>
      <p className="mt-2 text-sm text-brand-muted">{t('contacts.outbox.subtitle')}</p>

      <div className="mt-6 flex flex-wrap gap-2">
        {['', 'pending', 'accepted', 'declined'].map((s) => (
          <button key={s || 'all'}
            onClick={() => { setStatus(s); setPage(1); }}
            className={
              'rounded-full border px-3 py-1.5 text-sm font-medium transition ' +
              (status === s
                ? 'border-brand bg-brand text-white'
                : 'border-brand-mist bg-white text-brand-ink hover:border-brand')
            }>
            {s ? t(`contacts.status.${s}`) : t('contacts.all')}
          </button>
        ))}
      </div>

      {error && <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      {loading ? (
        <div className="mt-8 rounded-2xl border border-brand-mist bg-white p-10 text-center text-brand-muted">{t('contacts.loading')}</div>
      ) : items.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-brand-mist bg-white p-10 text-center">
          <p className="text-brand-muted">{t('contacts.outbox.empty')}</p>
          <Link to="/projects" className="mt-4 inline-block rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-deep">
            {t('investorSaved.explore')}
          </Link>
        </div>
      ) : (
        <>
          <ul className="mt-6 space-y-3">
            {items.map((c) => (
              <li key={c.id} className="rounded-2xl border border-brand-mist bg-white p-5 shadow-soft">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-brand-ink">{c.recipient_name}</span>
                      <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${STATUS_STYLES[c.status] || STATUS_STYLES.pending}`}>
                        {t(`contacts.status.${c.status}`)}
                      </span>
                    </div>
                    {c.project_title && (
                      <p className="mt-1 text-sm text-brand-muted">
                        {t('contacts.aboutProject')}: <Link to={`/projects/${c.project_id}`} className="text-brand hover:underline">{c.project_title}</Link>
                      </p>
                    )}
                    <p className="mt-2 whitespace-pre-line text-sm text-brand-ink">{c.message}</p>
                    <p className="mt-2 text-xs text-brand-muted">{new Date(c.created_at).toLocaleDateString()}</p>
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