import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Logo from '../ui/Logo';
import { LANGUAGES } from '../../i18n';

export default function Footer() {
  const { t, i18n } = useTranslation();
  const col = 'space-y-3 text-white/75';
  const a = 'transition-colors hover:text-white';

  return (
    <footer className="bg-brand-navy text-white">
      <div className="container-x grid gap-10 py-16 md:grid-cols-[1.4fr_1fr_1fr_1fr]">
        <div>
          <Logo light />
          <p className="mt-4 max-w-xs text-white/70">{t('footer.tagline')}</p>
        </div>
        <div>
          <h3 className="mb-4 font-bold !text-white">{t('footer.platform')}</h3>
          <ul className={col}>
            <li><Link className={a} to="/projects">{t('nav.projects')}</Link></li>
            <li><Link className={a} to="/investors">{t('nav.investors')}</Link></li>
            <li><Link className={a} to="/#how">{t('nav.howItWorks')}</Link></li>
            <li><Link className={a} to="/#faq">{t('nav.faq')}</Link></li>
          </ul>
        </div>
        <div>
          <h3 className="mb-4 font-bold !text-white">{t('footer.join')}</h3>
          <ul className={col}>
            <li><Link className={a} to="/register/investor">{t('nav.asInvestor')}</Link></li>
            <li><Link className={a} to="/register/owner">{t('nav.asOwner')}</Link></li>
            <li><Link className={a} to="/login">{t('nav.login')}</Link></li>
          </ul>
        </div>
        <div>
          <h3 className="mb-4 font-bold !text-white">{t('common.language')}</h3>
          <ul className={col}>
            {LANGUAGES.map((l) => (
              <li key={l.code}>
                <button type="button" onClick={() => i18n.changeLanguage(l.code)} className={`${a} ${i18n.language === l.code ? 'font-bold text-white' : ''}`}>{l.label}</button>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10">
        <p className="container-x py-6 text-sm text-white/60">© {new Date().getFullYear()} Link Idea. {t('footer.rights')}</p>
      </div>
    </footer>
  );
}
