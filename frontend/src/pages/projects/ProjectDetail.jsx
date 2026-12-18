import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, MapPin, MessageSquare } from 'lucide-react';
import api from '../../api/client';
import Avatar from '../../components/ui/Avatar';
import Button from '../../components/ui/Button';
import { useAuth, ROLE } from '../../context/AuthContext';
import SaveButton from '../../components/projects/SaveButton';
import ContactModal from '../../components/projects/ContactModal';
import { formatDate, formatNumber } from '../../utils/format';
import { categoryIcon, categoryName, locationLabel, toAmount } from '../../utils/project';

function Fact({ label, children }) {
  return (
    <div className="rounded-2xl bg-brand-mist p-4">
      <dt className="text-sm text-brand-muted">{label}</dt>
      <dd className="mt-1 text-lg font-extrabold text-brand-navy">{children}</dd>
    </div>
  );
}

export default function ProjectDetail() {
  const { id } = useParams();
  const { t, i18n } = useTranslation();
  const { isAuthenticated, user } = useAuth();
  const [project, setProject] = useState(null);
  const [state, setState] = useState('loading'); // loading | ready | notFound | error
  const [reloadKey, setReloadKey] = useState(0);
  const [contactOpen, setContactOpen] = useState(false);

  useEffect(() => {
    // Only positive integers are valid ids; avoid a pointless request otherwise.
    if (!/^\d+$/.test(id || '')) {
      setState('notFound');
      return undefined;
    }
    const controller = new AbortController();
    setState('loading');
    api.get(`/projects/${id}`, { signal: controller.signal })
      .then(({ data }) => {
        setProject(data.project);
        setState('ready');
      })
      .catch((err) => {
        if (controller.signal.aborted || err?.code === 'ERR_CANCELED') return;
        setProject(null);
        setState(err?.response?.status === 404 ? 'notFound' : 'error');
      });
    return () => controller.abort();
  }, [id, reloadKey]);

  const back = (
    <Link to="/projects" className="inline-flex items-center gap-2 font-bold text-brand hover:text-brand-deep">
      <ArrowLeft aria-hidden="true" className="h-4 w-4 rtl:rotate-180" />
      {t('projects.detail.back')}
    </Link>
  );

  if (state === 'loading') {
    return (
      <section className="container-x py-12" role="status" aria-label={t('projects.loading')}>
        <div className="h-8 w-40 animate-pulse rounded bg-white" />
        <div className="mt-6 h-64 animate-pulse rounded-3xl bg-white shadow-soft" />
      </section>
    );
  }

  if (state === 'notFound' || state === 'error') {
    const missing = state === 'notFound';
    return (
      <section className="container-x flex min-h-[50vh] flex-col items-start justify-center py-16">
        <h1 className="text-3xl font-extrabold">{t(missing ? 'projects.detail.notFoundTitle' : 'projects.detail.errorTitle')}</h1>
        <p className="mt-3 max-w-lg text-lg text-brand-muted">{t(missing ? 'projects.detail.notFoundText' : 'projects.errors.network')}</p>
        <div className="mt-8 flex flex-wrap items-center gap-4">
          {!missing && <Button type="button" onClick={() => setReloadKey((k) => k + 1)}>{t('projects.retry')}</Button>}
          {back}
        </div>
      </section>
    );
  }

  const Icon = categoryIcon(project.category);
  const amount = toAmount(project.amount_required);
  const expected = toAmount(project.expected_value);
  const money = (n) => `${formatNumber(n, i18n.language)} ${t('common.da')}`;
  const location = locationLabel(t, project.location);

  // The backend only includes `status` for the owner or an admin. For a
  // regular investor, seeing the project at all means it is approved
  // (non-approved projects return 404 to non-owners). Treat missing status
  // as approved so the Save / Contact buttons appear.
  const isApprovedForViewer =
    project.status === 'approved' || project.status === undefined;

  const canInteract =
    isAuthenticated &&
    user?.role === ROLE.INVESTOR &&
    isApprovedForViewer &&
    project.owner?.id !== user?.id;

  return (
    <section className="container-x py-10 sm:py-14">
      {back}

      {project.status && project.status !== 'approved' && (
        <div role="status" className="mt-6 rounded-2xl bg-amber-50 p-4 text-amber-800">
          <p className="font-bold">{t(`projects.status.${project.status}`, { defaultValue: project.status })}</p>
          {project.rejection_reason && (
            <p className="mt-1 text-sm">{t('projects.detail.rejectionReason')}: {project.rejection_reason}</p>
          )}
        </div>
      )}

      <article className="mt-6 overflow-hidden rounded-3xl border border-brand/10 bg-white shadow-soft">
        <header className="relative overflow-hidden bg-brand-gradient px-6 py-10 sm:px-10 sm:py-14">
          <Icon aria-hidden="true" className="absolute -bottom-10 end-6 h-56 w-56 text-white/15" strokeWidth={1.2} />
          <div className="relative flex flex-wrap items-center gap-3">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white/95 px-3 py-1 text-sm font-bold text-brand-deep">
              <Icon className="h-4 w-4" aria-hidden="true" />
              {categoryName(project.category, i18n.language)}
            </span>
            {project.stage && (
              <span className="rounded-full bg-white/20 px-3 py-1 text-sm font-bold text-white">
                {t(`taxonomy.stages.${project.stage}`, { defaultValue: project.stage })}
              </span>
            )}
          </div>
          <h1 className="relative mt-5 max-w-3xl text-3xl font-extrabold !text-white sm:text-4xl rtl:leading-[1.35]">{project.title}</h1>
          {location && (
            <p className="relative mt-3 inline-flex items-center gap-1.5 text-white/85">
              <MapPin className="h-4 w-4" aria-hidden="true" />{location}
            </p>
          )}

          {canInteract && (
            <div className="relative mt-6 flex flex-wrap gap-3">
              <SaveButton projectId={project.id} />
              <button
                type="button"
                onClick={() => setContactOpen(true)}
                className="inline-flex items-center gap-2 rounded-lg bg-white/15 px-4 py-2.5 text-sm font-semibold text-white backdrop-blur transition hover:bg-white/25"
              >
                <MessageSquare className="h-4 w-4" aria-hidden="true" />
                {t('projects.actions.contact')}
              </button>
            </div>
          )}
        </header>

        <div className="grid gap-10 p-6 sm:p-10 lg:grid-cols-[1fr_20rem]">
          <div>
            {project.summary && <p className="text-lg font-medium text-brand-ink">{project.summary}</p>}

            {project.description && (
              <div className="mt-8">
                <h2 className="text-xl font-extrabold">{t('projects.detail.description')}</h2>
                <p className="mt-3 whitespace-pre-line text-brand-ink/90">{project.description}</p>
              </div>
            )}

            {project.business_model && (
              <div className="mt-8">
                <h2 className="text-xl font-extrabold">{t('projects.detail.businessModel')}</h2>
                <p className="mt-3 whitespace-pre-line text-brand-ink/90">{project.business_model}</p>
              </div>
            )}
          </div>

          <aside className="space-y-6">
            <dl className="grid gap-3">
              <Fact label={t('projects.detail.amountRequired')}>{amount === null ? '—' : money(amount)}</Fact>
              {expected !== null && <Fact label={t('projects.detail.expectedValue')}>{money(expected)}</Fact>}
              {project.created_at && <Fact label={t('projects.detail.published')}>{formatDate(project.created_at, i18n.language)}</Fact>}
            </dl>

            {project.owner?.full_name && (
              <div className="rounded-2xl border border-brand/10 p-4">
                <p className="text-sm text-brand-muted">{t('projects.detail.owner')}</p>
                <div className="mt-3 flex items-center gap-3">
                  <Avatar name={project.owner.full_name} src={project.owner.avatar_path || undefined} size={48} />
                  <p className="font-extrabold text-brand-navy">{project.owner.full_name}</p>
                </div>
              </div>
            )}
          </aside>
        </div>
      </article>

      {canInteract && (
        <ContactModal
          open={contactOpen}
          onClose={() => setContactOpen(false)}
          recipientId={project.owner.id}
          projectId={project.id}
          projectTitle={project.title}
        />
      )}
    </section>
  );
}