import { useTranslation } from 'react-i18next';
import { MapPinned, Languages, ShieldCheck, MessagesSquare } from 'lucide-react';

const icons = [MapPinned, Languages, ShieldCheck, MessagesSquare];

export default function WhyLinkIdea() {
  const { t } = useTranslation();
  const items = t('why.items', { returnObjects: true });
  return (
    <section className="section-y bg-brand-mist/60">
      <div className="container-x grid gap-12 lg:grid-cols-[0.8fr_1.2fr]">
        <div>
          <h2 className="text-3xl font-extrabold leading-tight sm:text-4xl rtl:leading-[1.35]">{t('why.title')}</h2>
          <p className="mt-3 max-w-md text-lg text-brand-muted">{t('why.subtitle')}</p>
        </div>
        <ul className="grid gap-x-10 gap-y-9 sm:grid-cols-2">
          {items.map((item, i) => {
            const Icon = icons[i];
            return (
              <li key={item.title} className="border-t border-brand/20 pt-5">
                <Icon className="h-7 w-7 text-brand" aria-hidden="true" />
                <h3 className="mt-4 text-xl font-extrabold">{item.title}</h3>
                <p className="mt-2 text-brand-muted">{item.text}</p>
              </li>
            );
          })}
        </ul>
      </div>
    </section>
  );
}
