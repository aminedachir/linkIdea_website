/** Start-aligned section title + optional subtitle. `action` renders at the opposite edge. */
export default function SectionHeading({ title, subtitle, action, light = false }) {
  return (
    <div className="mb-10 flex flex-wrap items-end justify-between gap-4 sm:mb-14">
      <div className="max-w-2xl">
        <h2 className={`text-3xl font-extrabold leading-tight sm:text-4xl rtl:leading-[1.35] ${light ? '!text-white' : ''}`}>{title}</h2>
        {subtitle && <p className={`mt-3 text-lg ${light ? 'text-white/75' : 'text-brand-muted'}`}>{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}
