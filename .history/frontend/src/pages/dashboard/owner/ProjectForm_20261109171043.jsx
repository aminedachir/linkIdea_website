import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import api from '../../../api/client';

const STAGES = ['idea', 'prototype', 'mvp', 'growth'];
const MONEY_RE = /^\d+(\.\d{1,2})?$/;

export default function ProjectForm() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { id } = useParams();
  const isEdit = Boolean(id);

  const [categories, setCategories] = useState([]);
  const [form, setForm] = useState({
    title: '', summary: '', description: '', stage: 'idea',
    amount_required: '', expected_value: '', location: '',
    business_model: '', category_id: '',
  });
  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(isEdit);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  useEffect(() => {
    api.get('/categories').then(({ data }) => {
      setCategories(data.categories || []);
    }).catch(() => { /* عاجز عن تحميل الفئات — النموذج سيظهر بدون قائمة */ });
  }, []);

  useEffect(() => {
    if (!isEdit) return;
    api.get(`/projects/${id}`)
      .then(({ data }) => {
        const p = data.project;
        setForm({
          title: p.title || '',
          summary: p.summary || '',
          description: p.description || '',
          stage: p.stage || 'idea',
          amount_required: p.amount_required || '',
          expected_value: p.expected_value || '',
          location: p.location || '',
          business_model: p.business_model || '',
          category_id: p.category?.id ? String(p.category.id) : '',
        });
      })
      .catch((err) => setFormError(err?.response?.data?.error?.message || t('ownerProjects.errors.loadFailed')))
      .finally(() => setFetching(false));
  }, [id, isEdit, t]);

  const validate = () => {
    const e = {};
    if (form.title.trim().length < 3) e.title = t('auth.errors.nameLength');
    if (form.summary.trim().length < 10) e.summary = t('ownerProjects.errors.summaryShort');
    if (form.description.trim().length < 20) e.description = t('ownerProjects.errors.descriptionShort');
    if (!STAGES.includes(form.stage)) e.stage = t('ownerProjects.errors.stageInvalid');
    if (!form.amount_required || !MONEY_RE.test(form.amount_required)) e.amount_required = t('auth.errors.moneyInvalid');
    if (form.expected_value && !MONEY_RE.test(form.expected_value)) e.expected_value = t('auth.errors.moneyInvalid');
    if (!form.category_id) e.category_id = t('ownerProjects.errors.categoryRequired');
    return e;
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    setFormError(null);
    const errs = validate();
    setFieldErrors(errs);
    if (Object.keys(errs).length > 0) { setFormError(t('auth.errors.validation')); return; }

    const payload = {
      title: form.title.trim(),
      summary: form.summary.trim(),
      description: form.description.trim(),
      stage: form.stage,
      amount_required: form.amount_required,
      category_id: Number(form.category_id),
    };
    if (form.expected_value) payload.expected_value = form.expected_value;
    if (form.location.trim()) payload.location = form.location.trim();
    if (form.business_model.trim()) payload.business_model = form.business_model.trim();

    setLoading(true);
    try {
      if (isEdit) {
        await api.patch(`/projects/${id}`, payload);
      } else {
        await api.post('/projects', payload);
      }
      navigate('/dashboard/owner/projects', { replace: true });
    } catch (err) {
      const body = err?.response?.data?.error;
      if (body?.details && typeof body.details === 'object') {
        const fe = {};
        for (const [k, v] of Object.entries(body.details)) {
          fe[k] = Array.isArray(v) ? v.join(' ') : String(v);
        }
        setFieldErrors(fe);
        setFormError(t('auth.errors.validation'));
      } else if (body?.message) {
        setFormError(body.message);
      } else if (!err?.response) {
        setFormError(t('auth.errors.network'));
      } else {
        setFormError(t('auth.errors.generic'));
      }
    } finally {
      setLoading(false);
    }
  };

  const input = 'w-full rounded-lg border border-brand-mist bg-brand-bg px-3 py-2 text-brand-ink outline-none focus:border-brand focus:ring-2 focus:ring-brand/20 disabled:opacity-60';

  if (fetching) {
    return <section className="container-x py-12 text-brand-muted">{t('ownerProjects.form.loading')}</section>;
  }

  return (
    <section className="container-x py-12">
      <div className="mx-auto w-full max-w-2xl rounded-2xl bg-white p-8 shadow-soft">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-extrabold text-brand-ink">
            {isEdit ? t('ownerProjects.form.editTitle') : t('ownerProjects.form.newTitle')}
          </h1>
          <Link to="/dashboard/owner/projects" className="text-sm text-brand-muted hover:text-brand-ink">
            ← {t('ownerProjects.form.back')}
          </Link>
        </div>

        {formError && (
          <div role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{formError}</div>
        )}

        <form onSubmit={onSubmit} noValidate className="mt-6 space-y-4">
          <div>
            <label className="mb-1 block text-sm font-medium text-brand-ink">{t('ownerProjects.fields.title')}</label>
            <input className={input} value={form.title} onChange={set('title')} disabled={loading} />
            {fieldErrors.title && <p className="mt-1 text-xs text-red-600">{fieldErrors.title}</p>}
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-brand-ink">{t('ownerProjects.fields.summary')}</label>
            <input className={input} value={form.summary} onChange={set('summary')} disabled={loading} />
            {fieldErrors.summary && <p className="mt-1 text-xs text-red-600">{fieldErrors.summary}</p>}
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-brand-ink">{t('ownerProjects.fields.description')}</label>
            <textarea rows={6} className={input} value={form.description} onChange={set('description')} disabled={loading} />
            {fieldErrors.description && <p className="mt-1 text-xs text-red-600">{fieldErrors.description}</p>}
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-sm font-medium text-brand-ink">{t('ownerProjects.fields.stage')}</label>
              <select className={input} value={form.stage} onChange={set('stage')} disabled={loading}>
                {STAGES.map((s) => <option key={s} value={s}>{t(`taxonomy.stages.${s}`, s)}</option>)}
              </select>
              {fieldErrors.stage && <p className="mt-1 text-xs text-red-600">{fieldErrors.stage}</p>}
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-brand-ink">{t('ownerProjects.fields.category')}</label>
              <select className={input} value={form.category_id} onChange={set('category_id')} disabled={loading}>
                <option value="">{t('ownerProjects.fields.categoryPlaceholder')}</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{t(`taxonomy.categories.${c.slug}`, c.slug)}</option>
                ))}
              </select>
              {fieldErrors.category_id && <p className="mt-1 text-xs text-red-600">{fieldErrors.category_id}</p>}
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-brand-ink">{t('ownerProjects.fields.amountRequired')}</label>
              <input inputMode="decimal" className={input} value={form.amount_required} onChange={set('amount_required')} disabled={loading} />
              {fieldErrors.amount_required && <p className="mt-1 text-xs text-red-600">{fieldErrors.amount_required}</p>}
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-brand-ink">{t('ownerProjects.fields.expectedValue')}</label>
              <input inputMode="decimal" className={input} value={form.expected_value} onChange={set('expected_value')} disabled={loading} />
              {fieldErrors.expected_value && <p className="mt-1 text-xs text-red-600">{fieldErrors.expected_value}</p>}
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-brand-ink">{t('ownerProjects.fields.location')}</label>
              <input className={input} value={form.location} onChange={set('location')} disabled={loading} />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-brand-ink">{t('ownerProjects.fields.businessModel')}</label>
              <input className={input} value={form.business_model} onChange={set('business_model')} disabled={loading} />
            </div>
          </div>

          <div className="pt-2">
            <button type="submit" disabled={loading}
              className="w-full rounded-lg bg-brand px-4 py-2.5 font-semibold text-white transition hover:bg-brand-deep disabled:opacity-60">
              {loading
                ? t('ownerProjects.form.saving')
                : (isEdit ? t('ownerProjects.form.save') : t('ownerProjects.form.create'))}
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}