import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import api from '../../../api/client';
import ProjectStatusBadge from '../../../components/projects/ProjectStatusBadge';

function formatMoney(value, lang) {
  if (value == null) return '—';
  try {
    return new Intl.NumberFormat(lang, { style: 'currency', currency: 'DZD', maximumFractionDigits: 0 }).format(Number(value));
  } catch { return `${value} DA`; }
}

export default function OwnerProjectDetail() {
  const { t, i18n } = useTranslation();
  const { id } = useParams();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    api.get(`/projects/${id}`)
      .then(({ data }) => { if (!cancelled) setProject(data.project); })
      .catch((err) => {
        if (cancelled) return;
        const code = err?.response?.data?.error?.code;
        setError(code === 'not_found' ? t('ownerProjects.detail.notFound') : t('ownerProjects.errors.loadFailed'));
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [id, t]);

  const onDelete = async () => {
    if (!window.confirm(t('ownerProjects.detail.confirmDelete'))) return;
    setDeleting(true);
    try {
      await api.delete(`/projects/${id}`);
      navigate('/dashboard/owner/projects', { replace: true });
    } catch (err) {
      setError(err?.response?.data?.error?.message || t('auth.errors.generic'));
      setDeleting(false);
    }
  };

  if (loading) return <section className="container-x py-12 text-brand-muted">{t('ownerProjects.detail.loading')}</section>;
  if (error) return (
    <section className="container-x py-12">
      <div className="rounded-lg bg-red-50 p-4 text-red-700">{error}</div>
      <Link to="/dashboard/owner/projects" className="mt-4 inline-block text-brand hover:underline">
        ← {t('ownerProjects.detail.back')}
      </Link>
    </section>
  );
  if (!project) return null;

  const canEdit = project.status === 'pending' || project.status === 'rejected';

  return (
    <section className="container-x py-12">
      <div className="mx-auto w-full max-w-3xl">
        <Link to="/dashboard/owner/projects" className="text-sm text-brand-muted hover:text-brand-ink">
          ← {t('ownerProjects.detail.back')}
        </Link>

        <div className="mt-4 rounded-2xl bg-white p-8 shadow-soft">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <h1 className="text-3xl font-extrabold text-brand-ink">{project.title}</h1>
            <ProjectStatusBadge status={project.status} />
          </div>

          {project.status === 'rejected' && project.rejection_reason && (
            <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
              <strong>{t('ownerProjects.detail.reason')}:</strong> {project.rejection_reason}
            </div>
          )}

          <p className="mt-4 text-brand-ink">{project.summary}</p>

          <div className="mt-6 grid grid-cols-2 gap-4 border-t border-brand-mist pt-4 text-sm sm:grid-cols-4">
            <div>
              <div className="text-brand-muted">{t('ownerProjects.detail.category')}</div>
              <div className="font-semibold text-brand-ink">{t(`taxonomy.categories.${project.category?.slug}`, project.category?.slug)}</div>
            </div>
            <div>
              <div className="text-brand-muted">{t('ownerProjects.detail.stage')}</div>
              <div className="font-semibold text-brand-ink">{t(`taxonomy.stages.${project.stage}`, project.stage)}</div>
            </div>
            <div>
              <div className="text-brand-muted">{t('ownerProjects.detail.amount')}</div>
              <div className="font-semibold text-brand-ink">{formatMoney(project.amount_required, i18n.language)}</div>
            </div>
            <div>
              <div className="text-brand-muted">{t('ownerProjects.detail.expected')}</div>
              <div className="font-semibold text-brand-ink">{formatMoney(project.expected_value, i18n.language)}</div>
            </div>
          </div>

          {project.location && (
            <div className="mt-4 text-sm">
              <span className="text-brand-muted">{t('ownerProjects.detail.location')}: </span>
              <span className="text-brand-ink">{project.location}</span>
            </div>
          )}

          {project.business_model && (
            <div className="mt-4 text-sm">
              <span className="text-brand-muted">{t('ownerProjects.detail.businessModel')}: </span>
              <span className="text-brand-ink">{project.business_model}</span>
            </div>
          )}

          <div className="mt-6 border-t border-brand-mist pt-4">
            <h2 className="text-sm font-semibold text-brand-muted">{t('ownerProjects.detail.description')}</h2>
            <p className="mt-2 whitespace-pre-line text-brand-ink">{project.description}</p>
          </div>

          <div className="mt-8 flex flex-wrap gap-2">
            {canEdit && (
              <>
                <Link to={`/dashboard/owner/projects/${project.id}/edit`}
                  className="rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-deep">
                  {t('ownerProjects.detail.edit')}
                </Link>
                <button type="button" onClick={onDelete} disabled={deleting}
                  className="rounded-lg border border-red-200 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50 disabled:opacity-60">
                  {deleting ? t('ownerProjects.detail.deleting') : t('ownerProjects.detail.delete')}
                </button>
              </>
            )}
            {project.status === 'approved' && (
              <Link to={`/projects/${project.id}`}
                className="rounded-lg border border-brand-mist px-4 py-2 text-sm font-semibold text-brand-ink hover:border-brand">
                {t('ownerProjects.detail.viewPublic')}
              </Link>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}