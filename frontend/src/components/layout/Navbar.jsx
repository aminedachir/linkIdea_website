import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { AnimatePresence, motion } from 'framer-motion';
import { ChevronDown, Menu, X, Briefcase, Lightbulb, LayoutDashboard, LogOut, Shield } from 'lucide-react';
import Logo from '../ui/Logo';
import Button from '../ui/Button';
import LanguageSwitcher from './LanguageSwitcher';
import { LANGUAGES } from '../../i18n';
import { useAuth, ROLE } from '../../context/AuthContext';

const routeLinks = [
  { to: '/projects', key: 'projects' },
  { to: '/investors', key: 'investors' },
];
const anchorLinks = [
  { to: '/#how', key: 'howItWorks' },
  { to: '/#articles', key: 'articles' },
  { to: '/#faq', key: 'faq' },
];

const linkCls = ({ isActive }) =>
  `rounded-lg px-3 py-2 text-[15px] font-bold transition-colors ${isActive ? 'text-brand' : 'text-brand-ink hover:bg-brand-mist'}`;

function JoinMenu() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    const onDown = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    const onKey = (e) => { if (e.key === 'Escape') setOpen(false); };
    document.addEventListener('mousedown', onDown);
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('mousedown', onDown); document.removeEventListener('keydown', onKey); };
  }, []);

  const items = [
    { to: '/register/investor', icon: Briefcase, title: t('nav.asInvestor'), hint: t('nav.asInvestorHint') },
    { to: '/register/owner', icon: Lightbulb, title: t('nav.asOwner'), hint: t('nav.asOwnerHint') },
  ];

  return (
    <div className="relative" ref={ref}>
      <Button type="button" onClick={() => setOpen((o) => !o)} aria-haspopup="menu" aria-expanded={open} className="!px-4 !py-2.5">
        {t('nav.join')}
        <ChevronDown className={`h-4 w-4 transition-transform ${open ? 'rotate-180' : ''}`} aria-hidden="true" />
      </Button>
      <AnimatePresence>
        {open && (
          <motion.div
            role="menu"
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.15 }}
            className="absolute end-0 z-50 mt-2 w-72 rounded-2xl border border-brand/10 bg-white p-2 shadow-lift"
          >
            {items.map(({ to, icon: Icon, title, hint }) => (
              <Link key={to} to={to} role="menuitem" onClick={() => setOpen(false)} className="flex items-start gap-3 rounded-xl p-3 transition-colors hover:bg-brand-mist">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-brand-mist text-brand"><Icon className="h-5 w-5" aria-hidden="true" /></span>
                <span>
                  <span className="block font-bold text-brand-navy">{title}</span>
                  <span className="block text-sm text-brand-muted">{hint}</span>
                </span>
              </Link>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default function Navbar() {
  const { t, i18n } = useTranslation();
  const { isAuthenticated, user, logout } = useAuth();
  const navigate = useNavigate();
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { pathname, hash } = useLocation();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => { setMobileOpen(false); }, [pathname, hash]);

  const handleLogout = async () => {
    await logout();
    setMobileOpen(false);
    navigate('/');
  };

  return (
    <header className={`sticky top-0 z-40 backdrop-blur-md transition-all duration-300 ${scrolled ? 'border-b border-brand/10 bg-white/85 shadow-sm' : 'border-b border-transparent bg-brand-bg/70'}`}>
      <div className="container-x flex h-[72px] items-center justify-between gap-6">
        <Logo />

        <nav className="hidden items-center gap-1 lg:flex" aria-label="Main">
          {routeLinks.map((l) => <NavLink key={l.to} to={l.to} className={linkCls}>{t(`nav.${l.key}`)}</NavLink>)}
          {anchorLinks.map((l) => <Link key={l.to} to={l.to} className="rounded-lg px-3 py-2 text-[15px] font-bold text-brand-ink transition-colors hover:bg-brand-mist">{t(`nav.${l.key}`)}</Link>)}
        </nav>

        <div className="hidden items-center gap-2 lg:flex">
          <LanguageSwitcher />
          {isAuthenticated ? (
            <>
              <Button to="/dashboard" variant="ghost" className="!px-4 !py-2.5">
                <LayoutDashboard className="h-4 w-4" aria-hidden="true" />
                {t('nav.dashboard')}
              </Button>
              {user?.role === ROLE.ADMIN && (
                <Button to="/admin/projects" variant="ghost" className="!px-4 !py-2.5">
                  <Shield className="h-4 w-4" aria-hidden="true" />
                  {t('nav.admin')}
                </Button>
              )}
              <span className="px-2 text-sm font-bold text-brand-navy">{user?.full_name}</span>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2.5 text-[15px] font-bold text-brand-ink transition-colors hover:bg-brand-mist"
              >
                <LogOut className="h-4 w-4" aria-hidden="true" />
                {t('nav.logout')}
              </button>
            </>
          ) : (
            <>
              <Button to="/login" variant="ghost" className="!px-4 !py-2.5">{t('nav.login')}</Button>
              <JoinMenu />
            </>
          )}
        </div>

        <button
          type="button"
          className="inline-flex h-11 w-11 items-center justify-center rounded-xl text-brand-navy hover:bg-brand-mist lg:hidden"
          onClick={() => setMobileOpen((o) => !o)}
          aria-expanded={mobileOpen}
          aria-label={mobileOpen ? t('nav.close') : t('nav.menu')}
        >
          {mobileOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </button>
      </div>

      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.22 }}
            className="overflow-hidden border-t border-brand/10 bg-white lg:hidden"
          >
            <div className="container-x space-y-1 py-4">
              {[...routeLinks, ...anchorLinks].map((l) => (
                <Link key={l.to} to={l.to} className="block rounded-xl px-3 py-3 font-bold text-brand-ink hover:bg-brand-mist">{t(`nav.${l.key}`)}</Link>
              ))}
              <div className="flex gap-2 py-3">
                {LANGUAGES.map((l) => (
                  <button
                    key={l.code}
                    type="button"
                    onClick={() => i18n.changeLanguage(l.code)}
                    className={`flex-1 rounded-xl border px-3 py-2.5 text-sm font-bold ${i18n.language === l.code ? 'border-brand bg-brand-mist text-brand-deep' : 'border-brand/15 text-brand-ink'}`}
                  >
                    {l.label}
                  </button>
                ))}
              </div>
              {isAuthenticated ? (
                <div className="grid gap-2">
                  <Link to="/dashboard" className="block rounded-xl bg-brand-mist px-3 py-3 font-bold text-brand-deep">{t('nav.dashboard')}</Link>
                  {user?.role === ROLE.ADMIN && (
                    <Link to="/admin/projects" className="block rounded-xl bg-brand-mist px-3 py-3 font-bold text-brand-deep">{t('nav.admin')}</Link>
                  )}
                  <button
                    type="button"
                    onClick={handleLogout}
                    className="rounded-xl border border-brand/15 px-3 py-3 text-start font-bold text-brand-ink"
                  >
                    {t('nav.logout')}
                  </button>
                </div>
              ) : (
                <div className="grid gap-2">
                  <Button to="/register/investor">{t('nav.asInvestor')}</Button>
                  <Button to="/register/owner" variant="outline">{t('nav.asOwner')}</Button>
                  <Button to="/login" variant="ghost">{t('nav.login')}</Button>
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  );
}