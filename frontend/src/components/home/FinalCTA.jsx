import { useTranslation } from 'react-i18next';
import Button from '../ui/Button';

export default function FinalCTA() {
  const { t } = useTranslation();
  return (
    <section className="pb-20 sm:pb-28">
      <div className="container-x">
        <div className="relative overflow-hidden rounded-[2rem] bg-navy-gradient px-6 py-16 text-white sm:px-14 sm:py-20">
          <svg aria-hidden="true" viewBox="0 0 520 260" className="pointer-events-none absolute -bottom-24 -end-24 hidden w-[620px] -rotate-[24deg] sm:block rtl:-scale-x-100">
            <path d="M 20,130 a 240,90 0 1,0 480,0 a 240,90 0 1,0 -480,0" fill="none" stroke="#079CEB" strokeOpacity="0.55" strokeWidth="3" />
            <path d="M -20,130 a 280,118 0 1,0 560,0 a 280,118 0 1,0 -560,0" fill="none" stroke="#FFFFFF" strokeOpacity="0.12" strokeWidth="1.5" />
          </svg>
          <div className="relative max-w-2xl">
            <h2 className="text-3xl font-extrabold leading-tight !text-white sm:text-5xl rtl:leading-[1.3]">{t('cta.title')}</h2>
            <p className="mt-5 text-lg text-white/80">{t('cta.text')}</p>
            <div className="mt-9 flex flex-wrap gap-3">
              <Button to="/register/owner" variant="light" className="!px-7 !py-3.5">{t('cta.owner')}</Button>
              <Button to="/register/investor" variant="ghostLight" className="!px-7 !py-3.5">{t('cta.investor')}</Button>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
