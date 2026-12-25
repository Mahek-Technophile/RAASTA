import { Link } from "react-router-dom";

interface LogoProps {
  variant?: "dark" | "light";
  compact?: boolean;
  to?: string;
  className?: string;
}

/** Original RAASTA wordmark: a route that bends into a spark of progress. */
export function LogoMark({ className = "h-10 w-10" }: { className?: string }) {
  return (
    <svg viewBox="0 0 56 56" className={className} role="img" aria-label="RAASTA mark">
      <rect width="56" height="56" rx="15" fill="#0A1A2B" />
      <path
        d="M11 41c6.2-17.6 19.6-27 32.6-27"
        fill="none"
        stroke="#2FB5A6"
        strokeWidth="3.8"
        strokeLinecap="round"
        strokeDasharray="1.6 8"
      />
      <circle cx="15" cy="40" r="5.4" fill="#FCFAF5" />
      <circle cx="15" cy="40" r="2.1" fill="#0A1A2B" />
      <path d="M35 17l9.6 16.7-8.8-1.8-3.6 10.6-5.4-16.9 8 1.7z" fill="#F09A45" />
    </svg>
  );
}

export function Logo({ variant = "dark", compact = false, to = "/", className = "" }: LogoProps) {
  const primary = variant === "dark" ? "text-ink-950" : "text-sand-50";
  const secondary = variant === "dark" ? "text-ink-500" : "text-ink-300";
  return (
    <Link to={to} className={`group inline-flex items-center gap-3 ${className}`} aria-label="RAASTA home">
      <LogoMark className="h-10 w-10 shrink-0 transition group-hover:scale-[1.03]" />
      {!compact && (
        <span className="flex flex-col leading-none">
          <span className={`font-display text-[26px] font-semibold tracking-[-0.03em] ${primary}`}>RAASTA</span>
          <span className={`mt-1 text-[9.5px] font-bold uppercase tracking-[0.2em] ${secondary}`}>
            Regulatory Assistance &amp; Smart Trade Access
          </span>
        </span>
      )}
    </Link>
  );
}
