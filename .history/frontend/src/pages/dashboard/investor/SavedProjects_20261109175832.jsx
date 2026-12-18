import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import api from '../../../api/client';
import { formatNumber } from '../../../utils/format';
import { categoryName, toAmount } from '../../../utils/project';

const PER_PAGE = 12;

export default function SavedProjects() {
  const { t, i18n } = useTranslation();
  const [items, setItems] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, per_page: PER_PAGE, total: 0, pages: 0 });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [removing, setRemoving] = useState({});

  const load = () => {
    setLoading(true);
    setError(null);
    api.get('/saved', { params: { page, per_page: PER_PAGE } })
      .then(({ data }) => {
        setItems(data.projects || []);
        setPagination(data.pagination || { page, per_page: PER_PAGE, total: 0, pages: 0 });
      })
      .catch((err) => setError(err?.response?.data?.error?.message || t('investorSaved.loadFailed')))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [page]);

  const remove = async (id) => {
    setRemoving((r) => ({ ...r, [id]: true }));
    try {
      await api.delete(`/projects/${id}/save`);
      load();
    } catch (err) {
      alert(err?.response?.data?.error?.message || t('investorSaved.removeFailed'));
    } finally {
      setRemoving((r) => { const n = { ...r }; delete n[id]; return n; });
    }
  };

  return (
    <section className="container-x py-10">
      <h1 className="text-2xl font-extrabold text-brand-ink">{t('investorSaved.title')}</h1>
      <p className="mt-2 text-sm text-brand-muted">{t('investorSaved.subtitle')}</p>

      {error && <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      {loading ? (
        <div className="mt-8 rounded-2xl border border-brand-mist bg-white p-10 text-center text-brand-muted">
          {t('investorSaved.loading')}
        </div>
      ) : items.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-brand-mist bg-white p-10 text-center">
          <p className="text-brand-muted">{t('investorSaved.empty')}</p>
          <Link to="/projects" className="mt-4 inline-block rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-deep">
            {t('investorSaved.explore')}
          </Link>
        </div>
      ) : (
        <>
          <ul className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {items.map((p) => {
              const amount = toAmount(p.amount_required);
              return (
                <li key={p.id} className="rounded-2xl border border-brand-mist bg-white p-5 shadow-soft">
                  <Link to={`/projects/${p.id}`} className="block">
                    <h2 className="line-clamp-2 text-lg font-bold text-brand-ink hover:text-brand">{p.title}</h2>
                  </Link>
                  <p className="mt-1 line-clamp-2 text-sm text-brand-muted">{p.summary}</p>
                  <div className="mt-3 flex flex-wrap gap-2 text-xs text-brand-muted">
                    <span>{categoryName(p.category, i18n.language)}</span>
                    <span>·</span>
                    <span>{t(`taxonomy.stages.${p.stage}`, p.stage)}</span>
                    {amount !== null && (
                      <>
                        <span>·</span>
                        <span>{formatNumber(amount, i18n.language)} {t('common.da')}</span>
                      </>
                    )}
                  </div>
                  <div className="mt-4 flex gap-2">
                    <Link to={`/projects/${p.id}`}
                      className="flex-1 rounded-lg border border-brand-mist py-2 text-center text-sm font-semibold text-brand-ink hover:border-brand">
                      {t('common.viewDetails')}
                    </Link>
                    <button type="button" onClick={() => remove(p.id)} disabled={!!removing[p.id]}
                      className="rounded-lg border border-red-200 px-3 py-2 text-sm font-semibold text-red-700 hover:bg-red-50 disabled:opacity-60">
                      {removing[p.id] ? '…' : t('investorSaved.remove')}
                    </button>
                  </div>
                </li>
              );
            })}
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