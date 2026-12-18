import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import api from '../../api/client';
import InvestorFilters from '../../components/investors/InvestorFilters';
import { formatNumber } from '../../utils/format';
import { categoryName, toAmount } from '../../utils/project';

const PER_PAGE = 12;

function InvestorCard({ inv, i18n, t }) {
  const sectors = inv.sectors || [];
  const min = toAmount(inv.budget_min);
  const max = toAmount(inv.budget_max);
  return (
    <li className="rounded-2xl border border-brand-mist bg-white p-5 shadow-soft">
      <Link to={`/investors/${inv.id}`} className="block">
        <div className="flex items-center gap-3">
          {inv.avatar_path ? (
            <img src={inv.avatar_path} alt="" className="h-12 w-12 rounded-full object-cover" />
          ) : (
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-brand-mist text-brand-deep font-bold">
              {(inv.full_name || '?').charAt(0)}
            </div>
          )}
          <div className="min-w-0">
            <h2 className="truncate text-lg font-bold text-brand-ink hover:text-brand">{inv.full_name}</h2>
            {inv.title && <p className="truncate text-sm text-brand-muted">{inv.title}</p>}
          </div>
        </div>
        {inv.bio && <p className="mt-3 line-clamp-3 text-sm text-brand-ink/80">{inv.bio}</p>}
        <div className="mt-3 flex flex-wrap gap-1.5">
          {sectors.slice(0, 3).map((s) => (
            <span key={s.id} className="rounded-full bg-brand-mist px-2 py-0.5 text-xs font-medium text-brand-deep">
              {categoryName(s, i18n.language)}
            </span>
          ))}
        </div>
        {inv.location && <p className="mt-2 text-xs text-brand-muted">{inv.location}</p>}
        {(min !== null || max !== null) && (
          <p className="mt-2 text-sm font-semibold text-brand">
            {min !== null && max !== null
              ? `${formatNumber(min, i18n.language)} – ${formatNumber(max, i18n.language)} ${t('common.da')}`
              : min !== null
                ? `${t('investors.from')} ${formatNumber(min, i18n.language)} ${t('common.da')}`
                : `${t('investors.upTo')} ${formatNumber(max, i18n.language)} ${t('common.da')}`}
          </p>
        )}
      </Link>
    </li>
  );
}

export default function InvestorsList() {
  const { t, i18n } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();
  const [items, setItems] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, per_page: PER_PAGE, total: 0, pages: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const page = Number(searchParams.get('page') || 1);
  const q = searchParams.get('q') || '';
  const sector = searchParams.get('sector') || '';
  const location = searchParams.get('location') || '';
  const budgetMin = searchParams.get('budget_min') || '';
  const budgetMax = searchParams.get('budget_max') || '';
  const sort = searchParams.get('sort') || 'newest';

  useEffect(() => {
    setLoading(true);
    setError(null);
    const params = { page, per_page: PER_PAGE, sort };
    if (q) params.q = q;
    if (sector) params.sector = sector;
    if (location) params.location = location;
    if (budgetMin) params.budget_min = budgetMin;
    if (budgetMax) params.budget_max = budgetMax;
    api.get('/investors', { params })
      .then(({ data }) => {
        setItems(data.investors || []);
        setPagination(data.pagination || { page, per_page: PER_PAGE, total: 0, pages: 0 });
      })
      .catch((err) => setError(err?.response?.data?.error?.message || t('investors.errors.load')))
      .finally(() => setLoading(false));
  }, [page, q, sector, location, budgetMin, budgetMax, sort, t]);

  const applyFilters = (next) => {
    const sp = new URLSearchParams(searchParams);
    for (const [key, value] of Object.entries(next)) {
      if (value) sp.set(key, value);
      else sp.delete(key);
    }
    sp.delete('page');
    setSearchParams(sp);
  };

  return (
    <section className="container-x py-10 sm:py-14">
      <h1 className="text-3xl font-extrabold text-brand-ink">{t('investors.list.title')}</h1>
      <p className="mt-2 text-brand-muted">{t('investors.list.subtitle')}</p>

      <InvestorFilters
        initial={{ q, sector, location, budget_min: budgetMin, budget_max: budgetMax, sort }}
        onApply={applyFilters}
      />

      {error && <div className="mt-6 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      {loading ? (
        <div className="mt-8 rounded-2xl border border-brand-mist bg-white p-10 text-center text-brand-muted">
          {t('investors.loading')}
        </div>
      ) : items.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-brand-mist bg-white p-10 text-center text-brand-muted">
          {t('investors.list.empty')}
        </div>
      ) : (
        <>
          <ul className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {items.map((inv) => <InvestorCard key={inv.id} inv={inv} i18n={i18n} t={t} />)}
          </ul>

          {pagination.pages > 1 && (
            <div className="mt-8 flex items-center justify-center gap-2">
              <button
                disabled={page <= 1}
                onClick={() => { const sp = new URLSearchParams(searchParams); sp.set('page', String(page - 1)); setSearchParams(sp); }}
                className="rounded-lg border border-brand-mist px-3 py-1.5 text-sm disabled:opacity-40"
              >←</button>
              <span className="text-sm text-brand-muted">
                {t('ownerProjects.list.pageOf', { page: pagination.page, pages: pagination.pages })}
              </span>
              <button
                disabled={page >= pagination.pages}
                onClick={() => { const sp = new URLSearchParams(searchParams); sp.set('page', String(page + 1)); setSearchParams(sp); }}
                className="rounded-lg border border-brand-mist px-3 py-1.5 text-sm disabled:opacity-40"
              >→</button>
            </div>
          )}
        </>
      )}
    </section>
  );
}