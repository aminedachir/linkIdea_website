import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import ar from './locales/ar.json';
import fr from './locales/fr.json';
import en from './locales/en.json';

/**
 * To add a language: 1) create locales/<code>.json  2) import it below
 * 3) add one entry to LANGUAGES. Nothing else needs to change.
 */
export const LANGUAGES = [
  { code: 'ar', label: 'العربية', dir: 'rtl' },
  { code: 'fr', label: 'Français', dir: 'ltr' },
  { code: 'en', label: 'English', dir: 'ltr' },
];

const resources = { ar: { translation: ar }, fr: { translation: fr }, en: { translation: en } };

function applyLanguage(code) {
  const lang = LANGUAGES.find((l) => l.code === code) || LANGUAGES[0];
  document.documentElement.lang = lang.code;
  document.documentElement.dir = lang.dir;
  try { localStorage.setItem('li_lang', lang.code); } catch { /* storage unavailable */ }
}

let saved = 'ar';
try { saved = localStorage.getItem('li_lang') || 'ar'; } catch { /* ignore */ }

i18n.use(initReactI18next).init({
  resources,
  lng: LANGUAGES.some((l) => l.code === saved) ? saved : 'ar',
  fallbackLng: 'ar',
  interpolation: { escapeValue: false },
  returnObjects: true,
});

applyLanguage(i18n.language);
i18n.on('languageChanged', applyLanguage);

export default i18n;
