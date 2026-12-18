import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Newspaper } from 'lucide-react';
import SectionHeading from '../ui/SectionHeading';
import { sampleArticles } from '../../data/sample';
import { formatDate } from '../../utils/format';

export default function Articles() {
  const { t, i18n } = useTranslation();
  return (
    <section id="articles" className="section-y bg-white">
      <div className="container-x">
        <SectionHeading title={t('articles.title')} subtitle={t('articles.subtitle')} />
        <div className="grid gap-8 md:grid-cols-3">
          {sampleArticles.map((a) => {
            const text = t(`sample.articles.${a.id}`);
            return (
              <article key={a.id} className="group">
                <div className="flex h-40 items-center justify-center overflow-hidden rounded-2xl bg-brand-gradient">
                  <Newspaper className="h-14 w-14 text-white/30 transition-transform duration-500 group-hover:scale-110" strokeWidth={1.2} aria-hidden="true" />
                </div>
                <time dateTime={a.date} className="mt-5 block text-sm text-brand-muted">{formatDate(a.date, i18n.language)}</time>
                <h3 className="mt-2 text-xl font-extrabold leading-snug">
                  <Link to={`/articles/${a.id}`} className="hover:text-brand">{text.title}</Link>
                </h3>
                <p className="mt-2 text-brand-muted">{text.excerpt}</p>
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}
