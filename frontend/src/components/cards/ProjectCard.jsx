import { useTranslation } from 'react-i18next';
import { MapPin } from 'lucide-react';
import Button from '../ui/Button';
import { categoryIcons } from '../../data/sample';
import { compact } from '../../utils/format';

/** Reusable project card (homepage now, listing page in Phase 3). */
export default function ProjectCard({ project }) {
  const { t, i18n } = useTranslation();
  const Icon = categoryIcons[project.category];
  const text = t(`sample.projects.${project.id}`);

  return (
    <article className="group flex h-full flex-col overflow-hidden rounded-3xl border border-brand/10 bg-white shadow-soft transition-shadow duration-300 hover:shadow-lift">
      <div className="relative h-36 overflow-hidden bg-brand-gradient">
        <Icon aria-hidden="true" className="absolute -bottom-6 end-4 h-36 w-36 text-white/15 transition-transform duration-500 group-hover:scale-110" strokeWidth={1.2} />
        <span className="absolute start-4 top-4 inline-flex items-center gap-1.5 rounded-full bg-white/95 px-3 py-1 text-sm font-bold text-brand-deep">
          <Icon className="h-4 w-4" aria-hidden="true" />
          {t(`taxonomy.categories.${project.category}`)}
        </span>
      </div>
      <div className="flex flex-1 flex-col p-6">
        <h3 className="text-xl font-extrabold">{text.name}</h3>
        <p className="mt-2 line-clamp-2 text-brand-muted">{text.desc}</p>
        <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-brand-muted">
          <span className="rounded-md bg-brand-mist px-2.5 py-1 font-bold text-brand-deep">{t(`taxonomy.stages.${project.stage}`)}</span>
          <span className="inline-flex items-center gap-1"><MapPin className="h-4 w-4" aria-hidden="true" />{t(`taxonomy.locations.${project.location}`)}</span>
        </div>
        <div className="mt-5 flex items-end justify-between gap-3 border-t border-brand/10 pt-5">
          <div>
            <p className="text-sm text-brand-muted">{t('common.seeking')}</p>
            <p className="text-lg font-extrabold text-brand-navy">{compact(project.amount, i18n.language)} {t('common.da')}</p>
          </div>
          <p className="text-sm text-brand-muted">{t('common.by')} {text.owner}</p>
        </div>
        <Button to={`/projects/${project.id}`} variant="outline" className="mt-5 w-full">{t('common.viewDetails')}</Button>
      </div>
    </article>
  );
}
