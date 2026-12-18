import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SectionHeading from '../ui/SectionHeading';
import InvestorCard from '../cards/InvestorCard';
import { sampleInvestors } from '../../data/sample';

export default function FeaturedInvestors() {
  const { t } = useTranslation();
  return (
    <section className="section-y bg-white">
      <div className="container-x">
        <SectionHeading
          title={t('featuredInvestors.title')}
          subtitle={t('featuredInvestors.subtitle')}
          action={<Link to="/investors" className="font-bold text-brand hover:text-brand-deep">{t('common.seeAll')}</Link>}
        />
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {sampleInvestors.map((inv, i) => <InvestorCard key={inv.id} investor={inv} index={i} />)}
        </div>
      </div>
    </section>
  );
}
