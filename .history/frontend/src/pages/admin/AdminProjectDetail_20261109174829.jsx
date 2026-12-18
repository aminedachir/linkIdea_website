import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import api from '../../api/client';
import AdminTabs from '../../components/admin/AdminTabs';
import ProjectStatusBadge from '../../components/projects/ProjectStatusBadge';

function formatMoney(value, lang) {
  if (value == null) return '—';
  try {
    return new Intl.NumberFormat(lang, { style: 'currency', currency: 'DZD', maximumFractionDigits: 0 }).format(Number(value));
  } catch { return `${value} DA`; }
}

export default function AdminProjectDetail() {
  const { t, i18n } = useTranslation();
  const { id } = useParams();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [acting, setActing] = useState(false);
  const [rejectReason, setRejectReason] = useState('');
  const [showReject, setShowReject] = useState(false);

  const load = () => {
    setLoading(true);
    api.get(`/admin/projects/${id}`)
      .then(({ data }) => setProject(data.project))
      .catch((err) => setError(err?.response?.data?.error?.message || t('admin.projects.loadFailed')))
      .finally(() => setLoading(false));
  };
  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [id]);

  const approve = async () => {
    setActing(true);
    try {
      await api.post(`/admin/projects/${id}/approve`);
      load();
    } catch (err) {
      alert(err?.response?.data?.error?.message || t('admin.projects.actionFailed'));
    } finally { setActing(false); }
  };

  const reject = async () => {
    if (!rejectReason.trim()) { alert(t('admin.projects.reasonRequired')); return; }
    setActing(true);
    try {
      await api.post(`/admin/projects/${id}/reject`, { reason: rejectReason.trim() });
      setShowReject(false);
      setRejectReason('');
      load();
    } catch (err) {
      alert(err?.response?.data?.error?.message || t('admin.projects.actionFailed'));
    } finally { setActing(false); }
  };

  if (loading) return <section className="container-x py-12 text-brand-muted">{t('admin.projects.loading')}</section>;
  if (error) return (
    <section className="container-x py-12">
      <div className="rounded-lg bg-red-50 p-4 text-red-700">{error}</div>
      <Link to="/admin/projects" className="mt-4 inline-block text-brand hover:underline">
        ← {t('admin.projects.back')}
      </Link>
    </section>
  );
  if (!project) return null;

  const canAct = project.status === 'pending';

  return (
    <section className="container-x py-10">
      <h1 className="text-2xl font-extrabold text-brand-ink">{t('admin.title')}</h1>
      <AdminTabs />

      <Link to="/admin/projects" className="text-sm text-brand-muted hover:text-brand-ink">
        ← {t('admin.projects.back')}
      </Link>

      <div className="mx-auto mt-4 max-w-3xl rounded-2xl bg-white p-8 shadow-soft">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <h2 className="text-3xl font-extrabold text-brand-ink">{project.title}</h2>
          <ProjectStatusBadge status={project.status} />
        </div>

        {project.status === 'rejected' && project.rejection_reason && (
          <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
            <strong>{t('admin.projects.reason')}:</strong> {project.rejection_reason}
          </div>
        )}

        <p className="mt-4 text-brand-ink">{project.summary}</p>

        <div className="mt-6 grid grid-cols-2 gap-4 border-t border-brand-mist pt-4 text-sm sm:grid-cols-4">
          <div>
            <div className="text-brand-muted">{t('admin.projects.owner')}</div>
            <div className="font-semibold text-brand-ink">{project.owner?.full_name}</div>
          </div>
          <div>
            <div className="text-brand-muted">{t('admin.projects.category')}</div>
            <div className="font-semibold text-brand-ink">{t(`taxonomy.categories.${project.category?.slug}`, project.category?.slug)}</div>
          </div>
          <div>
            <div className="text-brand-muted">{t('admin.projects.stage')}</div>
            <div className="font-semibold text-brand-ink">{t(`taxonomy.stages.${project.stage}`, project.stage)}</div>
          </div>
          <div>
            <div className="text-brand-muted">{t('admin.projects.amount')}</div>
            <div className="font-semibold text-brand-ink">{formatMoney(project.amount_required, i18n.language)}</div>
          </div>
        </div>

        {project.location && (
          <div className="mt-4 text-sm">
            <span className="text-brand-muted">{t('admin.projects.location')}: </span>
            <span className="text-brand-ink">{project.location}</span>
          </div>
        )}

        <div className="mt-6 border-t border-brand-mist pt-4">
          <h3 className="text-sm font-semibold text-brand-muted">{t('admin.projects.description')}</h3>
          <p className="mt-2 whitespace-pre-line text-brand-ink">{project.description}</p>
        </div>

        {canAct && (
          <div className="mt-8 border-t border-brand-mist pt-4">
            {!showReject ? (
              <div className="flex flex-wrap gap-2">
                <button onClick={approve} disabled={acting}
                  className="rounded-lg bg-green-600 px-5 py-2.5 font-semibold text-white hover:bg-green-700 disabled:opacity-60">
                  {t('admin.projects.approve')}
                </button>
                <button onClick={() => setShowReject(true)} disabled={acting}
                  className="rounded-lg bg-red-600 px-5 py-2.5 font-semibold text-white hover:bg-red-700 disabled:opacity-60">
                  {t('admin.projects.reject')}
                </button>
              </div>
            ) : (
              <div>
                <label className="mb-1 block text-sm font-medium text-brand-ink">{t('admin.projects.reasonLabel')}</label>
                <textarea rows={3} value={rejectReason} onChange={(e) => setRejectReason(e.target.value)}
                  className="w-full rounded-lg border border-brand-mist bg-white px-3 py-2" />
                <div className="mt-2 flex gap-2">
                  <button onClick={reject} disabled={acting}
                    className="rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-60">
                    {t('admin.projects.confirmReject')}
                  </button>
                  <button onClick={() => { setShowReject(false); setRejectReason(''); }} disabled={acting}
                    className="rounded-lg border border-brand-mist px-4 py-2 text-sm font-medium text-brand-ink">
                    {t('admin.projects.cancel')}
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}