import { useTranslation } from 'react-i18next';
import SectionHeading from '../ui/SectionHeading';

export default function HowItWorks() {
  const { t } = useTranslation();
  const steps = t('how.steps', { returnObjects: true });
  return (
    <section id="how" className="section-y">
      <div className="container-x">
        <SectionHeading title={t('how.title')} subtitle={t('how.subtitle')} />
        <ol className="relative grid gap-10 sm:grid-cols-2 lg:grid-cols-4 lg:gap-6">
          <span aria-hidden="true" className="absolute inset-x-10 top-6 hidden h-px bg-gradient-to-r from-brand/10 via-brand/40 to-brand/10 lg:block" />
          {steps.map((s, i) => (
            <li key={s.title} className="relative">
              <span className="relative z-10 flex h-12 w-12 items-center justify-center rounded-full bg-brand-gradient text-lg font-extrabold text-white shadow-soft" style={{ fontFamily: "'DM Sans', sans-serif" }}>{i + 1}</span>
              <h3 className="mt-5 text-xl font-extrabold">{s.title}</h3>
              <p className="mt-2 text-brand-muted">{s.text}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
