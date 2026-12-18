import { Link } from 'react-router-dom';

const base =
  'inline-flex items-center justify-center gap-2 rounded-xl px-5 py-3 text-[15px] font-bold transition-all duration-200 disabled:opacity-60';

const variants = {
  primary: 'bg-brand-gradient text-white shadow-soft hover:-translate-y-0.5 hover:shadow-lift',
  outline: 'border border-brand/30 bg-white text-brand-deep hover:border-brand hover:bg-brand-mist',
  ghost: 'text-brand-ink hover:bg-brand-mist',
  light: 'bg-white text-brand-deep hover:bg-brand-mist',
  ghostLight: 'border border-white/30 text-white hover:bg-white/10',
};

/** Renders a router Link when `to` is given, an <a> for `href`, otherwise a <button>. */
export default function Button({ to, href, variant = 'primary', className = '', children, ...rest }) {
  const cls = `${base} ${variants[variant]} ${className}`;
  if (to) return <Link to={to} className={cls} {...rest}>{children}</Link>;
  if (href) return <a href={href} className={cls} {...rest}>{children}</a>;
  return <button className={cls} {...rest}>{children}</button>;
}
