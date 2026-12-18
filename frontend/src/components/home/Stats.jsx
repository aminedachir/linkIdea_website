import { useTranslation } from 'react-i18next';
import { stats } from '../../data/sample';
import { formatNumber } from '../../utils/format';

export default function Stats() {
  const { t, i18n } = useTranslation();
  return (
    <section aria-label="Statistics" className="border-y border-brand/10 bg-white">
      <dl className="container-x grid grid-cols-2 lg:grid-cols-4">
        {stats.map((s, i) => (
          <div key={s.key} className={`px-2 py-8 sm:py-10 lg:px-8 ${i > 0 ? 'lg:border-s lg:border-brand/10' : ''} ${i % 2 === 1 ? 'border-s border-brand/10 lg:border-s' : ''}`}>
            <dd className="text-4xl font-extrabold text-brand-deep sm:text-5xl" style={{ fontFamily: "'DM Sans', sans-serif" }}>{formatNumber(s.value, i18n.language)}+</dd>
            <dt className="mt-1 text-brand-muted">{t(`stats.${s.key}`)}</dt>
          </div>
        ))}
      </dl>
    </section>
  );
}
