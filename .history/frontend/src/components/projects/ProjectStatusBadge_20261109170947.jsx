import { useTranslation } from 'react-i18next';

const STYLES = {
  pending:  'bg-amber-100 text-amber-800 border-amber-200',
  approved: 'bg-green-100 text-green-800 border-green-200',
  rejected: 'bg-red-100 text-red-800 border-red-200',
  hidden:   'bg-gray-100 text-gray-700 border-gray-200',
};

export default function ProjectStatusBadge({ status, className = '' }) {
  const { t } = useTranslation();
  const cls = STYLES[status] || STYLES.pending;
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls} ${className}`}>
      {t(`ownerProjects.status.${status}`, status)}
    </span>
  );
}