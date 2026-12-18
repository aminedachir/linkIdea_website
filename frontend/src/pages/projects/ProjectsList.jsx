import { useCallback, useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import api from '../../api/client';
import ProjectListCard from '../../components/cards/ProjectListCard';
import ProjectFilters from './ProjectFilters';
import { formatNumber } from '../../utils/format';

const PER_PAGE = 9;
const FILTER_KEYS = ['q', 'category', 'stage', 'location', 'amount_min', 'amount_max'];

function readValues(params) {
  const values = { sort: params.get('sort') || 'newest' };
  FILTER_KEYS.forEach((k) => { values[k] = params.get(k) || ''; });
  return values;
}

function readPage(params) {
  const n = Number.parseInt(params.get('page') || '1', 10);
  return Number.isFinite(n) && n >= 1 ? n : 1;
}

export default function ProjectsList() {
  const { t, i18n } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();
  const values = useMemo(() => readValues(searchParams), [searchParams]);
  const page = readPage(searchParams);

  const [categories, setCategories] = useState([]);
  const [projects, setProjects] = useState([]);
  const [pagination, setPagination] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  // Categories feed the filter dropdown. A failure only leaves the dropdown empty.
  useEffect(() => {
    const controller = new AbortController();
    api.get('/categories', { signal: controller.signal })
      .then(({ data }) => setCategories(data.categories || []))
      .catch(() => {});
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const params = { page, per_page: PER_PAGE, sort: values.sort };
    FILTER_KEYS.forEach((k) => { if (values[k]) params[k] = values[k]; });

    setLoading(true);
    setError(null);
    api.get('/projects', { params, signal: controller.signal })
      .then(({ data }) => {
        setProjects(data.projects || []);
        setPagination(data.pagination || null);
        setLoading(false);
      })
      .catch((err) => {
        if (controller.signal.aborted || err?.code === 'ERR_CANCELED') return;
        const status = err?.response?.status;
        setError(status === 422 ? 'validation' : 'network');
        setProjects([]);
        setPagination(null);
        setLoading(false);
      });
    return () => controller.abort();
  }, [values, page, reloadKey]);

  const updateParams = useCallback((patch, { keepPage = false } = {}) => {
    setSearchParams((prev) => {
      const next = new URLSearchParams(prev);
      Object.entries(patch).forEach(([k, v]) => {
        if (v === '' || v === null || v === undefined || (k === 'sort' && v === 'newest')) next.delete(k);
        else next.set(k, v);
      });
      if (!keepPage) next.delete('page');
      return next;
    }, { replace: true });
  }, [setSearchParams]);

  const hasActive = FILTER_KEYS.some((k) => values[k]) || values.sort !== 'newest';
  const reset = () => setSearchParams({}, { replace: true });
  const goToPage = (p) => updateParams({ page: p > 1 ? String(p) : '' }, { keepPage: true });

  const pages = pagination?.pages || 0;
  const total = pagination?.total ?? 0;

  return (
    <section className="container-x py-12 sm:py-16">
      <header className="mb-8 max-w-2xl">
        <h1 className="text-3xl font-extrabold sm:text-4xl rtl:leading-[1.35]">{t('projects.title')}</h1>
        <p className="mt-3 text-lg text-brand-muted">{t('projects.subtitle')}</p>
      </header>

      <ProjectFilters values={values} categories={categories} onChange={updateParams} onReset={reset} hasActive={hasActive} />

      <div className="mt-8" aria-live="polite">
        {!loading && !error && (
          <p className="mb-4 text-sm text-brand-muted">{t('projects.resultsCount', { formatted: formatNumber(total, i18n.language) })}</p>
        )}

        {error && (
          <div role="alert" className="rounded-2xl bg-red-50 p-6 text-red-700">
            <p>{t(error === 'validation' ? 'projects.errors.validation' : 'projects.errors.network')}</p>
            <button
              type="button"
              onClick={() => setReloadKey((k) => k + 1)}
              className="mt-3 rounded-lg bg-white px-4 py-2 text-sm font-bold text-red-700 shadow-soft hover:bg-red-100"
            >
              {t('projects.retry')}
            </button>
          </div>
        )}

        {loading && (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3" role="status" aria-label={t('projects.loading')}>
            {Array.from({ length: 6 }, (_, i) => (
              <div key={i} className="h-96 animate-pulse rounded-3xl bg-white shadow-soft" />
            ))}
          </div>
        )}

        {!loading && !error && projects.length === 0 && (
          <div className="rounded-2xl bg-white p-10 text-center shadow-soft">
            <h2 className="text-xl font-extrabold">{t('projects.empty.title')}</h2>
            <p className="mt-2 text-brand-muted">{t(hasActive ? 'projects.empty.filtered' : 'projects.empty.none')}</p>
            {hasActive && (
              <button type="button" onClick={reset} className="mt-4 font-bold text-brand hover:text-brand-deep">
                {t('projects.filters.reset')}
              </button>
            )}
          </div>
        )}

        {!loading && !error && projects.length > 0 && (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {projects.map((p) => <ProjectListCard key={p.id} project={p} />)}
          </div>
        )}
      </div>

      {!loading && !error && pages > 1 && (
        <nav aria-label={t('projects.pagination.label')} className="mt-10 flex items-center justify-center gap-3">
          <button
            type="button"
            onClick={() => goToPage(page - 1)}
            disabled={page <= 1}
            className="inline-flex items-center gap-1 rounded-lg border border-brand/30 bg-white px-4 py-2 font-bold text-brand-deep hover:bg-brand-mist disabled:opacity-50"
          >
            <ChevronLeft aria-hidden="true" className="h-4 w-4 rtl:rotate-180" />
            {t('projects.pagination.prev')}
          </button>
          <span className="text-sm text-brand-muted">
            {t('projects.pagination.status', { page: formatNumber(page, i18n.language), pages: formatNumber(pages, i18n.language) })}
          </span>
          <button
            type="button"
            onClick={() => goToPage(page + 1)}
            disabled={page >= pages}
            className="inline-flex items-center gap-1 rounded-lg border border-brand/30 bg-white px-4 py-2 font-bold text-brand-deep hover:bg-brand-mist disabled:opacity-50"
          >
            {t('projects.pagination.next')}
            <ChevronRight aria-hidden="true" className="h-4 w-4 rtl:rotate-180" />
          </button>
        </nav>
      )}
    </section>
  );
}
