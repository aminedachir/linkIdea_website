import { useTranslation } from 'react-i18next';
import { Check } from 'lucide-react';
import Button from '../ui/Button';

function Panel({ data, dark, to }) {
  return (
    <div className={`flex flex-col rounded-3xl p-8 sm:p-10 ${dark ? 'bg-navy-gradient text-white shadow-lift' : 'border border-brand/10 bg-white shadow-soft'}`}>
      <h3 className={`text-2xl font-extrabold ${dark ? '!text-white' : ''}`}>{data.title}</h3>
      <ul className="mt-6 flex-1 space-y-4">
        {data.items.map((item) => (
          <li key={item} className="flex items-start gap-3">
            <span className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full ${dark ? 'bg-brand-sky text-white' : 'bg-brand-mist text-brand'}`}>
              <Check className="h-3.5 w-3.5" strokeWidth={3} aria-hidden="true" />
            </span>
            <span className={dark ? 'text-white/85' : 'text-brand-ink/85'}>{item}</span>
          </li>
        ))}
      </ul>
      <Button to={to} variant={dark ? 'light' : 'primary'} className="mt-8 w-full sm:w-fit">{data.cta}</Button>
    </div>
  );
}

export default function Benefits() {
  const { t } = useTranslation();
  return (
    <section className="section-y">
      <div className="container-x grid gap-6 lg:grid-cols-2">
        <Panel data={t('benefits.investors', { returnObjects: true })} to="/register/investor" />
        <Panel data={t('benefits.owners', { returnObjects: true })} to="/register/owner" dark />
      </div>
    </section>
  );
}
