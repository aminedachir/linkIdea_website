import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { Check, Sprout } from 'lucide-react';
import Button from '../ui/Button';

/**
 * The orbit from the logo is the hero's signature: a project (left) and an
 * investor (right) sit on the same orbit, and a spark travels between them.
 * The visual is fixed LTR so the geometry never mirrors; card text follows the page direction.
 */
function OrbitVisual({ dir }) {
  const { t } = useTranslation();
  return (
    <div dir="ltr" className="relative mx-auto h-[340px] w-full max-w-[540px] sm:h-[440px]" aria-hidden="true">
      <div className="absolute left-1/2 top-1/2 h-[260px] w-[520px] -translate-x-1/2 -translate-y-1/2 -rotate-[24deg] scale-[.62] sm:scale-100">
        <svg viewBox="0 0 520 260" className="h-full w-full overflow-visible">
          <defs>
            <linearGradient id="orbit-grad" x1="0" x2="1">
              <stop offset="0" stopColor="#073B91" stopOpacity="0.15" />
              <stop offset="0.5" stopColor="#0875E8" />
              <stop offset="1" stopColor="#079CEB" />
            </linearGradient>
          </defs>
          <path d="M 20,130 a 240,90 0 1,0 480,0 a 240,90 0 1,0 -480,0" fill="none" stroke="url(#orbit-grad)" strokeWidth="3" strokeLinecap="round" />
          <path d="M -20,130 a 280,118 0 1,0 560,0 a 280,118 0 1,0 -560,0" fill="none" stroke="#0875E8" strokeOpacity="0.12" strokeWidth="1.5" />
        </svg>
        <span className="orbit-dot absolute left-0 top-0 -ms-[7px] -mt-[7px] h-3.5 w-3.5 rounded-full bg-brand-sky shadow-[0_0_0_7px_rgba(7,156,235,.18)]" />
      </div>

      <motion.img
        src="/logo-mark.png"
        alt=""
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.6 }}
        className="absolute left-1/2 top-1/2 h-24 w-24 -translate-x-1/2 -translate-y-1/2 object-contain sm:h-28 sm:w-28"
      />

      <motion.div
        dir={dir}
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.25 }}
        className="absolute bottom-[8%] left-0 w-[190px] rounded-2xl bg-white p-4 text-start shadow-lift sm:w-[215px]"
      >
        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-mist text-brand"><Sprout className="h-5 w-5" /></span>
        <p className="mt-3 text-xs text-brand-muted">{t('hero.cardProject')}</p>
        <p className="font-extrabold text-brand-navy">{t('hero.sampleProject')}</p>
      </motion.div>

      <motion.div
        dir={dir}
        initial={{ opacity: 0, y: -14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.4 }}
        className="absolute right-0 top-[6%] w-[190px] rounded-2xl bg-brand-navy p-4 text-start text-white shadow-lift sm:w-[215px]"
      >
        <p className="text-xs text-white/65">{t('hero.cardInvestor')}</p>
        <p className="mt-1 font-extrabold">{t('hero.sampleInvestor')}</p>
      </motion.div>

      <motion.div
        dir={dir}
        initial={{ opacity: 0, scale: 0.8 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.4, delay: 1.3 }}
        className="absolute bottom-[2%] right-[8%] inline-flex items-center gap-2 rounded-full bg-white px-4 py-2 text-sm font-bold text-brand-deep shadow-soft"
      >
        <span className="flex h-5 w-5 items-center justify-center rounded-full bg-brand text-white"><Check className="h-3 w-3" strokeWidth={3} /></span>
        {t('hero.connected')}
      </motion.div>
    </div>
  );
}

export default function Hero() {
  const { t, i18n } = useTranslation();
  return (
    <section className="relative overflow-hidden">
      <div className="pointer-events-none absolute inset-0" style={{ background: 'radial-gradient(60% 55% at 78% 40%, rgba(7,156,235,.16), transparent 70%), radial-gradient(40% 40% at 8% 0%, rgba(8,117,232,.10), transparent 70%)' }} />
      <div className="container-x relative grid items-center gap-10 py-14 lg:grid-cols-[1.05fr_1fr] lg:py-24">
        <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55 }}>
          <p className="inline-flex items-center gap-2 rounded-full border border-brand/15 bg-white px-4 py-1.5 text-sm font-bold text-brand-deep">
            <span className="h-2 w-2 rounded-full bg-brand-sky" aria-hidden="true" />
            {t('hero.badge')}
          </p>
          <h1 className="mt-6 text-4xl font-extrabold leading-[1.08] tracking-tight sm:text-5xl lg:text-6xl rtl:leading-[1.3] rtl:tracking-normal">{t('hero.title')}</h1>
          <p className="mt-6 max-w-xl text-lg text-brand-muted sm:text-xl">{t('hero.subtitle')}</p>
          <div className="mt-9 flex flex-wrap gap-3">
            <Button to="/projects" className="!px-7 !py-3.5">{t('hero.ctaProjects')}</Button>
            <Button to="/investors" variant="outline" className="!px-7 !py-3.5">{t('hero.ctaInvestors')}</Button>
          </div>
        </motion.div>
        <OrbitVisual dir={i18n.dir()} />
      </div>
    </section>
  );
}
