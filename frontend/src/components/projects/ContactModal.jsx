import { useState } from 'react';
import { X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import api from '../../api/client';

export default function ContactModal({ open, onClose, recipientId, projectId, projectTitle }) {
  const { t } = useTranslation();
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [sent, setSent] = useState(false);

  if (!open) return null;

  const reset = () => {
    setMessage('');
    setError(null);
    setSent(false);
    setLoading(false);
  };

  const close = () => { reset(); onClose(); };

  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    if (!message.trim()) { setError(t('contacts.errors.messageRequired')); return; }
    setLoading(true);
    try {
      await api.post('/contacts', {
        recipient_id: recipientId,
        project_id: projectId || undefined,
        message: message.trim(),
      });
      setSent(true);
    } catch (err) {
      setError(err?.response?.data?.error?.message || t('contacts.errors.sendFailed'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      onClick={(e) => { if (e.target === e.currentTarget) close(); }}
    >
      <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-lift">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-extrabold text-brand-ink">{t('contacts.modal.title')}</h2>
            {projectTitle && (
              <p className="mt-1 text-sm text-brand-muted">{t('contacts.modal.about')}: {projectTitle}</p>
            )}
          </div>
          <button type="button" onClick={close} className="text-brand-muted hover:text-brand-ink" aria-label={t('contacts.modal.close')}>
            <X className="h-5 w-5" />
          </button>
        </div>

        {sent ? (
          <div className="mt-6 rounded-lg bg-green-50 p-4 text-sm text-green-800">
            {t('contacts.modal.sent')}
          </div>
        ) : (
          <form onSubmit={submit} noValidate className="mt-4">
            {error && <div className="mb-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}
            <label className="mb-1 block text-sm font-medium text-brand-ink">{t('contacts.modal.message')}</label>
            <textarea
              rows={5}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              disabled={loading}
              placeholder={t('contacts.modal.placeholder')}
              className="w-full rounded-lg border border-brand-mist bg-white px-3 py-2 outline-none focus:border-brand focus:ring-2 focus:ring-brand/20"
            />
            <div className="mt-4 flex justify-end gap-2">
              <button type="button" onClick={close} disabled={loading}
                className="rounded-lg border border-brand-mist px-4 py-2 text-sm font-medium text-brand-ink hover:border-brand">
                {t('contacts.modal.cancel')}
              </button>
              <button type="submit" disabled={loading}
                className="rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-deep disabled:opacity-60">
                {loading ? t('contacts.modal.sending') : t('contacts.modal.send')}
              </button>
            </div>
          </form>
        )}

        {sent && (
          <div className="mt-4 flex justify-end">
            <button type="button" onClick={close}
              className="rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-deep">
              {t('contacts.modal.done')}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}