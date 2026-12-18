import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, MapPin, Building2 } from 'lucide-react';
import api from '../../api/client';
import { formatDate, formatNumber } from '../../utils/format';
import { categoryName, toAmount } from '../../utils/project';

function Fact({ label, children }) {
  return (
    <div className="rounded-2xl bg-brand-mist p-4">
      <dt className="text-sm text-brand-muted">{label}</dt>
      <dd className="mt-1 text-lg font-extrabold text-brand-navy">{children}</dd>
    </div>
  );
}

export default function InvestorDetail() {
  const { id } = useParams();
  const { t, i18n } = useTranslation();
  const [investor, setInvestor] = useState(null);
  const [state, setState] = useState('loading');

  useEffect(() => {
    if (!/^\d+$/.test(id || '')) { setState('notFound'); return undefined; }
    const controller = new AbortController();
    setState('loading');
    api.get(`/investors/${id}`, { signal: controller.signal })
      .then(({ data }) => { setInvestor(data.investor); setState('ready'); })
      .catch((err) => {
        if (controller.signal.aborted || err?.code === 'ERR_CANCELED') return;
        setInvestor(null);
        setState(err?.response?.status === 404 ? 'notFound' : 'error');
      });
    return () => controller.abort();
  }, [id]);

  const back = (
    <Link to="/investors" className="inline-flex items-center gap-2 font-bold text-brand hover:text-brand-deep">
      <ArrowLeft className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />
      {t('investors.detail.back')}
    </Link>
  );

  if (state === 'loading') {
    return (
      <section className="container-x py-12" role="status">
        <div className="h-8 w-40 animate-pulse rounded bg-white" />
        <div className="mt-6 h-64 animate-pulse rounded-3xl bg-white shadow-soft" />
      </section>
    );
  }

  if (state !== 'ready' || !investor) {
    const missing = state === 'notFound';
    return (
      <section className="container-x flex min-h-[50vh] flex-col items-start justify-center py-16">
        <h1 className="text-3xl font-extrabold">{t(missing ? 'investors.detail.notFoundTitle' : 'investors.detail.errorTitle')}</h1>
        <p className="mt-3 max-w-lg text-lg text-brand-muted">{t(missing ? 'investors.detail.notFoundText' : 'investors.errors.load')}</p>
        <div className="mt-8">{back}</div>
      </section>
    );
  }

  const min = toAmount(investor.budget_min);
  const max = toAmount(investor.budget_max);
  const money = (n) => `${formatNumber(n, i18n.language)} ${t('common.da')}`;
  const sectors = investor.sectors || [];

  return (
    <section className="container-x py-10 sm:py-14">
      {back}

      <article className="mt-6 overflow-hidden rounded-3xl border border-brand/10 bg-white shadow-soft">
        <header className="relative overflow-hidden bg-brand-gradient px-6 py-10 sm:px-10 sm:py-14">
          <Building2 aria-hidden="true" className="absolute -bottom-10 end-6 h-56 w-56 text-white/15" strokeWidth={1.2} />
          <div className="relative flex items-center gap-4">
            {investor.avatar_path ? (
              <img src={investor.avatar_path} alt="" className="h-20 w-20 rounded-full object-cover ring-4 ring-white/40" />
            ) : (
              <div className="flex h-20 w-20 items-center justify-center rounded-full bg-white/20 text-2xl font-extrabold text-white ring-4 ring-white/40">
                {(investor.full_name || '?').charAt(0)}
              </div>
            )}
            <div>
              <h1 className="text-3xl font-extrabold !text-white sm:text-4xl">{investor.full_name}</h1>
              {investor.title && <p className="mt-1 text-white/85">{investor.title}</p>}
              {investor.location && (
                <p className="mt-2 inline-flex items-center gap-1.5 text-white/85">
                  <MapPin className="h-4 w-4" aria-hidden="true" />{investor.location}
                </p>
              )}
            </div>
          </div>
        </header>

        <div className="grid gap-10 p-6 sm:p-10 lg:grid-cols-[1fr_20rem]">
          <div>
            {investor.bio && (
              <div>
                <h2 className="text-xl font-extrabold">{t('investors.detail.bio')}</h2>
                <p className="mt-3 whitespace-pre-line text-brand-ink/90">{investor.bio}</p>
              </div>
            )}
            {investor.background && (
              <div className="mt-8">
                <h2 className="text-xl font-extrabold">{t('investors.detail.background')}</h2>
                <p className="mt-3 whitespace-pre-line text-brand-ink/90">{investor.background}</p>
              </div>
            )}
          </div>

          <aside className="space-y-6">
            <dl className="grid gap-3">
              {(min !== null || max !== null) && (
                <Fact label={t('investors.detail.budget')}>
                  {min !== null && max !== null
                    ? `${money(min)} – ${money(max)}`
                    : min !== null ? `${t('investors.from')} ${money(min)}`
                      : `${t('investors.upTo')} ${money(max)}`}
                </Fact>
              )}
              {investor.created_at && (
                <Fact label={t('investors.detail.joined')}>{formatDate(investor.created_at, i18n.language)}</Fact>
              )}
            </dl>

            {sectors.length > 0 && (
              <div className="rounded-2xl border border-brand/10 p-4">
                <p className="text-sm text-brand-muted">{t('investors.detail.sectors')}</p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {sectors.map((s) => (
                    <span key={s.id} className="rounded-full bg-brand-mist px-2.5 py-1 text-xs font-bold text-brand-deep">
                      {categoryName(s, i18n.language)}
                    </span>
                  ))}
                </div>
              </div>
            )}

            <div className="rounded-2xl border border-brand/10 p-4 text-sm text-brand-muted">
              {t('investors.detail.contactNote')}
            </div>
          </aside>
        </div>
      </article>
    </section>
  );
}