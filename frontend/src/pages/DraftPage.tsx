import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Download,
  ExternalLink,
  FileJson,
  FileText,
  Info,
  Loader2,
  RefreshCw,
  ShieldAlert,
  Stamp,
  Wrench,
} from "lucide-react";
import {
  Callout,
  EmptyState,
  InlineSpinner,
  PageHeader,
  SourceChip,
  SyntheticBadge,
} from "../components/ui";
import { useApp } from "../context/AppContext";
import { api, getErrorMessage } from "../services/api";
import { OFFICIAL_LINKS, type DraftOut, type FieldSpec } from "../types";

const SECTION_ORDER = ["applicant", "connection", "site", "station", "declaration"] as const;
const SECTION_LABELS: Record<string, string> = {
  applicant: "Applicant details",
  connection: "Connection & load",
  site: "Site address",
  station: "Charging station",
  declaration: "Declaration & acceptance",
};

function isBlank(value: unknown): boolean {
  if (value === null || value === undefined) return true;
  if (typeof value === "string") return value.trim() === "";
  if (Array.isArray(value)) return value.length === 0;
  return false;
}

function formatValue(value: unknown): string {
  if (isBlank(value)) return "TO_BE_CONFIRMED";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (Array.isArray(value)) {
    if (value.length > 0 && typeof value[0] === "object") {
      return value
        .map((row) => {
          const record = row as { charger_type?: string; quantity?: number | string; other_description?: string };
          const parts = [record.quantity != null ? `${record.quantity} ×` : "", record.charger_type ?? "", record.other_description ? `(${record.other_description})` : ""];
          return parts.filter(Boolean).join(" ").trim() || JSON.stringify(row);
        })
        .join("; ");
    }
    return value.map(String).join(", ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

export function DraftPage() {
  const { detail, draft, requirements, runDraft, notify } = useApp();
  const [generating, setGenerating] = useState(false);
  const [exporting, setExporting] = useState<"pdf" | "json" | null>(null);
  const [showEvidence, setShowEvidence] = useState(false);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const result = await runDraft();
      notify(`Working draft generated (version ${result.version}). It is not submitted.`, "success");
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setGenerating(false);
    }
  };

  const handleExport = async (kind: "pdf" | "json") => {
    if (!draft) return;
    setExporting(kind);
    try {
      if (kind === "pdf") await api.exportDraftPdf(draft.id, draft.version);
      else await api.exportDraftJson(draft.id, draft.version);
      notify(`Draft ${kind.toUpperCase()} download started. Every export is watermarked as a non-submitted draft.`, "success");
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setExporting(null);
    }
  };

  const fieldSpecs = useMemo(
    () => (requirements?.fields ?? []).filter((field) => field.section !== "declaration" || field.key === "declaration_accepted"),
    [requirements],
  );

  const sections = useMemo(() => {
    if (!draft) return [];
    const grouped: Record<string, FieldSpec[]> = {};
    for (const field of fieldSpecs) {
      if (!grouped[field.section]) grouped[field.section] = [];
      grouped[field.section].push(field);
    }
    return SECTION_ORDER.filter((section) => grouped[section]?.length).map((section) => ({
      id: section,
      label: SECTION_LABELS[section] ?? section,
      fields: grouped[section],
    }));
  }, [draft, fieldSpecs]);

  if (!detail) return null;

  return (
    <>
      <PageHeader
        eyebrow="Application draft"
        title="A reviewable working draft. Never a submission."
        description={
          <>
            RAASTA builds a field-by-field draft from your saved profile and maps every value to its official source. It does not press
            submit, does not start OTP verification and never issues an official application ID.
          </>
        }
        actions={
          <>
            {detail.business.is_synthetic && <SyntheticBadge />}
            <button type="button" onClick={() => void handleGenerate()} disabled={generating} className={draft ? "btn-secondary" : "btn-teal"}>
              {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : draft ? <RefreshCw className="h-4 w-4" /> : <FileText className="h-4 w-4" />}
              {draft ? "Regenerate draft" : "Generate working draft"}
            </button>
            <button type="button" onClick={() => void handleExport("pdf")} disabled={!draft || exporting !== null} className="btn-teal">
              {exporting === "pdf" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
              Export PDF
            </button>
            <button type="button" onClick={() => void handleExport("json")} disabled={!draft || exporting !== null} className="btn-secondary">
              {exporting === "json" ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileJson className="h-4 w-4" />}
              JSON
            </button>
          </>
        }
      />

      {!draft ? (
        <EmptyState
          icon={<FileText className="h-6 w-6" />}
          title="No working draft yet"
          description="Generate a draft to see the application as MSEDCL structures it, with missing values clearly marked TO_BE_CONFIRMED, validation errors, warnings and technical confirmations. You can generate a draft at any time — readiness is evaluated separately."
          action={
            <button type="button" onClick={() => void handleGenerate()} disabled={generating} className="btn-teal">
              {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileText className="h-4 w-4" />} Generate working draft
            </button>
          }
        />
      ) : (
        <DraftBody
          draft={draft}
          sections={sections}
          showEvidence={showEvidence}
          onToggleEvidence={() => setShowEvidence((previous) => !previous)}
          onRegenerate={handleGenerate}
          generating={generating}
          onExport={handleExport}
          exporting={exporting}
        />
      )}
    </>
  );
}

function DraftBody({
  draft,
  sections,
  showEvidence,
  onToggleEvidence,
  onRegenerate,
  generating,
  onExport,
  exporting,
}: {
  draft: DraftOut;
  sections: { id: string; label: string; fields: FieldSpec[] }[];
  showEvidence: boolean;
  onToggleEvidence: () => void;
  onRegenerate: () => Promise<void>;
  generating: boolean;
  onExport: (kind: "pdf" | "json") => Promise<void>;
  exporting: "pdf" | "json" | null;
}) {
  const validation = draft.validation_summary;
  const errorCount = draft.errors.length;
  const warningCount = draft.warnings.length;
  const missingCount = draft.missing_fields.length;
  const accepted = Boolean(draft.declaration?.accepted);
  const data = draft.data ?? {};

  return (
    <>
      {/* Watermarked draft banner */}
      <section className="relative mb-6 overflow-hidden rounded-[2rem] border-2 border-dashed border-saffron-400/70 bg-[#FFF6E6] p-6 sm:p-7">
        <div className="pointer-events-none absolute inset-0 flex select-none flex-col justify-center gap-6 overflow-hidden opacity-[0.07]" aria-hidden="true">
          {[0, 1, 2, 3].map((row) => (
            <div key={row} className="-ml-24 flex -rotate-6 justify-center gap-10 whitespace-nowrap font-display text-4xl font-bold uppercase tracking-[0.2em] text-ink-950">
              <span>Working draft — not submitted</span>
              <span>Working draft — not submitted</span>
              <span>Working draft — not submitted</span>
            </div>
          ))}
        </div>
        <div className="relative flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
          <div className="max-w-3xl">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-saffron-400 bg-saffron-500 px-3 py-1 text-[10.5px] font-bold uppercase tracking-[0.12em] text-white">
                <Stamp className="h-3.5 w-3.5" /> Working draft — not submitted
              </span>
              <span className="chip border border-saffron-300 bg-white/70 text-saffron-700">Version {draft.version}</span>
              <span className="chip border border-ink-200 bg-white/70 text-ink-600">
                <ShieldAlert className="h-3 w-3" /> Not an approval
              </span>
              <span className="chip border border-ink-200 bg-white/70 font-mono !text-[10px] text-ink-600">Official application ID: none</span>
            </div>
            <h2 className="mt-3 font-display text-2xl font-semibold leading-tight text-ink-950 sm:text-[28px]">{draft.banner}</h2>
            <p className="mt-2 max-w-2xl text-[13px] leading-relaxed text-ink-700">{draft.submission_note}</p>
            <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-ink-500">
              <span>Generated {draft.generated_at ? new Date(draft.generated_at).toLocaleString() : "just now"}</span>
              {draft.updated_at && draft.updated_at !== draft.generated_at && <span>Updated {new Date(draft.updated_at).toLocaleString()}</span>}
              {draft.content_hash && <span className="font-mono">Hash {draft.content_hash.slice(0, 12)}…</span>}
              {draft.reused && <span className="rounded-full bg-white/70 px-2 py-0.5 font-semibold text-teal-700">Reused unchanged draft</span>}
            </div>
          </div>
          <div className="flex shrink-0 flex-col gap-2.5 sm:flex-row lg:flex-col">
            <button type="button" onClick={() => void onExport("pdf")} disabled={exporting !== null} className="btn-primary">
              {exporting === "pdf" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
              Export watermarked PDF
            </button>
            <button type="button" onClick={() => void onExport("json")} disabled={exporting !== null} className="btn-secondary">
              {exporting === "json" ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileJson className="h-4 w-4" />}
              Export draft JSON
            </button>
          </div>
        </div>
      </section>

      {/* Status tiles */}
      <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="card p-4">
          <p className="eyebrow">Required fields</p>
          <p className="mt-1.5 font-display text-3xl font-semibold text-ink-950">
            {validation?.completeness?.filled_required_fields ?? 0}<span className="text-ink-300">/</span>{validation?.completeness?.required_fields ?? 0}
          </p>
          <p className="mt-1 text-[11.5px] text-ink-500">{validation?.completeness?.display ?? "Completeness is shown here."}</p>
        </div>
        <div className="card p-4">
          <p className="eyebrow">Validation errors</p>
          <p className={`mt-1.5 font-display text-3xl font-semibold ${errorCount ? "text-rose-600" : "text-ink-950"}`}>{errorCount}</p>
          <p className="mt-1 text-[11.5px] text-ink-500">{errorCount ? "Fix these before the draft is clean." : "No blocking validation errors."}</p>
        </div>
        <div className="card p-4">
          <p className="eyebrow">Warnings</p>
          <p className={`mt-1.5 font-display text-3xl font-semibold ${warningCount ? "text-saffron-700" : "text-ink-950"}`}>{warningCount}</p>
          <p className="mt-1 text-[11.5px] text-ink-500">{warningCount ? "Review with a qualified professional." : "No warnings on this draft."}</p>
        </div>
        <div className="card p-4">
          <p className="eyebrow">Missing values</p>
          <p className={`mt-1.5 font-display text-3xl font-semibold ${missingCount ? "text-saffron-700" : "text-ink-950"}`}>{missingCount}</p>
          <p className="mt-1 text-[11.5px] text-ink-500">{missingCount ? "Shown as TO_BE_CONFIRMED, never invented." : "All required fields are present."}</p>
        </div>
      </div>

      {validation?.needs_official_confirmation && (
        <Callout tone="warn" className="mb-6" title="Needs official confirmation">
          An official source used by this draft is currently unavailable or needs verification. The affected requirement is not treated as
          verified. Confirm it on the official MSEDCL portal before relying on this draft.
        </Callout>
      )}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.2fr)_minmax(300px,0.8fr)]">
        <div className="min-w-0 space-y-5">
          {draft.errors.length > 0 && (
            <section className="card border-rose-500/25 p-5 sm:p-6">
              <div className="flex items-center gap-2.5">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-rose-50 text-rose-600"><AlertTriangle className="h-4 w-4" /></span>
                <h2 className="font-display text-2xl font-semibold text-ink-950">Validation errors</h2>
              </div>
              <ul className="mt-4 space-y-2.5">
                {draft.errors.map((error, index) => (
                  <li key={`${error.key}-${index}`} className="rounded-2xl border border-rose-500/15 bg-rose-50/60 px-4 py-3">
                    <p className="text-[13px] leading-relaxed text-ink-800">{error.message}</p>
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <SourceChip sourceId={error.source_id} />
                      <span className="font-mono text-[10px] text-ink-400">{error.code}</span>
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {draft.warnings.length > 0 && (
            <section className="card p-5 sm:p-6">
              <div className="flex items-center gap-2.5">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-saffron-100 text-saffron-700"><Info className="h-4 w-4" /></span>
                <h2 className="font-display text-2xl font-semibold text-ink-950">Warnings to review</h2>
              </div>
              <ul className="mt-4 space-y-2.5">
                {draft.warnings.map((warning, index) => (
                  <li key={`${warning.code}-${index}`} className="rounded-2xl border border-saffron-200/70 bg-saffron-100/50 px-4 py-3">
                    <p className="text-[13px] leading-relaxed text-ink-800">{warning.message}</p>
                    {warning.source_id && <div className="mt-2"><SourceChip sourceId={warning.source_id} /></div>}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {/* Draft preview */}
          <section className="card overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-ink-100 px-5 py-4 sm:px-6">
              <div>
                <p className="eyebrow">Draft preview</p>
                <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">Application as MSEDCL structures it</h2>
              </div>
              <span className="chip border border-saffron-200 bg-saffron-100 text-saffron-700">
                <Stamp className="h-3 w-3" /> WORKING DRAFT
              </span>
            </div>
            <div className="relative">
              <div className="pointer-events-none absolute inset-0 flex select-none items-center justify-center overflow-hidden" aria-hidden="true">
                <span className="-rotate-[24deg] whitespace-nowrap font-display text-[64px] font-bold uppercase tracking-[0.18em] text-ink-950/[0.035] sm:text-[96px]">
                  Draft — not submitted
                </span>
              </div>
              <div className="relative divide-y divide-ink-100">
                {sections.map((section) => (
                  <div key={section.id} className="px-5 py-5 sm:px-6">
                    <h3 className="font-display text-lg font-semibold text-ink-950">{section.label}</h3>
                    <dl className="mt-3 grid gap-x-5 gap-y-3 sm:grid-cols-2">
                      {section.fields.map((field) => {
                        const raw = data[field.key];
                        const blank = isBlank(raw);
                        const display = field.key === "declaration_accepted"
                          ? accepted ? "Accepted by you" : "Not accepted"
                          : field.type === "charger_table"
                            ? formatValue(raw)
                            : formatValue(raw);
                        const wide = field.key === "charger_table" || field.section === "declaration" || field.key === "description";
                        const sourceId = draft.source_map?.[field.key]?.source_id ?? field.source_id;
                        return (
                          <div key={field.key} className={`rounded-xl border px-3.5 py-2.5 ${blank ? "border-saffron-200/70 bg-saffron-100/30" : "border-ink-100 bg-sand-50/60"} ${wide ? "sm:col-span-2" : ""}`}>
                            <dt className="flex flex-wrap items-center gap-1.5 text-[11px] font-semibold text-ink-500">
                              {field.label.replace(" *", "")}
                              {field.required && <span className="text-rose-400">*</span>}
                              {field.technical_confirmation && <span className="rounded bg-saffron-100 px-1.5 py-0.5 text-[9px] font-bold uppercase text-saffron-700">technical</span>}
                            </dt>
                            <dd className={`mt-1 break-words text-[13px] leading-relaxed ${blank ? "font-mono text-[11px] font-semibold text-saffron-700" : "font-medium text-ink-900"}`}>
                              {display}
                            </dd>
                            <div className="mt-1.5 flex items-center justify-between gap-2">
                              <SourceChip sourceId={sourceId} />
                              {field.key === "declaration_accepted" && !accepted && (
                                <Link to="/profile" className="text-[10.5px] font-semibold text-teal-700 hover:text-teal-600">Open Declaration tab →</Link>
                              )}
                            </div>
                          </div>
                        );
                      })}
                      {section.id === "declaration" && typeof data.declaration_place === "string" && data.declaration_place && (
                        <div className="rounded-xl border border-ink-100 bg-sand-50/60 px-3.5 py-2.5 sm:col-span-2">
                          <dt className="text-[11px] font-semibold text-ink-500">Place recorded against the declaration</dt>
                          <dd className="mt-1 text-[13px] font-medium text-ink-900">{String(data.declaration_place)}</dd>
                        </div>
                      )}
                    </dl>
                  </div>
                ))}
              </div>
            </div>
            <div className="border-t border-ink-100 bg-sand-50/70 px-5 py-3.5 text-[11.5px] leading-relaxed text-ink-500 sm:px-6">
              {draft.disclaimer}
            </div>
          </section>

          {/* Source map */}
          <section className="card p-5 sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="eyebrow">Provenance</p>
                <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">Source map for every draft field</h2>
              </div>
              <button type="button" onClick={onToggleEvidence} className="btn-ghost !py-1.5 text-xs">
                {showEvidence ? "Hide source map" : `Show ${Object.keys(draft.source_map ?? {}).length} mappings`}
              </button>
            </div>
            <p className="mt-2 text-[12.5px] leading-relaxed text-ink-500">
              Every value in the draft points back to an official source ID. No fee, deadline, load limit, tariff or document rule is
              invented.
            </p>
            {(showEvidence || Object.keys(draft.source_map ?? {}).length === 0) && (
              <div className="mt-4 max-h-80 overflow-auto rounded-2xl border border-ink-100 scroll-thin">
                <table className="w-full text-left text-[12px]">
                  <thead className="sticky top-0 bg-ink-50 text-[10px] uppercase tracking-wide text-ink-500">
                    <tr>
                      <th className="px-3 py-2 font-bold">Field</th>
                      <th className="px-3 py-2 font-bold">Source ID</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-ink-100">
                    {Object.entries(draft.source_map ?? {}).map(([key, entry]) => (
                      <tr key={key}>
                        <td className="px-3 py-2 text-ink-700">
                          <span className="font-medium">{entry.label ?? key}</span>
                          <span className="ml-1.5 font-mono text-[10px] text-ink-400">{entry.field_key ?? key}</span>
                        </td>
                        <td className="px-3 py-2"><SourceChip sourceId={entry.source_id} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>

        <aside className="min-w-0 space-y-5">
          {/* Declaration and submission */}
          <section className={`rounded-[2rem] border p-5 sm:p-6 ${accepted ? "border-teal-200 bg-teal-50/60" : "border-saffron-300 bg-saffron-100/50"}`}>
            <p className="eyebrow">Personal acceptance</p>
            <h2 className="mt-1 font-display text-2xl font-semibold leading-tight text-ink-950">
              {accepted ? "Declaration accepted by you" : "Declaration is not accepted yet"}
            </h2>
            {accepted ? (
              <p className="mt-2 flex items-start gap-2 text-[12.5px] leading-relaxed text-ink-700">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-teal-600" />
                <span>
                  Accepted {draft.declaration.accepted_at ? new Date(draft.declaration.accepted_at).toLocaleString() : ""}
                  {draft.declaration.place ? ` · Place: ${draft.declaration.place}` : ""}. Accepted by you, not by RAASTA. Acceptance is
                  still not an approval of the application.
                </span>
              </p>
            ) : (
              <>
                <p className="mt-2 text-[12.5px] leading-relaxed text-ink-700">
                  The declaration from the live MSEDCL form must be read and accepted personally by you. Neither the voice agent nor any
                  backend tool can accept it for you.
                </p>
                <Link to="/profile" className="btn-teal mt-4 w-full !py-2.5 text-sm">
                  Read the declaration in profile <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </section>

          {/* Technical confirmations */}
          <section className="card p-5 sm:p-6">
            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-700"><Wrench className="h-4 w-4" /></span>
              <div>
                <p className="eyebrow">Technical confirmations</p>
                <h2 className="font-display text-xl font-semibold text-ink-950">Professional sign-off needed</h2>
              </div>
            </div>
            {draft.technical_confirmations.length === 0 ? (
              <p className="mt-3 text-[12.5px] text-ink-500">No technical confirmations are flagged on this draft.</p>
            ) : (
              <ul className="mt-4 space-y-3">
                {draft.technical_confirmations.map((item) => (
                  <li key={item.key} className="rounded-2xl border border-ink-100 bg-sand-50/70 px-3.5 py-3">
                    <div className="flex flex-wrap items-center justify-between gap-1.5">
                      <p className="text-[12.5px] font-semibold text-ink-900">{item.label}</p>
                      <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${item.status === "CONFIRMED" ? "bg-teal-100 text-teal-700" : "bg-saffron-100 text-saffron-700"}`}>
                        {item.status.replaceAll("_", " ")}
                      </span>
                    </div>
                    <p className="mt-1.5 text-[11.5px] leading-relaxed text-ink-600">{item.message}</p>
                    <div className="mt-2"><SourceChip sourceId={item.source_id} /></div>
                  </li>
                ))}
              </ul>
            )}
            <p className="mt-3 text-[11.5px] leading-relaxed text-ink-500">
              Entered values are self-declared. RAASTA does not verify load calculations and does not substitute for an electrical
              professional.
            </p>
          </section>

          {/* Missing fields */}
          <section className="card p-5 sm:p-6">
            <p className="eyebrow">Still missing</p>
            {draft.missing_fields.length === 0 ? (
              <p className="mt-2 flex items-start gap-2 text-[13px] text-teal-700">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" /> All required draft fields are present. Check the readiness report for
                documents, warnings and human review.
              </p>
            ) : (
              <ul className="mt-3 space-y-2">
                {draft.missing_fields.map((item) => (
                  <li key={item.key} className="flex items-start justify-between gap-2 rounded-xl border border-saffron-200/70 bg-saffron-100/40 px-3 py-2">
                    <span className="text-[12px] font-medium leading-snug text-ink-800">{item.label.replace(" *", "")}</span>
                    <span className="shrink-0 font-mono text-[9.5px] text-saffron-700">TO_BE_CONFIRMED</span>
                  </li>
                ))}
              </ul>
            )}
            <Link to="/profile" className="btn-secondary mt-4 w-full !py-2 text-xs">
              Complete missing fields in profile
            </Link>
          </section>

          {/* Official handoff */}
          <section className="rounded-[2rem] bg-ink-950 p-5 text-sand-50 sm:p-6">
            <p className="text-[10.5px] font-bold uppercase tracking-[0.16em] text-teal-300">Official handoff</p>
            <h2 className="mt-1.5 font-display text-2xl font-semibold leading-tight">Submission happens only on MSEDCL’s portal.</h2>
            <ol className="mt-4 space-y-2.5 text-[12px] leading-relaxed text-ink-200">
              <li className="flex gap-2.5"><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-white/10 font-display text-[10px] font-semibold text-teal-200">1</span> Download this watermarked draft and read it with any human reviewer.</li>
              <li className="flex gap-2.5"><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-white/10 font-display text-[10px] font-semibold text-teal-200">2</span> Open the official MSEDCL EVCS new-connection form and enter the confirmed values.</li>
              <li className="flex gap-2.5"><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-white/10 font-display text-[10px] font-semibold text-teal-200">3</span> Complete OTP verification and final submission yourself on the portal.</li>
              <li className="flex gap-2.5"><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-white/10 font-display text-[10px] font-semibold text-teal-200">4</span> Use only the application ID MSEDCL gives you. RAASTA never issues one.</li>
            </ol>
            <div className="mt-5 flex flex-col gap-2">
              <a href={draft.official_application_url || OFFICIAL_LINKS.application} target="_blank" rel="noreferrer noopener" className="inline-flex items-center justify-center gap-2 rounded-xl bg-sand-50 px-4 py-2.5 text-[12.5px] font-semibold text-ink-950 transition hover:bg-white">
                Open official MSEDCL form <ExternalLink className="h-3.5 w-3.5" />
              </a>
              <Link to="/readiness" className="inline-flex items-center justify-center gap-2 rounded-xl border border-white/20 px-4 py-2.5 text-[12.5px] font-semibold text-sand-50 transition hover:bg-white/10">
                Evaluate readiness first <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            <p className="mt-4 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-2 text-[11px] leading-relaxed text-ink-300">
              This draft is not an application, not a submission, not an approval and not a legal document. Only MSEDCL can accept or
              approve an application.
            </p>
          </section>

          <button type="button" onClick={() => void onRegenerate()} disabled={generating} className="btn-secondary w-full !py-2 text-xs">
            {generating ? <InlineSpinner /> : <RefreshCw className="h-3.5 w-3.5" />} Regenerate from latest saved profile
          </button>
        </aside>
      </div>
    </>
  );
}
