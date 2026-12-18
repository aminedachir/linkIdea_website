import { useTranslation } from 'react-i18next';
import Button from '../components/ui/Button';

export default function NotFound() {
  const { t } = useTranslation();
  return (
    <section className="container-x flex min-h-[60vh] flex-col items-start justify-center py-24">
      <p className="text-7xl font-extrabold text-brand" style={{ fontFamily: "'DM Sans', sans-serif" }}>404</p>
      <h1 className="mt-4 text-3xl font-extrabold">{t('notFound.title')}</h1>
      <p className="mt-3 max-w-lg text-lg text-brand-muted">{t('notFound.text')}</p>
      <Button to="/" className="mt-8">{t('notFound.back')}</Button>
    </section>
  );
}
