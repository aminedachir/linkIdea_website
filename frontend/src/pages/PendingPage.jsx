import { useTranslation } from 'react-i18next';
import Button from '../components/ui/Button';

/** Shown for routes that are built in later phases (login, registration, listings, details). */
export default function PendingPage() {
  const { t } = useTranslation();
  return (
    <section className="container-x flex min-h-[60vh] flex-col items-start justify-center py-24">
      <img src="/logo-mark.png" alt="" className="h-16 w-16" />
      <h1 className="mt-6 text-3xl font-extrabold sm:text-4xl">{t('pending.title')}</h1>
      <p className="mt-3 max-w-lg text-lg text-brand-muted">{t('pending.text')}</p>
      <Button to="/" className="mt-8">{t('pending.back')}</Button>
    </section>
  );
}
