import { useEffect, useState } from 'react';
import { Bookmark, BookmarkCheck } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import api from '../../api/client';
import { useAuth, ROLE } from '../../context/AuthContext';

export default function SaveButton({ projectId }) {
  const { t } = useTranslation();
  const { isAuthenticated, user } = useAuth();
  const [saved, setSaved] = useState(null); // null = unknown, false/true = state
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!isAuthenticated || user?.role !== ROLE.INVESTOR) return;
    let cancelled = false;
    api.get('/saved', { params: { per_page: 100 } })
      .then(({ data }) => {
        if (cancelled) return;
        const items = data.projects || [];
        setSaved(items.some((p) => p.id === Number(projectId)));
      })
      .catch(() => { if (!cancelled) setSaved(false); });
    return () => { cancelled = true; };
  }, [isAuthenticated, user?.role, projectId]);

  if (!isAuthenticated || user?.role !== ROLE.INVESTOR) return null;

  const toggle = async () => {
    if (loading) return;
    setLoading(true);
    try {
      if (saved) {
        await api.delete(`/projects/${projectId}/save`);
        setSaved(false);
      } else {
        await api.post(`/projects/${projectId}/save`);
        setSaved(true);
      }
    } catch (err) {
      alert(err?.response?.data?.error?.message || t('projects.actions.saveFailed'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <button
      type="button"
      onClick={toggle}
      disabled={loading || saved === null}
      className={
        'inline-flex items-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold transition disabled:opacity-60 ' +
        (saved
          ? 'bg-brand text-white hover:bg-brand-deep'
          : 'border border-brand/20 text-brand-ink hover:border-brand')
      }
    >
      {saved ? (
        <><BookmarkCheck className="h-4 w-4" aria-hidden="true" />{t('projects.actions.saved')}</>
      ) : (
        <><Bookmark className="h-4 w-4" aria-hidden="true" />{t('projects.actions.save')}</>
      )}
    </button>
  );
}