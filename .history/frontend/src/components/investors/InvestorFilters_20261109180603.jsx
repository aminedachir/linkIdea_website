import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

const SORTS = ['newest', 'oldest', 'budget_asc', 'budget_desc'];
const SECTORS = [
  { slug: 'tech', labelKey: 'taxonomy.categories.tech' },
  { slug: 'agri', labelKey: 'taxonomy.categories.agri' },
  { slug: 'health', labelKey: 'taxonomy.categories.health' },
  { slug: 'education', labelKey: 'taxonomy.categories.education' },
  { slug: 'energy', labelKey: 'taxonomy.categories.energy' },
  { slug: 'commerce', labelKey: 'taxonomy.categories.commerce' },
];

export default function InvestorFilters({ initial, onApply }) {
  const { t } = useTranslation();
  const [q, setQ] = useState(initial.q || '');
  const [sector, setSector] = useState(initial.sector || '');
  const [location, setLocation] = useState(initial.location || '');
  const [budgetMin, setBudgetMin] = useState(initial.budget_min || '');
  const [budgetMax, setBudgetMax] = useState(initial.budget_max || '');
  const [sort, setSort] = useState(initial.sort || 'newest');

  // Debounce text search so typing doesn't hammer the API
  useEffect(() => {
    const id = setTimeout(() => {
      if (q !== (initial.q || '')) onApply({ q, sector, location, budget_min: budgetMin, budget_max: budgetMax, sort });
    }, 400);
    return () => clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q]);

  const submit = (e) => {
    if (e) e.preventDefault();
    onApply({ q, sector, location, budget_min: budgetMin, budget_max: budgetMax, sort });
  };

  const clear = () => {
    setQ(''); setSector(''); setLocation(''); setBudgetMin(''); setBudgetMax(''); setSort('newest');
    onApply({ q: '', sector: '', location: '', budget_min: '', budget_max: '', sort: 'newest' });
  };

  const fieldCls = 'w-full rounded-lg border border-brand-mist bg-white px-3 py-2 text-sm outline-none focus:border-brand focus:ring-2 focus:ring-brand/20';

  return (
    <form onSubmit={submit} className="mt-6 grid grid-cols-1 gap-3 rounded-2xl border border-brand-mist bg-white p-4 shadow-soft sm:grid-cols-2 lg:grid-cols-4">
      <div className="sm:col-span-2 lg:col-span-2">
        <label className="mb-1 block text-xs font-medium text-brand-muted">{t('investors.filters.q')}</label>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('investors.filters.qPlaceholder')} className={fieldCls} />
      </div>
      <div>
        <label className="mb-1 block text-xs font-medium text-brand-muted">{t('investors.filters.sector')}</label>
        <select value={sector} onChange={(e) => { setSector(e.target.value); onApply({ q, sector: e.target.value, location, budget_min: budgetMin, budget_max: budgetMax, sort }); }} className={fieldCls}>
          <option value="">{t('investors.filters.allSectors')}</option>
          {SECTORS.map((s) => <option key={s.slug} value={s.slug}>{t(s.labelKey)}</option>)}
        </select>
      </div>
      <div>
        <label className="mb-1 block text-xs font-medium text-brand-muted">{t('investors.filters.location')}</label>
        <input value={location} onChange={(e) => setLocation(e.target.value)} placeholder={t('investors.filters.locationPlaceholder')} className={fieldCls} />
      </div>
      <div>
        <label className="mb-1 block text-xs font-medium text-brand-muted">{t('investors.filters.budgetMin')}</label>
        <input inputMode="decimal" value={budgetMin} onChange={(e) => setBudgetMin(e.target.value)} className={fieldCls} />
      </div>
      <div>
        <label className="mb-1 block text-xs font-medium text-brand-muted">{t('investors.filters.budgetMax')}</label>
        <input inputMode="decimal" value={budgetMax} onChange={(e) => setBudgetMax(e.target.value)} className={fieldCls} />
      </div>
      <div>
        <label className="mb-1 block text-xs font-medium text-brand-muted">{t('investors.filters.sort')}</label>
        <select value={sort} onChange={(e) => { setSort(e.target.value); onApply({ q, sector, location, budget_min: budgetMin, budget_max: budgetMax, sort: e.target.value }); }} className={fieldCls}>
          {SORTS.map((s) => <option key={s} value={s}>{t(`investors.sorts.${s}`)}</option>)}
        </select>
      </div>
      <div className="flex items-end gap-2 sm:col-span-2 lg:col-span-1">
        <button type="submit" className="flex-1 rounded-lg bg-brand px-3 py-2 text-sm font-semibold text-white hover:bg-brand-deep">
          {t('investors.filters.apply')}
        </button>
        <button type="button" onClick={clear} className="rounded-lg border border-brand-mist px-3 py-2 text-sm font-medium text-brand-ink hover:border-brand">
          {t('investors.filters.clear')}
        </button>
      </div>
    </form>
  );
}