import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SectionHeading from '../ui/SectionHeading';
import ProjectCard from '../cards/ProjectCard';
import { sampleProjects } from '../../data/sample';

export default function FeaturedProjects() {
  const { t } = useTranslation();
  return (
    <section className="section-y">
      <div className="container-x">
        <SectionHeading
          title={t('featuredProjects.title')}
          subtitle={t('featuredProjects.subtitle')}
          action={<Link to="/projects" className="font-bold text-brand hover:text-brand-deep">{t('common.seeAll')}</Link>}
        />
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {sampleProjects.map((p) => <ProjectCard key={p.id} project={p} />)}
        </div>
      </div>
    </section>
  );
}
