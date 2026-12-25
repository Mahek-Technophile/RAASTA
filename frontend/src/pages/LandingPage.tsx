import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  ArrowUpRight,
  AudioLines,
  Check,
  FileCheck2,
  FileSearch,
  FlaskConical,
  Gavel,
  Keyboard,
  Languages,
  Library,
  Loader2,
  Mic,
  ScanText,
  ShieldCheck,
  Sparkles,
  Waypoints,
} from "lucide-react";
import { Logo } from "../components/Logo";
import { LanguageSelector } from "../components/LanguageSelector";
import { Eyebrow, NotApprovalNote, SourceLink, StepNumber, SyntheticBadge } from "../components/ui";
import { useApp } from "../context/AppContext";
import { LANGUAGES, OFFICIAL_LINKS } from "../types";

const HOW_STEPS = [
  {
    icon: Mic,
    title: "Talk the way you already do",
    body: "Describe the business, the site and the chargers in English, Hindi, Marathi or a natural mix. RAASTA asks one short question at a time, confirms important values and lets you interrupt or correct an answer.",
    accent: "bg-teal-50 text-teal-700",
  },
  {
    icon: Waypoints,
    title: "The route is decided by rules",
    body: "A deterministic backend engine checks geography, jurisdiction, existing connections and occupancy. The language model explains the decision. It never invents the decision, the fee, the load or a deadline.",
    accent: "bg-saffron-100 text-saffron-700",
  },
  {
    icon: ScanText,
    title: "Documents with four honest states",
    body: "Upload a PDF or image. RAASTA reads the text layer or runs OCR, classifies the document, extracts checkable fields and compares them with your application. It never calls OCR 'verified'.",
    accent: "bg-sky-50 text-sky-700",
  },
  {
    icon: FileCheck2,
    title: "Review-ready, never 'approved'",
    body: "You get a field-by-field draft, a source-linked readiness report and a clear list of human actions. OTP verification and final submission stay on the official MSEDCL portal.",
    accent: "bg-ink-100 text-ink-800",
  },
];

const SOURCES = [
  {
    tag: "MSEDCL",
    title: "EVCS New Connection application",
    body: "Live form fields, dropdown options, declaration wording and the OTP handoff.",
    href: OFFICIAL_LINKS.application,
  },
  {
    tag: "MSEDCL",
    title: "EVCS required documents checklist",
    body: "Occupancy proof, one identity proof, D-1 test report before connection release, and the Rs 200 stamp-paper undertaking.",
    href: OFFICIAL_LINKS.checklist,
  },
  {
    tag: "Ministry of Power",
    title: "2024 EV charging infrastructure guidelines",
    body: "Setting up and operating EV charging stations is described as a de-licensed activity, subject to the guidelines.",
    href: "https://evyatra.beeindia.gov.in/wp-content/uploads/2024/08/2024%20Guidelines_and_Standards_for_EVCI_dated_17_09_2024.pdf",
  },
  {
    tag: "MERC / MSEDCL",
    title: "EV charging tariff categories",
    body: "Contains separate LT VIII and HT IX categories. RAASTA does not choose your category or quote a tariff.",
    href: "https://www.mahadiscom.in/wp-content/uploads/2026/07/Tariff-Order_Case-No.-75-of-2025-dated-25th-March-2026.pdf",
  },
];

const OUT_OF_SCOPE = [
  "GST registration",
  "Company incorporation",
  "PM E-DRIVE subsidy",
  "Fire NOC",
  "Municipal building permission",
  "Import / export registration",
  "Load enhancement as a second journey",
];

export function LandingPage() {
  const navigate = useNavigate();
  const { bootDemo, bootBlank, busy, language, setLanguage, session, detail } = useApp();
  const [localBusy, setLocalBusy] = useState<string | null>(null);
  const working = busy === "session" || localBusy !== null;

  const openWorkspace = (target: string) => navigate(target);

  const startVoice = async () => {
    if (session && detail) {
      openWorkspace("/workspace");
      return;
    }
    setLocalBusy("voice");
    try {
      await bootDemo(language);
      openWorkspace("/workspace");
    } catch {
      // Toast shows the error.
    } finally {
      setLocalBusy(null);
    }
  };

  const startText = async () => {
    if (session && detail) {
      openWorkspace("/workspace");
      return;
    }
    setLocalBusy("text");
    try {
      await bootBlank(language, "text");
      openWorkspace("/workspace");
    } catch {
      // Toast shows the error.
    } finally {
      setLocalBusy(null);
    }
  };

  const launchDemo = async (target = "/workspace") => {
    setLocalBusy(target);
    try {
      await bootDemo(language);
      openWorkspace(target);
    } catch {
      // Toast shows the error.
    } finally {
      setLocalBusy(null);
    }
  };

  return (
    <div className="min-h-screen bg-sand-50 text-ink-900">
      {/* Top navigation */}
      <header className="sticky top-0 z-40 border-b border-ink-200/50 bg-sand-50/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
          <Logo />
          <nav className="hidden items-center gap-7 text-[13px] font-semibold text-ink-600 lg:flex" aria-label="Landing sections">
            <a href="#how" className="transition hover:text-ink-950">How it works</a>
            <a href="#journey" className="transition hover:text-ink-950">The journey</a>
            <a href="#sources" className="transition hover:text-ink-950">Sources</a>
            <Link to="/demo" className="transition hover:text-ink-950">Demo mode</Link>
          </nav>
          <div className="flex items-center gap-2.5">
            <div className="hidden sm:block">
              <LanguageSelector value={language} onChange={(next) => void setLanguage(next)} />
            </div>
            <button type="button" onClick={() => void startText()} disabled={working} className="btn-secondary hidden md:inline-flex">
              {localBusy === "text" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Keyboard className="h-4 w-4" />}
              Continue with Text
            </button>
            <button type="button" onClick={() => void startVoice()} disabled={working} className="btn-primary">
              {localBusy === "voice" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Mic className="h-4 w-4" />}
              <span className="hidden sm:inline">Start with Voice</span>
              <span className="sm:hidden">Start</span>
            </button>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="paper-grid relative overflow-hidden">
        <div className="pointer-events-none absolute -left-40 top-10 h-[460px] w-[460px] rounded-full bg-teal-200/40 blur-3xl" />
        <div className="pointer-events-none absolute -right-24 top-40 h-[420px] w-[420px] rounded-full bg-saffron-200/50 blur-3xl" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 pb-20 pt-12 sm:px-6 lg:grid-cols-[1.04fr_0.96fr] lg:px-8 lg:pb-24 lg:pt-16">
          <div className="animate-fade-up">
            <div className="inline-flex items-center gap-2 rounded-full border border-teal-200 bg-white/80 px-3.5 py-1.5 text-[11px] font-bold uppercase tracking-[0.15em] text-teal-700 shadow-sm backdrop-blur">
              <Sparkles className="h-3.5 w-3.5" />
              AI for every business · MSME × GovTech
            </div>
            <h1 className="mt-6 font-display text-[46px] font-semibold leading-[0.98] tracking-[-0.035em] text-ink-950 sm:text-[62px] lg:text-[70px]">
              Your voice.
              <br />
              Your business.
              <br />
              <span className="relative inline-block text-teal-700">
                Your way
                <svg className="absolute -bottom-2 left-0 h-3 w-full text-saffron-400" viewBox="0 0 300 12" preserveAspectRatio="none" aria-hidden="true">
                  <path d="M2 9c60-7 130-8 296-4" fill="none" stroke="currentColor" strokeWidth="3.5" strokeLinecap="round" />
                </svg>
              </span>{" "}
              through regulation.
            </h1>
            <p className="mt-7 max-w-xl text-[17px] leading-relaxed text-ink-600">
              RAASTA is a multilingual, voice-first regulatory navigator for Indian small businesses. It helps you understand and
              prepare <strong className="font-semibold text-ink-900">one official application journey</strong>: a new MSEDCL electricity
              connection for an Electric Vehicle Charging Station.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <button type="button" onClick={() => void startVoice()} disabled={working} className="btn-primary !px-5 !py-3.5 !text-[15px]">
                {localBusy === "voice" ? <Loader2 className="h-5 w-5 animate-spin" /> : <Mic className="h-5 w-5" />}
                Start with Voice
                <ArrowRight className="h-4 w-4 opacity-70" />
              </button>
              <button type="button" onClick={() => void startText()} disabled={working} className="btn-secondary !px-5 !py-3.5 !text-[15px]">
                {localBusy === "text" ? <Loader2 className="h-5 w-5 animate-spin" /> : <Keyboard className="h-5 w-5" />}
                Continue with Text
              </button>
            </div>
            <p className="mt-3 text-xs leading-relaxed text-ink-500">
              Voice opens the synthetic <strong>VoltForge ChargePoint Pvt. Ltd.</strong> demo workspace. Text mode starts a blank
              profile. Neither needs an account. <Link to="/demo" className="font-semibold text-teal-700 underline underline-offset-4">See demo mode →</Link>
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs font-medium text-ink-500">
              <span className="inline-flex items-center gap-1.5"><Languages className="h-4 w-4 text-teal-600" /> English · हिन्दी · मराठी · Hinglish · Marathi-English</span>
              <span className="inline-flex items-center gap-1.5"><ShieldCheck className="h-4 w-4 text-teal-600" /> No API key in the browser</span>
            </div>
          </div>

          {/* Hero visual: live voice card */}
          <div className="relative mx-auto w-full max-w-[520px] animate-fade-up [animation-delay:120ms]">
            <div className="dot-road relative overflow-hidden rounded-[2.5rem] bg-ink-950 p-5 text-sand-50 shadow-lift sm:p-7">
              <div className="pointer-events-none absolute -right-16 -top-16 h-64 w-64 rounded-full bg-teal-500/25 blur-3xl" />
              <div className="pointer-events-none absolute -bottom-20 -left-10 h-56 w-56 rounded-full bg-saffron-500/20 blur-3xl" />

              <div className="relative flex items-center justify-between">
                <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/[0.06] px-3 py-1.5 text-[10px] font-bold uppercase tracking-[0.16em] text-teal-200">
                  <span className="relative flex h-2 w-2">
                    <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-teal-400 opacity-70" />
                    <span className="relative inline-flex h-2 w-2 rounded-full bg-teal-400" />
                  </span>
                  Live voice workspace
                </div>
                <span className="rounded-full border border-white/15 px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-ink-200">Sarvam agent</span>
              </div>

              <div className="relative mt-6 flex items-center gap-5 rounded-[1.75rem] border border-white/10 bg-white/[0.045] p-4 sm:p-5">
                <div className="relative flex h-24 w-24 shrink-0 items-center justify-center sm:h-28 sm:w-28">
                  <span className="absolute inset-0 rounded-full border border-teal-400/30" />
                  <span className="absolute inset-2 animate-pulse-ring rounded-full border border-teal-400/40" />
                  <span className="absolute inset-3 rounded-full border border-dashed border-white/20" />
                  <span className="relative flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-teal-400 via-teal-600 to-ink-800 shadow-xl shadow-teal-500/30">
                    <AudioLines className="h-7 w-7 text-white" />
                  </span>
                </div>
                <div className="min-w-0">
                  <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-teal-300">RAASTA · AI navigator</p>
                  <p className="mt-1.5 font-display text-[22px] font-medium leading-tight text-sand-50">
                    “Are you setting up an EV charging station in Pune?”
                  </p>
                  <div className="mt-3 flex items-end gap-1" aria-hidden="true">
                    {[0.25, 0.5, 0.85, 0.45, 1, 0.6, 0.3, 0.75, 0.4, 0.9, 0.35].map((delay, index) => (
                      <span
                        key={index}
                        className="h-5 w-1 origin-bottom animate-bar-dance rounded-full bg-teal-300/80"
                        style={{ animationDelay: `${delay}s` }}
                      />
                    ))}
                  </div>
                </div>
              </div>

              <div className="relative mt-4 space-y-2.5">
                <div className="ml-auto max-w-[88%] rounded-2xl rounded-br-md bg-sand-50 px-4 py-2.5 text-[13px] leading-snug text-ink-900 shadow-sm">
                  “Haan, Pune mein public charging station hai. Plot lease par hai.”
                </div>
                <div className="max-w-[92%] rounded-2xl rounded-bl-md border border-white/10 bg-white/[0.07] px-4 py-2.5 text-[13px] leading-snug text-sand-50">
                  “Samajh gaya. Chargers ka type aur number bataiye — main ek-ek karke poochhungi.”
                </div>
              </div>

              <div className="relative mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-white/10 pt-4">
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-ink-300">Route identified</p>
                  <p className="mt-0.5 text-[13px] font-semibold text-sand-50">MSEDCL EVCS · New Connection</p>
                </div>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-teal-400/30 bg-teal-400/10 px-3 py-1 text-[11px] font-semibold text-teal-200">
                  <Check className="h-3 w-3" /> Decided by rules
                </span>
              </div>
            </div>

            {/* Floating accent cards */}
            <div className="absolute -right-3 -top-4 hidden animate-soft-float rounded-2xl border border-ink-200 bg-white px-3.5 py-2.5 shadow-lift sm:block">
              <p className="text-[9px] font-bold uppercase tracking-[0.16em] text-saffron-700">Checklist</p>
              <p className="mt-0.5 text-[12px] font-semibold text-ink-900">D-1 test report</p>
              <p className="text-[10.5px] text-ink-500">Before connection release</p>
            </div>
            <div className="absolute -bottom-5 -left-3 hidden animate-soft-float items-center gap-2.5 rounded-2xl border border-ink-200 bg-white px-3.5 py-2.5 shadow-lift [animation-delay:1.4s] sm:flex">
              <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                <FileSearch className="h-4 w-4" />
              </span>
              <div>
                <p className="text-[9px] font-bold uppercase tracking-[0.16em] text-teal-700">Document centre</p>
                <p className="text-[12px] font-semibold text-ink-900">OCR reads. A human reviews.</p>
              </div>
            </div>
          </div>
        </div>

        {/* Stat strip */}
        <div className="relative mx-auto max-w-7xl px-4 pb-14 sm:px-6 lg:px-8">
          <div className="grid grid-cols-2 gap-px overflow-hidden rounded-3xl border border-ink-200/70 bg-ink-200/70 shadow-card sm:grid-cols-4">
            {[
              ["01", "official journey", "Done deeply, not a portal of shortcuts"],
              ["05", "languages & mixes", "Including natural code-mixed speech"],
              ["04", "checklist categories", "Each with an honest document state"],
              ["00", "approvals promised", "Not MSEDCL. Not an approval."],
            ].map(([value, label, note]) => (
              <div key={label} className="bg-white px-5 py-5">
                <p className="font-display text-4xl font-semibold text-ink-950">{value}</p>
                <p className="mt-1 text-[13px] font-semibold text-ink-800">{label}</p>
                <p className="mt-0.5 text-[11px] leading-snug text-ink-500">{note}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how" className="mx-auto max-w-7xl scroll-mt-24 px-4 py-20 sm:px-6 lg:px-8">
        <div className="max-w-3xl">
          <Eyebrow>How RAASTA works</Eyebrow>
          <h2 className="mt-3 font-display text-4xl font-semibold leading-[1.05] text-ink-950 sm:text-5xl">
            From a spoken sentence to a review-ready file.
          </h2>
          <p className="mt-4 text-[16px] leading-relaxed text-ink-600">
            A voice agent makes regulation approachable. A deterministic backend makes it dependable. Every claim on screen links
            back to an official source.
          </p>
        </div>
        <div className="mt-10 grid gap-5 md:grid-cols-2 lg:grid-cols-4">
          {HOW_STEPS.map((step, index) => {
            const Icon = step.icon;
            return (
              <article key={step.title} className="card group flex flex-col p-6 transition hover:-translate-y-1 hover:shadow-lift">
                <div className="flex items-center justify-between">
                  <StepNumber index={index + 1} tone={index === 1 ? "saffron" : index === 3 ? "ink" : "teal"} />
                  <span className={`flex h-11 w-11 items-center justify-center rounded-2xl ${step.accent}`}>
                    <Icon className="h-5 w-5" />
                  </span>
                </div>
                <h3 className="mt-6 font-display text-[24px] font-semibold leading-tight text-ink-950">{step.title}</h3>
                <p className="mt-3 text-[13.5px] leading-relaxed text-ink-600">{step.body}</p>
              </article>
            );
          })}
        </div>
        <div className="mt-8 flex flex-wrap items-center gap-2 rounded-2xl border border-ink-200/70 bg-white px-4 py-3 text-[12px] text-ink-600">
          <span className="font-semibold text-ink-800">The five languages:</span>
          {LANGUAGES.map((item) => (
            <span key={item.code} className="rounded-full border border-ink-200 bg-sand-50 px-2.5 py-1 text-[11px] font-semibold text-ink-700">
              {item.native}
            </span>
          ))}
          <span className="ml-auto inline-flex items-center gap-1.5 text-[11px] font-semibold text-teal-700">
            <ShieldCheck className="h-3.5 w-3.5" /> Technical terms and names stay intact
          </span>
        </div>
      </section>

      {/* The journey */}
      <section id="journey" className="mx-auto max-w-7xl scroll-mt-24 px-4 pb-20 sm:px-6 lg:px-8">
        <div className="dot-road relative overflow-hidden rounded-[2.5rem] bg-ink-950 px-6 py-10 text-sand-50 shadow-lift sm:px-10 lg:px-14 lg:py-14">
          <div className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-teal-500/20 blur-3xl" />
          <div className="relative grid gap-10 lg:grid-cols-[0.9fr_1.1fr]">
            <div>
              <Eyebrow light>The selected journey</Eyebrow>
              <h2 className="mt-3 font-display text-4xl font-semibold leading-[1.04] sm:text-5xl">
                One journey, done <span className="italic text-teal-300">deeply</span>.
              </h2>
              <p className="mt-5 text-[15px] leading-relaxed text-ink-200">
                RAASTA supports the <strong className="font-semibold text-sand-50">MSEDCL Electric Vehicle Charging Station New Connection</strong>{" "}
                application for a fictional Pune MSME, <strong className="font-semibold text-sand-50">VoltForge ChargePoint Pvt. Ltd.</strong>
              </p>
              <div className="mt-6 rounded-2xl border border-white/10 bg-white/[0.05] p-4">
                <div className="flex items-start gap-3">
                  <Gavel className="mt-0.5 h-5 w-5 shrink-0 text-saffron-300" />
                  <div>
                    <p className="text-sm font-semibold text-sand-50">De-licensed does not mean “no requirements”.</p>
                    <p className="mt-1.5 text-[13px] leading-relaxed text-ink-200">
                      The Ministry of Power’s 2024 guidelines describe setting up and operating an EV charging station as a de-licensed
                      activity, subject to those guidelines. The separate MSEDCL electricity connection, technical and safety
                      requirements and other permissions still apply.
                    </p>
                  </div>
                </div>
              </div>
              <div className="mt-5 rounded-2xl border border-white/10 bg-white/[0.05] p-4 text-[12.5px] leading-relaxed text-ink-200">
                <span className="font-semibold text-teal-200">Tariff category:</span> MSEDCL’s current tariff order has separate LT VIII
                and HT IX categories for EV charging stations. RAASTA does not choose your consumer category, supply type or tariff.
                Confirm them with MSEDCL.
              </div>
              <Link
                to="/demo"
                className="mt-6 inline-flex items-center gap-2 rounded-xl border border-teal-400/30 bg-teal-400/10 px-4 py-2.5 text-sm font-semibold text-teal-200 transition hover:bg-teal-400/20"
              >
                <FlaskConical className="h-4 w-4" /> Explore demo mode <ArrowRight className="h-4 w-4" />
              </Link>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="rounded-3xl border border-teal-400/20 bg-teal-400/[0.07] p-5">
                <span className="chip border border-teal-400/30 bg-teal-400/10 text-teal-200">Step 1 · De-licensed activity</span>
                <h3 className="mt-4 font-display text-2xl font-semibold">Setting up the station</h3>
                <p className="mt-2 text-[13px] leading-relaxed text-ink-200">
                  Under the Ministry of Power 2024 guidelines, establishing and operating an EV charging station is de-licensed,
                  subject to the guidelines. A central EV operating licence is not claimed as a requirement.
                </p>
              </div>
              <div className="rounded-3xl border border-saffron-400/25 bg-saffron-400/[0.08] p-5">
                <span className="chip border border-saffron-400/30 bg-saffron-400/10 text-saffron-200">Step 2 · Still separate</span>
                <h3 className="mt-4 font-display text-2xl font-semibold">The MSEDCL connection</h3>
                <p className="mt-2 text-[13px] leading-relaxed text-ink-200">
                  You still apply for the dedicated EVCS electricity connection, arrange occupancy proof, identity proof, the
                  undertaking and the D-1 test report, and get technical values confirmed by a qualified electrical professional.
                </p>
              </div>
              <div className="rounded-3xl border border-white/10 bg-white/[0.05] p-5 sm:col-span-2">
                <div className="flex items-start gap-3">
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-white/10 text-saffron-200">
                    <ShieldCheck className="h-5 w-5" />
                  </span>
                  <div>
                    <h3 className="font-display text-2xl font-semibold">Outside this journey</h3>
                    <p className="mt-2 text-[13px] leading-relaxed text-ink-200">
                      RAASTA does not complete these as extra workflows. If your question is about one of them, it tells you so and
                      points you to the proper authority or a qualified professional.
                    </p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      {OUT_OF_SCOPE.map((item) => (
                        <span key={item} className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-1 text-[11px] font-medium text-ink-200">
                          {item}
                        </span>
                      ))}
                    </div>
                    <p className="mt-4 text-[12.5px] leading-relaxed text-ink-300">
                      Already have a connection and only need a load change? RAASTA flags it for human review and explains that
                      MSEDCL’s Change of Load / Contract Demand process is separate from this new-connection application.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Source transparency */}
      <section id="sources" className="scroll-mt-24 border-y border-ink-200/60 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-2xl">
              <Eyebrow>Trust &amp; source transparency</Eyebrow>
              <h2 className="mt-3 font-display text-4xl font-semibold leading-[1.05] text-ink-950 sm:text-5xl">
                Official sources only. No invented numbers.
              </h2>
              <p className="mt-4 text-[15.5px] leading-relaxed text-ink-600">
                Every important regulatory statement links to a source in the registry. If a source is unavailable, outdated or
                contradictory, the affected requirement is shown as <strong className="font-semibold text-saffron-700">“Needs official confirmation”</strong>.
              </p>
            </div>
            <Link to="/sources" className="btn-secondary shrink-0">
              <Library className="h-4 w-4" /> Open the source register
            </Link>
          </div>
          <div className="mt-10 grid gap-4 md:grid-cols-2">
            {SOURCES.map((source) => (
              <a
                key={source.title}
                href={source.href}
                target="_blank"
                rel="noreferrer noopener"
                className="card group flex items-start gap-4 p-5 transition hover:-translate-y-0.5 hover:border-teal-200 hover:shadow-lift"
              >
                <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-ink-50 text-ink-700 transition group-hover:bg-teal-50 group-hover:text-teal-700">
                  <FileSearch className="h-5 w-5" />
                </span>
                <span className="min-w-0">
                  <span className="text-[10px] font-bold uppercase tracking-[0.16em] text-teal-700">{source.tag}</span>
                  <span className="mt-1 block font-display text-xl font-semibold text-ink-950">{source.title}</span>
                  <span className="mt-1.5 block text-[13px] leading-relaxed text-ink-600">{source.body}</span>
                  <span className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-teal-700">
                    Open official document <ArrowUpRight className="h-3.5 w-3.5" />
                  </span>
                </span>
              </a>
            ))}
          </div>
          <div className="mt-8 grid gap-3 rounded-3xl border border-ink-200/70 bg-sand-50 p-5 text-[12.5px] leading-relaxed text-ink-600 sm:grid-cols-3">
            <p><strong className="text-ink-900">No invented fees or deadlines.</strong> Where a value cannot be verified, the screen says “Needs official confirmation”.</p>
            <p><strong className="text-ink-900">No fake approvals.</strong> Only MSEDCL can approve or reject an application after its official process.</p>
            <p><strong className="text-ink-900">No hidden automation.</strong> RAASTA does not submit applications, take payments or bypass OTP verification.</p>
          </div>
        </div>
      </section>

      {/* Demo band */}
      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="relative overflow-hidden rounded-[2.5rem] border border-saffron-200 bg-gradient-to-br from-saffron-100 via-sand-100 to-teal-50 p-6 shadow-card sm:p-10 lg:p-12">
          <div className="pointer-events-none absolute -right-16 -top-20 h-72 w-72 rounded-full bg-saffron-300/30 blur-3xl" />
          <div className="relative grid gap-8 lg:grid-cols-[1.1fr_0.9fr] lg:items-center">
            <div>
              <SyntheticBadge />
              <h2 className="mt-4 font-display text-4xl font-semibold leading-[1.04] text-ink-950 sm:text-5xl">
                Meet VoltForge. A fictional MSME with a real-world paperwork problem.
              </h2>
              <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-700">
                VoltForge ChargePoint Pvt. Ltd. plans a public EV charging station on a leased commercial plot in Pune, with four
                charging points combining CCS DC fast charging and Type-2 AC. No exact address, consumer number, load, contract demand,
                tax ID or contact detail is invented.
              </p>
              <div className="mt-7 flex flex-wrap gap-3">
                <button type="button" onClick={() => void launchDemo("/workspace")} disabled={working} className="btn-primary !px-5 !py-3.5 !text-[15px]">
                  {localBusy === "/workspace" ? <Loader2 className="h-5 w-5 animate-spin" /> : <FlaskConical className="h-5 w-5" />}
                  Open VoltForge demo
                </button>
                <Link to="/demo" className="btn-secondary !px-5 !py-3.5 !text-[15px]">
                  Demo guide &amp; test scenarios <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
              <p className="mt-3 text-xs text-ink-600">
                Demo data is synthetic. Upload only synthetic documents. Live voice needs Sarvam credentials on the backend; the text
                guide works without them.
              </p>
            </div>
            <div className="grid gap-3 rounded-3xl border border-ink-200/70 bg-white/85 p-5 shadow-card backdrop-blur">
              {[
                ["Business", "VoltForge ChargePoint Pvt. Ltd."],
                ["Location", "Pune, Maharashtra (exact site TO_BE_CONFIRMED)"],
                ["Premises", "Leased commercial plot"],
                ["Proposed chargers", "4 points · CCS + Type-2 AC (split TO_BE_CONFIRMED)"],
                ["Objective", "New dedicated MSEDCL EVCS connection"],
              ].map(([label, value]) => (
                <div key={label} className="flex items-start justify-between gap-4 border-b border-ink-100 pb-3 last:border-0 last:pb-0">
                  <span className="text-[11px] font-bold uppercase tracking-[0.14em] text-ink-500">{label}</span>
                  <span className="text-right text-[13px] font-semibold text-ink-900">{value}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-ink-200/60 bg-ink-950 text-sand-50">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:px-6 lg:grid-cols-[1.3fr_1fr_1fr] lg:px-8">
          <div>
            <Logo variant="light" />
            <p className="mt-4 max-w-sm font-display text-2xl font-medium leading-snug text-sand-50">
              Your voice. Your business. Your way through regulation.
            </p>
            <p className="mt-4 max-w-md text-[12px] leading-relaxed text-ink-300">
              RAASTA is an independent preparation assistant for the MSEDCL EVCS New Connection journey. It is not MSEDCL or a
              government portal and does not grant approvals.
            </p>
          </div>
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-teal-300">Official links</p>
            <ul className="mt-4 space-y-2.5 text-[13px] text-ink-200">
              <li><SourceLink href={OFFICIAL_LINKS.application}>MSEDCL EVCS application form</SourceLink></li>
              <li><SourceLink href={OFFICIAL_LINKS.checklist}>MSEDCL EVCS document checklist</SourceLink></li>
              <li><SourceLink href={SOURCES[2].href}>Ministry of Power 2024 guidelines</SourceLink></li>
              <li><SourceLink href={SOURCES[3].href}>MERC / MSEDCL tariff order</SourceLink></li>
            </ul>
          </div>
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-teal-300">Explore</p>
            <ul className="mt-4 space-y-2.5 text-[13px] text-ink-200">
              <li><Link to="/demo" className="transition hover:text-sand-50">Demo mode</Link></li>
              <li><Link to="/sources" className="transition hover:text-sand-50">Source register</Link></li>
              <li><Link to="/workspace" className="transition hover:text-sand-50">Voice workspace</Link></li>
              <li><a href={OFFICIAL_LINKS.application} target="_blank" rel="noreferrer noopener" className="transition hover:text-sand-50">Official MSEDCL portal ↗</a></li>
            </ul>
            <div className="mt-5">
              <LanguageSelector value={language} onChange={(next) => void setLanguage(next)} variant="dark" align="left" />
            </div>
          </div>
        </div>
        <div className="border-t border-white/10 px-4 py-5 sm:px-6 lg:px-8">
          <div className="mx-auto flex max-w-7xl flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-[11px] text-ink-300">© 2026 RAASTA · Built for AI for Every Business. Use synthetic data in this demo.</p>
            <NotApprovalNote className="!text-ink-300 sm:max-w-xl" />
          </div>
        </div>
      </footer>
    </div>
  );
}
