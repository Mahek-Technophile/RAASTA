import { useState, type ReactNode } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import {
  Building2,
  CheckCircle2,
  ClipboardCheck,
  ExternalLink,
  FileText,
  Files,
  FlaskConical,
  Info,
  Library,
  Menu,
  Mic,
  RefreshCw,
  Route,
  ShieldCheck,
  X,
} from "lucide-react";
import { Logo, LogoMark } from "../components/Logo";
import { LanguageSelector } from "../components/LanguageSelector";
import { ScoreRing, SyntheticBadge } from "../components/ui";
import { useApp } from "../context/AppContext";
import { OFFICIAL_LINKS } from "../types";

const NAV_ITEMS = [
  { to: "/workspace", label: "Voice workspace", icon: Mic, hint: "Talk or type" },
  { to: "/profile", label: "Business profile", icon: Building2, hint: "Applicant, site, chargers" },
  { to: "/route", label: "Regulatory route", icon: Route, hint: "Deterministic decision" },
  { to: "/documents", label: "Document centre", icon: Files, hint: "Checklist, OCR, checks" },
  { to: "/draft", label: "Application draft", icon: FileText, hint: "Draft only, never submitted" },
  { to: "/readiness", label: "Readiness report", icon: ClipboardCheck, hint: "Human review handoff" },
  { to: "/sources", label: "Sources & transparency", icon: Library, hint: "Official register" },
  { to: "/demo", label: "Demo mode", icon: FlaskConical, hint: "Synthetic VoltForge" },
];

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const { detail, session, language, setLanguage, config, refreshAll, busy } = useApp();
  const progress = detail?.application_progress?.percent ?? 0;
  const businessName = detail?.business.name ?? "No workspace open";

  return (
    <div className="flex h-full flex-col">
      <div className="px-5 pb-5 pt-6">
        <Logo variant="light" to="/" />
      </div>

      <div className="mx-4 rounded-2xl border border-white/10 bg-white/[0.055] p-3.5">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-teal-300">
              {detail?.business.is_synthetic ? "Synthetic workspace" : "Current workspace"}
            </p>
            <p className="mt-1 truncate text-[13px] font-semibold text-sand-50" title={businessName}>
              {businessName}
            </p>
            <p className="mt-0.5 text-[11px] text-ink-300">
              {session ? `Session ${session.id.slice(0, 8)}` : "Start by opening the demo"}
            </p>
          </div>
          <ScoreRing
            percent={progress}
            size={54}
            stroke={5}
            color="#2FB5A6"
            dark
            label={`${progress}%`}
            sublabel="filled"
          />
        </div>
        {detail?.business.is_synthetic && <SyntheticBadge className="mt-3 !border-saffron-400/30 !bg-saffron-400/10 !text-saffron-300" />}
      </div>

      <nav className="mt-5 flex-1 space-y-1 overflow-y-auto px-3 pb-4 scroll-thin" aria-label="Workspace sections">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={onNavigate}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-xl px-3 py-2.5 transition ${
                  isActive
                    ? "bg-teal-500/15 text-sand-50 shadow-[inset_0_0_0_1px_rgba(47,181,166,0.25)]"
                    : "text-ink-200 hover:bg-white/[0.06] hover:text-sand-50"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span
                    className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg transition ${
                      isActive ? "bg-teal-500 text-ink-950" : "bg-white/[0.06] text-ink-200 group-hover:bg-white/10"
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                  </span>
                  <span className="min-w-0">
                    <span className="block truncate text-[13px] font-semibold">{item.label}</span>
                    <span className={`block truncate text-[10.5px] ${isActive ? "text-teal-200/80" : "text-ink-400"}`}>
                      {item.hint}
                    </span>
                  </span>
                </>
              )}
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-white/10 px-4 py-4">
        <div className="mb-3 flex items-center justify-between gap-2">
          <LanguageSelector value={language} onChange={(next) => void setLanguage(next)} variant="dark" align="left" />
          <button
            type="button"
            onClick={() => void refreshAll()}
            disabled={busy === "refresh"}
            className="inline-flex h-8 w-8 items-center justify-center rounded-full border border-white/15 bg-white/5 text-ink-200 transition hover:bg-white/10 disabled:opacity-50"
            aria-label="Refresh workspace data"
            title="Refresh workspace data"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${busy === "refresh" ? "animate-spin" : ""}`} />
          </button>
        </div>
        <div className="flex items-start gap-2 rounded-xl border border-white/10 bg-white/[0.04] p-2.5 text-[10.5px] leading-relaxed text-ink-300">
          <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-300" />
          <span>
            {config?.sarvam.configured
              ? "Sarvam voice proxy is configured. The API key stays on the backend."
              : "Text guide works now. Add Sarvam credentials on the backend to enable live voice."}
          </span>
        </div>
        <Link to="/" onClick={onNavigate} className="mt-3 inline-flex items-center gap-1.5 text-[11px] font-semibold text-ink-300 transition hover:text-sand-50">
          ← Back to landing page
        </Link>
      </div>
    </div>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { detail, toast, clearToast, config, refreshAll, busy } = useApp();
  const location = useLocation();
  const currentNav = NAV_ITEMS.find((item) => location.pathname.startsWith(item.to));

  return (
    <div className="min-h-screen bg-sand-50">
      {/* Desktop sidebar */}
      <aside className="no-print fixed inset-y-0 left-0 z-40 hidden w-72 bg-ink-950 lg:block">
        <div className="dot-road h-full">
          <SidebarContent />
        </div>
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="no-print fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-ink-950/60 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="dot-road absolute inset-y-0 left-0 w-[86%] max-w-[320px] bg-ink-950 shadow-2xl">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 z-10 inline-flex h-9 w-9 items-center justify-center rounded-full border border-white/15 bg-white/5 text-sand-50"
              aria-label="Close navigation"
            >
              <X className="h-4 w-4" />
            </button>
            <SidebarContent onNavigate={() => setMobileOpen(false)} />
          </aside>
        </div>
      )}

      <div className="lg:pl-72">
        {/* Mobile top bar */}
        <div className="no-print sticky top-0 z-30 flex items-center justify-between border-b border-ink-200/70 bg-sand-50/95 px-4 py-3 backdrop-blur lg:hidden">
          <Link to="/" className="flex items-center gap-2.5">
            <LogoMark className="h-8 w-8" />
            <span className="font-display text-xl font-semibold text-ink-950">RAASTA</span>
          </Link>
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-ink-200 bg-white text-ink-800"
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" />
          </button>
        </div>

        {/* Desktop utility strip */}
        <div className="no-print sticky top-0 z-30 hidden border-b border-ink-200/60 bg-sand-50/90 backdrop-blur lg:block">
          <div className="mx-auto flex max-w-[1240px] items-center justify-between gap-4 px-8 py-2.5">
            <div className="flex min-w-0 items-center gap-3 text-xs text-ink-500">
              <span className="font-semibold uppercase tracking-[0.14em] text-ink-700">
                {currentNav?.label ?? "RAASTA workspace"}
              </span>
              <span className="h-1 w-1 rounded-full bg-ink-300" />
              <span className="truncate">MSEDCL · EV Charging Station New Connection</span>
              {detail?.business.is_synthetic && <SyntheticBadge />}
            </div>
            <div className="flex items-center gap-3 text-xs">
              <span className="inline-flex items-center gap-1.5 text-ink-500">
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    config?.sarvam.configured ? "bg-teal-500" : "bg-ink-300"
                  }`}
                />
                {config?.sarvam.configured ? "Sarvam voice connected" : "Text guide active"}
              </span>
              <button
                type="button"
                onClick={() => void refreshAll()}
                disabled={busy === "refresh"}
                className="inline-flex items-center gap-1.5 rounded-full border border-ink-200 bg-white px-3 py-1.5 font-semibold text-ink-700 transition hover:border-ink-300 hover:bg-ink-50 disabled:opacity-50"
              >
                <RefreshCw className={`h-3 w-3 ${busy === "refresh" ? "animate-spin" : ""}`} />
                Refresh
              </button>
              <a
                href={OFFICIAL_LINKS.application}
                target="_blank"
                rel="noreferrer noopener"
                className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:text-teal-600"
              >
                Official MSEDCL form <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          </div>
        </div>

        <main className="print-full mx-auto w-full max-w-[1240px] px-4 py-7 sm:px-6 lg:px-8 lg:py-9">
          {children}
        </main>

        <footer className="no-print border-t border-ink-200/60 px-4 py-5 sm:px-6 lg:px-8">
          <div className="mx-auto flex max-w-[1180px] flex-col gap-2 text-[11px] leading-relaxed text-ink-500 sm:flex-row sm:items-center sm:justify-between">
            <p className="flex items-start gap-1.5">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              RAASTA prepares drafts and readiness reports. It never submits to MSEDCL, takes payments or grants approvals.
            </p>
            <p className="flex items-center gap-1.5">
              <CheckCircle2 className="h-3.5 w-3.5 text-teal-600" /> Use synthetic data in this demo.
            </p>
          </div>
        </footer>
      </div>

      {/* Toast */}
      {toast && (
        <div
          className={`no-print fixed bottom-5 right-5 z-[70] flex max-w-sm items-start gap-3 rounded-2xl border px-4 py-3 text-sm shadow-lift ${
            toast.kind === "error"
              ? "border-rose-500/30 bg-white text-rose-600"
              : toast.kind === "success"
                ? "border-teal-200 bg-white text-teal-700"
                : "border-ink-200 bg-white text-ink-800"
          }`}
          role="status"
        >
          <span
            className={`mt-0.5 h-2 w-2 shrink-0 rounded-full ${
              toast.kind === "error" ? "bg-rose-500" : toast.kind === "success" ? "bg-teal-500" : "bg-ink-400"
            }`}
          />
          <p className="leading-snug">{toast.message}</p>
          <button type="button" onClick={clearToast} className="ml-2 text-ink-400 hover:text-ink-700" aria-label="Dismiss message">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}
    </div>
  );
}
