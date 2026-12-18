import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth, ROLE } from '../../context/AuthContext';

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MONEY_RE = /^\d+(\.\d{1,2})?$/;

function extractErrors(body) {
  // Return { field: message, ... } for rendering under fields
  const out = {};
  if (!body) return out;
  const details = body.details;
  if (!details) return out;
  if (typeof details === 'string') {
    out.__form = details;
    return out;
  }
  if (Array.isArray(details)) {
    out.__form = details.join(' ');
    return out;
  }
  if (typeof details === 'object') {
    for (const [key, value] of Object.entries(details)) {
      if (Array.isArray(value)) out[key] = value.join(' ');
      else if (typeof value === 'string') out[key] = value;
    }
  }
  return out;
}

export default function RegisterInvestor() {
  const { t } = useTranslation();
  const { registerAndLogin } = useAuth();

  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    phone: '',
    title: '',
    location: '',
    budget_min: '',
    budget_max: '',
  });
  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));

  const validate = () => {
    const errs = {};
    if (!form.full_name.trim()) errs.full_name = t('auth.errors.nameRequired');
    else if (form.full_name.trim().length < 2 || form.full_name.trim().length > 150) {
      errs.full_name = t('auth.errors.nameLength');
    }
    if (!form.email.trim()) errs.email = t('auth.errors.emailRequired');
    else if (!EMAIL_RE.test(form.email.trim())) errs.email = t('auth.errors.emailInvalid');
    if (!form.password) errs.password = t('auth.errors.passwordRequired');
    else if (form.password.length < 8) errs.password = t('auth.errors.passwordTooShort');
    else if (form.password.length > 128) errs.password = t('auth.errors.passwordTooLong');
    else if (!/[A-Za-z\u0600-\u06FF]/.test(form.password) || !/\d/.test(form.password)) {
      errs.password = t('auth.errors.passwordComposition');
    }
    if (form.budget_min && !MONEY_RE.test(form.budget_min)) errs.budget_min = t('auth.errors.moneyInvalid');
    if (form.budget_max && !MONEY_RE.test(form.budget_max)) errs.budget_max = t('auth.errors.moneyInvalid');
    if (form.budget_min && form.budget_max && Number(form.budget_max) < Number(form.budget_min)) {
      errs.budget_max = t('auth.errors.budgetRange');
    }
    return errs;
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    setFormError(null);
    setFieldErrors({});
    setSuccess(false);

    const errs = validate();
    if (Object.keys(errs).length > 0) {
      setFieldErrors(errs);
      setFormError(t('auth.errors.validation'));
      return;
    }

    setLoading(true);
    try {
      const payload = {
        role: ROLE.INVESTOR,
        full_name: form.full_name.trim(),
        email: form.email.trim().toLowerCase(),
        password: form.password,
      };
      if (form.phone.trim()) payload.phone = form.phone.trim();
      if (form.title.trim()) payload.title = form.title.trim();
      if (form.location.trim()) payload.location = form.location.trim();
      if (form.budget_min) payload.budget_min = form.budget_min;
      if (form.budget_max) payload.budget_max = form.budget_max;

      await registerAndLogin(payload);
      setSuccess(true);
      window.location.assign('/dashboard');
    } catch (err) {
      const status = err?.response?.status;
      const body = err?.response?.data?.error;
      const fieldErrs = extractErrors(body);

      if (Object.keys(fieldErrs).length > 0 && !fieldErrs.__form) {
        setFieldErrors(fieldErrs);
        setFormError(t('auth.errors.validation'));
      } else if (fieldErrs.__form) {
        setFormError(fieldErrs.__form);
      } else if (status === 409) {
        setFormError('البريد الإلكتروني مستخدم بالفعل. جرّب بريداً آخر.');
      } else if (status === 422) {
        setFormError(body?.message || 'البيانات غير صالحة. تحقّق من البريد وكلمة المرور.');
      } else if (status >= 500) {
        setFormError('خطأ في الخادم. حاول لاحقاً.');
      } else if (!err?.response) {
        setFormError('تعذّر الاتصال بالخادم. تأكد أن الخادم يعمل على المنفذ 5000.');
      } else {
        setFormError(body?.message || 'حدث خطأ غير متوقع.');
      }
    } finally {
      setLoading(false);
    }
  };

  const input = 'w-full rounded-lg border border-brand-mist bg-brand-bg px-3 py-2 text-brand-ink outline-none focus:border-brand focus:ring-2 focus:ring-brand/20 disabled:opacity-60';

  return (
    <section className="container-x flex min-h-[60vh] flex-col justify-center py-16">
      <div className="mx-auto w-full max-w-xl rounded-2xl bg-white p-8 shadow-soft">
        <h1 className="text-2xl font-extrabold text-brand-ink">{t('auth.registerInvestor.title')}</h1>
        <p className="mt-2 text-sm text-brand-muted">{t('auth.registerInvestor.subtitle')}</p>

        {success && (
          <div role="alert" className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">
            تم إنشاء الحساب بنجاح، جارٍ التحويل…
          </div>
        )}

        {formError && (
          <div role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
            {formError}
          </div>
        )}

        <form onSubmit={onSubmit} noValidate className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label htmlFor="full_name" className="mb-1 block text-sm font-medium text-brand-ink">{t('auth.fields.fullName')}</label>
            <input id="full_name" className={input} value={form.full_name} onChange={set('full_name')} disabled={loading} />
            {fieldErrors.full_name && <p className="mt-1 text-xs text-red-600">{fieldErrors.full_name}</p>}
          </div>

          <div>
            <label htmlFor="email" className="mb-1 block text-sm font-medium text-brand-ink">{t('auth.fields.email')}</label>
            <input id="email" type="text" inputMode="email" autoComplete="email" className={input} value={form.email} onChange={set('email')} disabled={loading} />
            {fieldErrors.email && <p className="mt-1 text-xs text-red-600">{fieldErrors.email}</p>}
          </div>

          <div>
            <label htmlFor="password" className="mb-1 block text-sm font-medium text-brand-ink">{t('auth.fields.password')}</label>
            <input id="password" type="password" autoComplete="new-password" className={input} value={form.password} onChange={set('password')} disabled={loading} />
            {fieldErrors.password && <p className="mt-1 text-xs text-red-600">{fieldErrors.password}</p>}
          </div>

          <div>
            <label htmlFor="phone" className="mb-1 block text-sm font-medium text-brand-ink">{t('auth.fields.phoneOptional')}</label>
            <input id="phone" className={input} value={form.phone} onChange={set('phone')} disabled={loading} />
            {fieldErrors.phone && <p className="mt-1 text-xs text-red-600">{fieldErrors.phone}</p>}
          </div>

          <div>
            <label htmlFor="title" className="mb-1 block text-sm font-medium text-brand-ink">{t('auth.fields.titleOptional')}</label>
            <input id="title" className={input} value={form.title} onChange={set('title')} disabled={loading} />
            {fieldErrors.title && <p className="mt-1 text-xs text-red-600">{fieldErrors.title}</p>}
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="location" className="mb-1 block text-sm font-medium text-brand-ink">{t('auth.fields.locationOptional')}</label>
            <input id="location" className={input} value={form.location} onChange={set('location')} disabled={loading} />
            {fieldErrors.location && <p className="mt-1 text-xs text-red-600">{fieldErrors.location}</p>}
          </div>

          <div>
            <label htmlFor="budget_min" className="mb-1 block text-sm font-medium text-brand-ink">{t('auth.fields.budgetMin')}</label>
            <input id="budget_min" inputMode="decimal" className={input} value={form.budget_min} onChange={set('budget_min')} disabled={loading} />
            {fieldErrors.budget_min && <p className="mt-1 text-xs text-red-600">{fieldErrors.budget_min}</p>}
          </div>

          <div>
            <label htmlFor="budget_max" className="mb-1 block text-sm font-medium text-brand-ink">{t('auth.fields.budgetMax')}</label>
            <input id="budget_max" inputMode="decimal" className={input} value={form.budget_max} onChange={set('budget_max')} disabled={loading} />
            {fieldErrors.budget_max && <p className="mt-1 text-xs text-red-600">{fieldErrors.budget_max}</p>}
          </div>

          <div className="sm:col-span-2">
            <button type="submit" disabled={loading}
              className="w-full rounded-lg bg-brand px-4 py-2.5 font-semibold text-white transition hover:bg-brand-deep focus:outline-none focus:ring-2 focus:ring-brand/40 disabled:opacity-60">
              {loading ? t('auth.registerInvestor.submitting') : t('auth.registerInvestor.submit')}
            </button>
          </div>
        </form>

        <p className="mt-6 text-sm text-brand-muted">
          {t('auth.login.haveAccount')}{' '}
          <Link to="/login" className="font-medium text-brand hover:underline">{t('nav.login')}</Link>
        </p>
      </div>
    </section>
  );
}