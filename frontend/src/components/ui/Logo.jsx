import { Link } from 'react-router-dom';

/** The official Link Idea mark (unchanged) next to the wordmark. `light` renders a white version for dark backgrounds. */
export default function Logo({ light = false, className = '' }) {
  return (
    <Link to="/" className={`inline-flex items-center gap-2.5 ${className}`} aria-label="Link Idea">
      <img
        src="/logo-mark.png"
        alt=""
        width="40"
        height="40"
        className={`h-10 w-10 object-contain ${light ? 'brightness-0 invert' : ''}`}
      />
      <span className={`text-xl font-extrabold tracking-tight ${light ? 'text-white' : 'text-brand-navy'}`} style={{ fontFamily: "'DM Sans', sans-serif" }}>
        Link Idea
      </span>
    </Link>
  );
}
