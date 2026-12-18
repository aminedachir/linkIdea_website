// Latin digits in every language (common usage in Algeria).
const localeFor = (lang) => (lang === 'ar' ? 'ar-DZ-u-nu-latn' : lang === 'fr' ? 'fr-DZ' : 'en');

export function compact(value, lang) {
  return new Intl.NumberFormat(localeFor(lang), {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(value);
}

export function formatNumber(value, lang) {
  return new Intl.NumberFormat(localeFor(lang)).format(value);
}

export function formatDate(iso, lang) {
  return new Intl.DateTimeFormat(localeFor(lang), { day: 'numeric', month: 'long', year: 'numeric' }).format(new Date(iso));
}
