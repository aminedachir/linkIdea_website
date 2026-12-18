import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Check, Globe } from 'lucide-react';
import { AnimatePresence, motion } from 'framer-motion';
import { LANGUAGES } from '../../i18n';

export default function LanguageSwitcher() {
  const { t, i18n } = useTranslation();
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    const onDown = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    const onKey = (e) => { if (e.key === 'Escape') setOpen(false); };
    document.addEventListener('mousedown', onDown);
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('mousedown', onDown); document.removeEventListener('keydown', onKey); };
  }, []);

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={t('common.language')}
        className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-bold text-brand-ink transition-colors hover:bg-brand-mist"
      >
        <Globe className="h-4 w-4" aria-hidden="true" />
        <span className="uppercase">{i18n.language}</span>
      </button>
      <AnimatePresence>
        {open && (
          <motion.ul
            role="listbox"
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.15 }}
            className="absolute end-0 z-50 mt-2 w-44 overflow-hidden rounded-2xl border border-brand/10 bg-white p-1.5 shadow-lift"
          >
            {LANGUAGES.map((l) => (
              <li key={l.code} role="option" aria-selected={i18n.language === l.code}>
                <button
                  type="button"
                  onClick={() => { i18n.changeLanguage(l.code); setOpen(false); }}
                  className="flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-start text-sm font-medium hover:bg-brand-mist"
                >
                  {l.label}
                  {i18n.language === l.code && <Check className="h-4 w-4 text-brand" aria-hidden="true" />}
                </button>
              </li>
            ))}
          </motion.ul>
        )}
      </AnimatePresence>
    </div>
  );
}
