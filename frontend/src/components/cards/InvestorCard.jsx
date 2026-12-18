import { useTranslation } from 'react-i18next';
import { MapPin, Wallet } from 'lucide-react';
import Avatar from '../ui/Avatar';
import Button from '../ui/Button';
import { compact } from '../../utils/format';

/** Reusable investor card (homepage now, listing page in Phase 3). */
export default function InvestorCard({ investor, index = 0 }) {
  const { t, i18n } = useTranslation();
  const text = t(`sample.investors.${investor.id}`);
  const lang = i18n.language;

  return (
    <article className="flex h-full flex-col rounded-3xl border border-brand/10 bg-white p-6 shadow-soft transition-shadow duration-300 hover:shadow-lift">
      <div className="flex items-center gap-4">
        <Avatar name={text.name} index={index} size={60} />
        <div className="min-w-0">
          <h3 className="truncate text-lg font-extrabold">{text.name}</h3>
          <p className="text-sm text-brand-muted">{text.title}</p>
        </div>
      </div>
      <p className="mt-4 line-clamp-3 text-brand-ink/80">{text.bio}</p>
      <dl className="mt-5 space-y-2.5 text-sm">
        <div className="flex items-start gap-2">
          <Wallet className="mt-0.5 h-4 w-4 shrink-0 text-brand" aria-hidden="true" />
          <div>
            <dt className="sr-only">{t('common.range')}</dt>
            <dd className="font-bold text-brand-navy">{compact(investor.min, lang)} – {compact(investor.max, lang)} {t('common.da')}</dd>
          </div>
        </div>
        <div className="flex items-start gap-2">
          <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-brand" aria-hidden="true" />
          <dd className="text-brand-muted">{t(`taxonomy.locations.${investor.location}`)}</dd>
        </div>
      </dl>
      <p className="mt-4 inline-flex w-fit rounded-md bg-brand-mist px-2.5 py-1 text-sm font-bold text-brand-deep">{text.interests}</p>
      <div className="mt-auto pt-6">
        <Button to={`/investors/${investor.id}`} variant="outline" className="w-full">{t('common.viewProfile')}</Button>
      </div>
    </article>
  );
}
