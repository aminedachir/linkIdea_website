import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Search, X } from 'lucide-react';
import { categoryName } from '../../utils/project';

const STAGES = ['idea', 'prototype', 'mvp', 'growth'];
const SORTS = ['newest', 'oldest', 'amount_asc', 'amount_desc'];
const DEBOUNCE_MS = 400;

const inputCls =
  'w-full rounded-lg border border-brand-mist bg-brand-bg px-3 py-2 text-brand-ink outline-none focus:border-brand focus:ring-2 focus:ring-brand/20';
const labelCls = 'mb-1 block text-sm font-medium text-brand-ink';

/**
 * Controlled by the URL: `values` holds the applied filters ({q, category, stage, location,
 * amount_min, amount_max, sort}); `onChange(patch)` merges a patch into them.
 * Free-text and number fields are debounced; selects apply immediately.
 */
export default function ProjectFilters({ values, categories, onChange, onReset, hasActive }) {
  const { t, i18n } = useTranslation();
  const [draft, setDraft] = useState({
    q: values.q, location: values.location, amount_min: values.amount_min, amount_max: values.amount_max,
  });
  const timer = useRef(null);

  // Keep the draft in sync when the URL changes from outside (reset button, back/forward).
  useEffect(() => {
    setDraft({ q: values.q, location: values.location, amount_min: values.amount_min, amount_max: values.amount_max });
  }, [values.q, values.location, values.amount_min, values.amount_max]);

  useEffect(() => () => clearTimeout(timer.current), []);

  const setText = (key) => (e) => {
    const value = e.target.value;
    setDraft((d) => ({ ...d, [key]: value }));
    clearTimeout(timer.current);
    timer.current = setTimeout(() => onChange({ [key]: value.trim() }), DEBOUNCE_MS);
  };

  const setAmount = (key) => (e) => {
    const value = e.target.value;
    setDraft((d) => ({ ...d, [key]: value }));
    clearTimeout(timer.current);
    // Only numeric (non-negative) values reach the API; anything else clears the filter.
    timer.current = setTimeout(() => onChange({ [key]: /^\d+(\.\d{1,2})?$/.test(value.trim()) ? value.trim() : '' }), DEBOUNCE_MS);
  };

  const setSelect = (key) => (e) => onChange({ [key]: e.target.value });

  return (
    <form role="search" onSubmit={(e) => e.preventDefault()} noValidate className="rounded-2xl bg-white p-5 shadow-soft">
      <div className="relative">
        <label htmlFor="pf-q" className="sr-only">{t('projects.filters.search')}</label>
        <Search aria-hidden="true" className="pointer-events-none absolute start-3 top-1/2 h-5 w-5 -translate-y-1/2 text-brand-muted" />
        <input
          id="pf-q"
          type="search"
          value={draft.q}
          onChange={setText('q')}
          maxLength={100}
          placeholder={t('projects.filters.searchPlaceholder')}
          className={`${inputCls} ps-10`}
        />
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label htmlFor="pf-category" className={labelCls}>{t('projects.filters.category')}</label>
          <select id="pf-category" value={values.category} onChange={setSelect('category')} className={inputCls}>
            <option value="">{t('projects.filters.all')}</option>
            {categories.map((c) => (
              <option key={c.id} value={c.slug}>{categoryName(c, i18n.language)}</option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="pf-stage" className={labelCls}>{t('projects.filters.stage')}</label>
          <select id="pf-stage" value={values.stage} onChange={setSelect('stage')} className={inputCls}>
            <option value="">{t('projects.filters.all')}</option>
            {STAGES.map((s) => (
              <option key={s} value={s}>{t(`taxonomy.stages.${s}`)}</option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="pf-location" className={labelCls}>{t('projects.filters.location')}</label>
          <input id="pf-location" type="text" value={draft.location} onChange={setText('location')} maxLength={150} className={inputCls} />
        </div>

        <div>
          <label htmlFor="pf-sort" className={labelCls}>{t('projects.filters.sort')}</label>
          <select id="pf-sort" value={values.sort} onChange={setSelect('sort')} className={inputCls}>
            {SORTS.map((s) => (
              <option key={s} value={s}>{t(`projects.sort.${s}`)}</option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="pf-min" className={labelCls}>{t('projects.filters.amountMin')}</label>
          <input id="pf-min" type="text" inputMode="decimal" value={draft.amount_min} onChange={setAmount('amount_min')} className={inputCls} />
        </div>

        <div>
          <label htmlFor="pf-max" className={labelCls}>{t('projects.filters.amountMax')}</label>
          <input id="pf-max" type="text" inputMode="decimal" value={draft.amount_max} onChange={setAmount('amount_max')} className={inputCls} />
        </div>
      </div>

      {hasActive && (
        <button
          type="button"
          onClick={onReset}
          className="mt-4 inline-flex items-center gap-1.5 text-sm font-bold text-brand hover:text-brand-deep"
        >
          <X aria-hidden="true" className="h-4 w-4" />
          {t('projects.filters.reset')}
        </button>
      )}
    </form>
  );
}
