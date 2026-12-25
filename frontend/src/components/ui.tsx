import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  FileText,
  Info,
  Lock,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  DOC_STATUS_STYLES,
  READINESS_STYLES,
  ROUTE_OUTCOME_STYLES,
  type ChecklistCard,
} from "../types";

export function Eyebrow({ children, light = false }: { children: ReactNode; light?: boolean }) {
  return (
    <p className={`text-[11px] font-bold uppercase tracking-[0.2em] ${light ? "text-teal-300" : "text-teal-700"}`}>
      {children}
    </p>
  );
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
  icon,
}: {
  eyebrow: string;
  title: string;
  description?: ReactNode;
  actions?: ReactNode;
  icon?: ReactNode;
}) {
  return (
    <header className="mb-7 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between print:mb-4">
      <div className="max-w-3xl">
        <div className="mb-2 flex items-center gap-2">
          {icon && <span className="text-teal-600">{icon}</span>}
          <Eyebrow>{eyebrow}</Eyebrow>
        </div>
        <h1 className="font-display text-[32px] font-semibold leading-[1.08] text-ink-950 sm:text-[40px]">{title}</h1>
        {description && <div className="mt-3 text-[15px] leading-relaxed text-ink-600">{description}</div>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5 no-print">{actions}</div>}
    </header>
  );
}

export function RouteOutcomeBadge({ outcome, label }: { outcome: string; label?: string }) {
  const style = ROUTE_OUTCOME_STYLES[outcome] ?? ROUTE_OUTCOME_STYLES.ACTION_REQUIRED;
  return (
    <span className={`chip border ${style.badge}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />
      {label ?? style.label}
    </span>
  );
}

export function ReadinessBadge({ status, label }: { status: string; label?: string }) {
  const style = READINESS_STYLES[status] ?? READINESS_STYLES.ACTION_REQUIRED;
  return (
    <span className={`chip border ${style.badge}`}>
      <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: style.ring }} />
      {label ?? status.replaceAll("_", " ")}
    </span>
  );
}

export function DocStatusBadge({ status, label }: { status: string; label?: string }) {
  const style = DOC_STATUS_STYLES[status] ?? DOC_STATUS_STYLES.NOT_UPLOADED;
  return (
    <span className={`chip border ${style.badge}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />
      {label ?? style.label}
    </span>
  );
}

export function SourceChip({ sourceId }: { sourceId?: string | null }) {
  if (!sourceId) return null;
  return (
    <span className="inline-flex items-center gap-1 rounded-md border border-ink-200/70 bg-ink-50 px-1.5 py-0.5 font-mono text-[10px] font-medium text-ink-500">
      {sourceId}
    </span>
  );
}

export function ScoreRing({
  percent,
  size = 92,
  stroke = 8,
  color = "#12968B",
  label,
  sublabel,
  dark = false,
}: {
  percent: number;
  size?: number;
  stroke?: number;
  color?: string;
  label?: string;
  sublabel?: string;
  dark?: boolean;
}) {
  const clamped = Math.max(0, Math.min(100, Math.round(percent)));
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;
  return (
    <div className="relative inline-flex shrink-0 items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90" aria-hidden="true">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={dark ? "rgba(255,255,255,0.12)" : "#EAF0F4"}
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 500ms ease" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className={`font-display text-xl font-semibold leading-none ${dark ? "text-sand-50" : "text-ink-950"}`}>
          {label ?? `${clamped}%`}
        </span>
        {sublabel && (
          <span className={`mt-1 text-[9px] font-bold uppercase tracking-[0.12em] ${dark ? "text-ink-300" : "text-ink-500"}`}>
            {sublabel}
          </span>
        )}
      </div>
    </div>
  );
}

export function Callout({
  tone = "info",
  title,
  children,
  className = "",
}: {
  tone?: "info" | "warn" | "danger" | "success" | "neutral";
  title?: ReactNode;
  children?: ReactNode;
  className?: string;
}) {
  const styles: Record<string, { wrap: string; icon: ReactNode }> = {
    info: { wrap: "border-sky-200 bg-sky-50 text-sky-900", icon: <Info className="h-4 w-4 text-sky-600" /> },
    warn: { wrap: "border-saffron-200 bg-saffron-100/70 text-saffron-700", icon: <AlertTriangle className="h-4 w-4 text-saffron-600" /> },
    danger: { wrap: "border-rose-500/25 bg-rose-50 text-rose-600", icon: <ShieldAlert className="h-4 w-4 text-rose-500" /> },
    success: { wrap: "border-teal-200 bg-teal-50 text-teal-700", icon: <CheckCircle2 className="h-4 w-4 text-teal-600" /> },
    neutral: { wrap: "border-ink-200 bg-ink-50 text-ink-700", icon: <Info className="h-4 w-4 text-ink-500" /> },
  };
  const style = styles[tone];
  return (
    <div className={`flex gap-3 rounded-2xl border px-4 py-3.5 text-[13px] leading-relaxed ${style.wrap} ${className}`}>
      <span className="mt-0.5 shrink-0">{style.icon}</span>
      <div className="min-w-0">
        {title && <p className="font-semibold">{title}</p>}
        {children && <div className={title ? "mt-1 opacity-90" : ""}>{children}</div>}
      </div>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: ReactNode;
  title: string;
  description?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="card flex flex-col items-center px-6 py-12 text-center">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-teal-50 text-teal-600">
        {icon ?? <FileText className="h-6 w-6" />}
      </div>
      <h3 className="font-display text-2xl font-semibold text-ink-950">{title}</h3>
      {description && <div className="mt-2 max-w-md text-sm leading-relaxed text-ink-600">{description}</div>}
      {action && <div className="mt-5 flex flex-wrap justify-center gap-2.5">{action}</div>}
    </div>
  );
}

export function LoadingBlock({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="card flex flex-col items-center justify-center gap-3 px-6 py-14 text-center">
      <div className="h-8 w-8 animate-spin rounded-full border-[3px] border-ink-200 border-t-teal-500" />
      <p className="text-sm font-medium text-ink-500">{label}</p>
    </div>
  );
}

export function InlineSpinner({ className = "h-4 w-4" }: { className?: string }) {
  return <span className={`inline-block animate-spin rounded-full border-2 border-current border-t-transparent ${className}`} />;
}

export function SyntheticBadge({ className = "" }: { className?: string }) {
  return (
    <span className={`chip border border-saffron-300/80 bg-saffron-100 text-saffron-700 ${className}`}>
      <Sparkles className="h-3 w-3" />
      Synthetic demo data
    </span>
  );
}

export function NotApprovalNote({ className = "" }: { className?: string }) {
  return (
    <p className={`flex items-start gap-2 text-xs leading-relaxed text-ink-500 ${className}`}>
      <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-ink-400" />
      <span>
        RAASTA is an independent preparation assistant, not MSEDCL or a government portal. A draft or readiness report is not an
        approval, eligibility certificate or guarantee of connection.
      </span>
    </p>
  );
}

export function SourceLink({ href, children }: { href?: string | null; children: ReactNode }) {
  if (!href) return <>{children}</>;
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer noopener"
      className="inline-flex items-center gap-1 font-semibold text-teal-700 underline decoration-teal-500/40 underline-offset-4 transition hover:text-teal-600"
    >
      {children}
      <ArrowUpRight className="h-3.5 w-3.5" />
    </a>
  );
}

export function PriorityBadge({ priority }: { priority: string }) {
  const map: Record<string, string> = {
    HIGH: "border-rose-500/25 bg-rose-50 text-rose-600",
    MEDIUM: "border-saffron-200 bg-saffron-100 text-saffron-700",
    PRE_RELEASE: "border-ink-200 bg-ink-50 text-ink-700",
    LOW: "border-ink-200 bg-ink-50 text-ink-600",
  };
  const label = priority === "PRE_RELEASE" ? "Before connection release" : priority.charAt(0) + priority.slice(1).toLowerCase();
  return <span className={`chip border ${map[priority] ?? map.LOW}`}>{label}</span>;
}

export function DocTrustNote() {
  return (
    <p className="flex items-start gap-2 rounded-xl border border-ink-200/70 bg-ink-50/70 px-3 py-2.5 text-[11.5px] leading-relaxed text-ink-500">
      <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600" />
      <span>
        OCR extraction and field matching do not prove authenticity, legal validity, ownership or government acceptance. A human must
        review the original document.
      </span>
    </p>
  );
}

export function StepNumber({ index, tone = "teal" }: { index: number; tone?: "teal" | "saffron" | "ink" }) {
  const styles: Record<string, string> = {
    teal: "bg-teal-600 text-white",
    saffron: "bg-saffron-500 text-white",
    ink: "bg-ink-950 text-sand-50",
  };
  return (
    <span className={`flex h-8 w-8 items-center justify-center rounded-full font-display text-sm font-semibold ${styles[tone]}`}>
      {String(index).padStart(2, "0")}
    </span>
  );
}

export function CardStatusIcon({ status }: { status: string }) {
  if (status === "MATCHED_NEEDS_HUMAN_REVIEW") return <CheckCircle2 className="h-4 w-4 text-teal-600" />;
  if (status === "EXTRACTED_NEEDS_CONFIRMATION") return <FileText className="h-4 w-4 text-sky-600" />;
  if (status === "UPLOADED") return <AlertTriangle className="h-4 w-4 text-saffron-600" />;
  return <FileText className="h-4 w-4 text-ink-400" />;
}

export function MiniDocCard({ card }: { card: ChecklistCard }) {
  return (
    <Link
      to="/documents"
      className="flex items-center justify-between gap-3 rounded-2xl border border-ink-100 bg-white px-3.5 py-3 transition hover:border-teal-200 hover:bg-teal-50/40"
    >
      <span className="flex min-w-0 items-center gap-2.5">
        <CardStatusIcon status={card.status} />
        <span className="truncate text-[13px] font-semibold text-ink-800">{card.short_title}</span>
      </span>
      <DocStatusBadge status={card.status} label={card.status.replaceAll("_", " ").toLowerCase()} />
    </Link>
  );
}
