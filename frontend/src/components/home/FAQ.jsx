import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AnimatePresence, motion } from 'framer-motion';
import { Plus } from 'lucide-react';

export default function FAQ() {
  const { t } = useTranslation();
  const items = t('faq.items', { returnObjects: true });
  const [open, setOpen] = useState(0);

  return (
    <section id="faq" className="section-y">
      <div className="container-x grid gap-10 lg:grid-cols-[0.7fr_1.3fr]">
        <h2 className="text-3xl font-extrabold leading-tight sm:text-4xl rtl:leading-[1.35]">{t('faq.title')}</h2>
        <div className="divide-y divide-brand/10 rounded-3xl border border-brand/10 bg-white shadow-soft">
          {items.map((item, i) => {
            const isOpen = open === i;
            return (
              <div key={item.q}>
                <h3>
                  <button
                    type="button"
                    onClick={() => setOpen(isOpen ? -1 : i)}
                    aria-expanded={isOpen}
                    className="flex w-full items-center justify-between gap-4 p-5 text-start text-lg font-bold text-brand-navy sm:p-6"
                  >
                    {item.q}
                    <Plus className={`h-5 w-5 shrink-0 text-brand transition-transform duration-200 ${isOpen ? 'rotate-45' : ''}`} aria-hidden="true" />
                  </button>
                </h3>
                <AnimatePresence initial={false}>
                  {isOpen && (
                    <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.2 }} className="overflow-hidden">
                      <p className="px-5 pb-6 text-brand-muted sm:px-6">{item.a}</p>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
