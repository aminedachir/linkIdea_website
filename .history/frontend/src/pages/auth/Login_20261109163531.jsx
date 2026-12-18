import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../context/AuthContext';

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function Login() {
  const { t } = useTranslation();
  const { login } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const next = searchParams.get('next') || '/dashboard';   // ← الافتراضي أصبح /dashboard

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [loading, setLoading] = useState(false);

  const validate = () => {
    const errs = {};
    if (!email.trim()) errs.email = t('auth.errors.emailRequired');
    else if (!EMAIL_RE.test(email.trim())) errs.email = t('auth.errors.emailInvalid');
    if (!password) errs.password = t('auth.errors.passwordRequired');
    return errs;
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    setFormError(null);
    const errs = validate();
    setFieldErrors(errs);
    if (Object.keys(errs).length > 0) return;

    setLoading(true);
    try {
      await login({ email: email.trim().toLowerCase(), password });
      navigate(next, { replace: true });
    } catch (err) {
      const body = err?.response?.data?.error;
      if (body?.details && typeof body.details === 'object') {
        setFieldErrors(body.details);
      } else if (body?.code === 'invalid_credentials') {
        setFormError(t('auth.errors.invalidCredentials'));
      } else if (body?.code === 'account_inactive') {
        setFormError(t('auth.errors.accountInactive'));
      } else if (body?.code === 'validation_error') {
        setFormError(t('auth.errors.validation'));
      } else if (err?.response?.status >= 500 || !err?.response) {
        setFormError(t('auth.errors.network'));
      } else {
        setFormError(t('auth.errors.generic'));
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="container-x flex min-h-[60vh] flex-col justify-center py-16">
      <div className="mx-auto w-full max-w-md rounded-2xl bg-white p-8 shadow-soft">
        <h1 className="text-2xl font-extrabold text-brand-ink">{t('auth.login.title')}</h1>
        <p className="mt-2 text-sm text-brand-muted">{t('auth.login.subtitle')}</p>

        {formError && (
          <div role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
            {formError}
          </div>
        )}

        <form onSubmit={onSubmit} noValidate className="mt-6 space-y-4">
          <div>
            <label htmlFor="email" className="mb-1 block text-sm font-medium text-brand-ink">
              {t('auth.fields.email')}
            </label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={loading}
              className="w-full rounded-lg border border-brand-mist bg-brand-bg px-3 py-2 text-brand-ink outline-none focus:border-brand focus:ring-2 focus:ring-brand/20 disabled:opacity-60"
            />
            {fieldErrors.email && (
              <p className="mt-1 text-xs text-red-600">{fieldErrors.email[0] || fieldErrors.email}</p>
            )}
          </div>

          <div>
            <label htmlFor="password" className="mb-1 block text-sm font-medium text-brand-ink">
              {t('auth.fields.password')}
            </label>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={loading}
              className="w-full rounded-lg border border-brand-mist bg-brand-bg px-3 py-2 text-brand-ink outline-none focus:border-brand focus:ring-2 focus:ring-brand/20 disabled:opacity-60"
            />
            {fieldErrors.password && (
              <p className="mt-1 text-xs text-red-600">{fieldErrors.password[0] || fieldErrors.password}</p>
            )}
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-brand px-4 py-2.5 font-semibold text-white transition hover:bg-brand-deep focus:outline-none focus:ring-2 focus:ring-brand/40 disabled:opacity-60"
          >
            {loading ? t('auth.login.submitting') : t('auth.login.submit')}
          </button>
        </form>

        <div className="mt-6 space-y-2 text-sm">
          <p className="text-brand-muted">
            {t('auth.login.noAccount')}{' '}
            <Link to="/register/investor" className="font-medium text-brand hover:underline">
              {t('auth.login.asInvestor')}
            </Link>{' '}
            ·{' '}
            <Link to="/register/owner" className="font-medium text-brand hover:underline">
              {t('auth.login.asOwner')}
            </Link>
          </p>
          <p>
            <Link to="/" className="text-brand-muted hover:text-brand-ink">
              ← {t('auth.common.backHome')}
            </Link>
          </p>
        </div>
      </div>
    </section>
  );
}