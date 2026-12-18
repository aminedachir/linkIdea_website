const palette = ['from-brand-deep to-brand', 'from-brand to-brand-sky', 'from-brand-navy to-brand-deep'];

/** Initials avatar. Used until real profile pictures are uploaded (Phase 2). */
export default function Avatar({ name, src, size = 56, index = 0 }) {
  const initials = name.split(' ').map((p) => p[0]).slice(0, 2).join('');
  if (src) return <img src={src} alt={name} width={size} height={size} className="rounded-full object-cover" style={{ width: size, height: size }} />;
  return (
    <span
      aria-hidden="true"
      className={`inline-flex shrink-0 items-center justify-center rounded-full bg-gradient-to-br font-bold text-white ${palette[index % palette.length]}`}
      style={{ width: size, height: size, fontSize: size * 0.34 }}
    >
      {initials}
    </span>
  );
}
