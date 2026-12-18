import { Briefcase } from 'lucide-react';
import { categoryIcons } from '../data/sample';

/** Localised category name from an API category object ({name_ar, name_fr, name_en}). */
export function categoryName(category, lang) {
  if (!category) return '';
  return category[`name_${lang}`] || category.name_en || category.name_fr || category.name_ar || '';
}

/** Icon for a category slug; unknown slugs (admin-created categories) get a neutral icon. */
export function categoryIcon(category) {
  return categoryIcons[category?.slug] || Briefcase;
}

/** API money values arrive as decimal strings ("5000000.00"). Returns a number or null. */
export function toAmount(value) {
  if (value === null || value === undefined || value === '') return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}

/** Locations are free text in the API; use the taxonomy label when the value is a known key. */
export function locationLabel(t, location) {
  if (!location) return '';
  return t(`taxonomy.locations.${location}`, { defaultValue: location });
}
