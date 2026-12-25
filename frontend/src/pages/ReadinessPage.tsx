import { useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  Download,
  ExternalLink,
  FileText,
  Flag,
  Info,
  Link2,
  ListChecks,
  Loader2,
  RefreshCw,
  ScanText,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import {
  Callout,
  EmptyState,
  NotApprovalNote,
  PageHeader,
  SourceChip,
  SourceLink,
  SyntheticBadge,
} from "../components/ui";
import { useApp } from "../context/AppContext";
import { api, getErrorMessage } from "../services/api";
import {
  DOC_STATUS_STYLES,
  OFFICIAL_LINKS,
  READINESS_STYLES,
  type PromptInjectionFlag,
  type ReadinessReport,
} from "../types";

function valueText(value: unknown): string {
  if (value === null || value === undefined || value === "") return "TO_BE_CONFIRMED";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (Array.isArray(value)) {
    if (value.length === 0) return "TO_BE_CONFIRMED";
    if (typeof value[0] === "object") {
      return value
        .map((row) => {
          const record = row as { charger_type?: string; quantity?: number | string; other_description?: string };
          return [record.quantity != null ? `${record.quantity} ×` : "", record.charger_type ?? "", record.other_description ? `(${record.other_description})` : ""].filter(Boolean).join(" ").trim() || JSON.stringify(row);
        })
        .join("; ");
    }
    return value.map(String).join(", ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function docStatusStyle(status: string) {
  return DOC_STATUS_STYLES[status] ?? DOC_STATUS_STYLES.NOT_UPLOADED;
}

const STATUS_EXPLANATION: Record<string, string> = {
  READY_FOR_HUMAN_REVIEW:
    "The route, required fields, initial documents and personal declaration are in place for a human reviewer. This status never means approved, eligible or accepted by MSEDCL.",
  ACTION_REQUIRED:
    "One or more required fields, initial documents or the personal declaration are still missing. Complete them, then evaluate readiness again.",
  HUMAN_REVIEW_REQUIRED:
    "A person must review route exceptions, contradictions, mismatches, unclear occupancy, existing-connection issues or prompt-injection flags before anything is relied on.",
  NOT_THIS_ROUTE:
    "The facts recorded for this site do not fit the MSEDCL EVCS new-connection journey. Use the right authority or a qualified professional instead.",
};

const PRIORITY_STYLES: Record<string, string> = {
  HIGH: "border-rose-200 bg-rose-50 text-rose-600",
  MEDIUM: "border-saffron-200 bg-saffron-100 text-saffron-700",
  LOW: "border-ink-200 bg-ink-50 text-ink-600",
};

function sectionTitle(section: string): string {
  const map: Record<string, string> = {
    applicant: "Applicant",
    connection: "Connection",
    site: "Site",
    station: "Station",
    declaration: "Declaration",
  };
  return map[section] ?? section.replaceAll("_", " ");
}

export function ReadinessPage() {
  const { detail, report, runReadiness, notify } = useApp();
  const [evaluating, setEvaluating] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [showAllValues, setShowAllValues] = useState(false);

  const handleEvaluate = async () => {
    setEvaluating(true);
    try {
      const result = await runReadiness();
      notify(`Readiness evaluated: ${result.readiness_label}. This is not an approval.`, result.ready_for_human_review ? "success" : "info");
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setEvaluating(false);
    }
  };

  const handleExport = async () => {
    if (!report) return;
    setExporting(true);
    try {
      await api.exportReadinessPdf(report.case_id);
      notify("Readiness report PDF download started. The PDF carries the non-approval notice.", "success");
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setExporting(false);
    }
  };

  if (!detail) return null;

  return (
    <>
      <PageHeader
        eyebrow="Readiness report"
        title="Ready for human review. Never approved."
        description={
          <>
            The report pulls the route decision, mandatory fields, document checklist, extraction results, contradictions and sources into
            one reviewable pack. <strong className="font-semibold text-ink-800">READY_FOR_HUMAN_REVIEW is not an approval</strong>, not
            an eligibility certificate and not a submission.
          </>
        }
        actions={
          <>
            {detail.business.is_synthetic && <SyntheticBadge />}
            <button type="button" onClick={() => void handleEvaluate()} disabled={evaluating} className={report ? "btn-secondary" : "btn-teal"}>
              {evaluating ? <Loader2 className="h-4 w-4 animate-spin" /> : report ? <RefreshCw className="h-4 w-4" /> : <ClipboardCheck className="h-4 w-4" />}
              {report ? "Re-evaluate readiness" : "Evaluate readiness"}
            </button>
            <button type="button" onClick={() => void handleExport()} disabled={!report || exporting} className="btn-teal">
              {exporting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
              Export PDF report
            </button>
          </>
        }
      />

      {!report ? (
        <EmptyState
          icon={<ListChecks className="h-6 w-6" />}
          title="No readiness report yet"
          description="Evaluate readiness to check the route, required fields, initial documents, declaration, contradictions and technical confirmations. The result is either ACTION_REQUIRED, NOT_THIS_ROUTE, HUMAN_REVIEW_REQUIRED or READY_FOR_HUMAN_REVIEW — never approved."
          action={
            <button type="button" onClick={() => void handleEvaluate()} disabled={evaluating} className="btn-teal">
              {evaluating ? <Loader2 className="h-4 w-4 animate-spin" /> : <ClipboardCheck className="h-4 w-4" />} Evaluate readiness
            </button>
          }
        />
      ) : (
        <ReportBody
          report={report}
          showAllValues={showAllValues}
          onToggleValues={() => setShowAllValues((previous) => !previous)}
          onExport={handleExport}
          exporting={exporting}
        />
      )}
    </>
  );
}

function ReportBody({
  report,
  showAllValues,
  onToggleValues,
  onExport,
  exporting,
}: {
  report: ReadinessReport;
  showAllValues: boolean;
  onToggleValues: () => void;
  onExport: () => Promise<void>;
  exporting: boolean;
}) {
  const style = READINESS_STYLES[report.readiness_status] ?? READINESS_STYLES.ACTION_REQUIRED;
  const percent = Math.max(0, Math.min(100, Math.round(report.missing_information.completeness.percent ?? 0)));
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - percent / 100);
  const why = report.why_this_route;
  const contradictions = report.contradictions_and_warnings;
  const docResults = report.document_extraction_results ?? [];
  const mandatory = report.mandatory_fields ?? [];
  const collectedEntries = Object.entries(report.collected_values ?? {});
  const missing = report.missing_information;
  const hasContradictions =
    contradictions.validation_errors.length > 0 ||
    contradictions.document_mismatches.length > 0 ||
    contradictions.validation_warnings.length > 0 ||
    contradictions.document_warnings.length > 0 ||
    contradictions.route_warnings.length > 0 ||
    contradictions.unverified_requirements.length > 0 ||
    contradictions.needs_official_confirmation;

  return (
    <>
      {/* Hero */}
      <section className={`relative mb-6 overflow-hidden rounded-[2rem] border p-6 shadow-card sm:p-8 ${style.panel}`}>
        <div className="paper-grid pointer-events-none absolute inset-0 opacity-40" />
        <div className="relative flex flex-col gap-7 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex min-w-0 flex-col gap-5 sm:flex-row sm:items-start">
            <div className="relative h-28 w-28 shrink-0">
              <svg viewBox="0 0 110 110" className="h-28 w-28 -rotate-90">
                <circle cx="55" cy="55" r={radius} fill="none" stroke="rgba(15,42,66,0.1)" strokeWidth="10" />
                <circle
                  cx="55"
                  cy="55"
                  r={radius}
                  fill="none"
                  stroke={style.ring}
                  strokeWidth="10"
                  strokeLinecap="round"
                  strokeDasharray={circumference}
                  strokeDashoffset={offset}
                />
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="font-display text-2xl font-semibold text-ink-950">{percent}%</span>
                <span className="text-[9px] font-bold uppercase tracking-wide text-ink-500">fields filled</span>
              </div>
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-bold uppercase tracking-[0.1em] ${style.badge}`}>
                  <ClipboardCheck className="h-3.5 w-3.5" /> {report.readiness_label}
                </span>
                <span className="chip border border-ink-200/70 bg-white/70 text-ink-700">
                  <ShieldAlert className="h-3 w-3" /> Not approved
                </span>
                <span className="chip border border-ink-200/70 bg-white/70 font-mono !text-[10px] text-ink-600">is_approval: false</span>
              </div>
              <h2 className="mt-3 font-display text-[28px] font-semibold leading-[1.08] text-ink-950 sm:text-[34px]">
                {report.ready_for_human_review ? "Everything needed for human review is ready." : report.readiness_label + "."}
              </h2>
              <p className="mt-2 max-w-2xl text-[14px] leading-relaxed text-ink-700">
                {STATUS_EXPLANATION[report.readiness_status] ?? report.disclaimer}
              </p>
              <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-ink-500">
                <span>Case <span className="font-mono text-[10px] text-ink-600">{report.case_id.slice(0, 8)}…</span></span>
                <span>Evaluated {new Date(report.evaluated_at).toLocaleString()}</span>
                {report.idempotent_replay && <span className="rounded-full bg-white/70 px-2 py-0.5 font-semibold text-teal-700">Same profile state — report reused</span>}
              </div>
            </div>
          </div>
          <div className="flex shrink-0 flex-col gap-2.5 sm:flex-row lg:flex-col">
            <button type="button" onClick={() => void onExport()} disabled={exporting} className="btn-primary">
              {exporting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
              Export PDF report
            </button>
            <Link to="/draft" className="btn-secondary">
              <FileText className="h-4 w-4" /> View working draft
            </Link>
          </div>
        </div>
      </section>

      <Callout tone="neutral" className="mb-6" title="What this report is — and is not">
        <p>{report.disclaimer}</p>
        <p className="mt-2 text-[12px] text-ink-600">
          <strong className="font-semibold text-ink-800">READY_FOR_HUMAN_REVIEW</strong> means the information, initial documents and
          declarations are complete enough for a person to check. It is not approval, not eligibility, not a connection guarantee and not
          a submitted application. Official application ID: none.
        </p>
      </Callout>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.15fr)_minmax(300px,0.85fr)]">
        <div className="min-w-0 space-y-5">
          {/* Contradictions and warnings */}
          <section className="card p-5 sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <span className={`flex h-9 w-9 items-center justify-center rounded-xl ${hasContradictions ? "bg-saffron-100 text-saffron-700" : "bg-teal-50 text-teal-700"}`}>
                  {hasContradictions ? <AlertTriangle className="h-4 w-4" /> : <CheckCircle2 className="h-4 w-4" />}
                </span>
                <div>
                  <p className="eyebrow">Contradictions &amp; warnings</p>
                  <h2 className="font-display text-2xl font-semibold text-ink-950">What a reviewer must look at</h2>
                </div>
              </div>
              {contradictions.needs_official_confirmation && (
                <span className="chip border border-saffron-200 bg-saffron-100 text-saffron-700">Needs official confirmation</span>
              )}
            </div>

            {!hasContradictions && (
              <p className="mt-4 rounded-2xl border border-teal-100 bg-teal-50/60 px-4 py-3 text-[13px] leading-relaxed text-teal-800">
                No route warnings, validation issues, document mismatches or unavailable sources were found in this evaluation.
              </p>
            )}

            {contradictions.unverified_requirements.length > 0 && (
              <div className="mt-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-saffron-700">Unavailable or outdated official sources</p>
                <ul className="mt-2 space-y-2.5">
                  {contradictions.unverified_requirements.map((item, index) => (
                    <li key={`${item.source_id}-${index}`} className="rounded-2xl border border-saffron-200 bg-saffron-100/50 px-4 py-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <SourceChip sourceId={item.source_id} />
                        <span className="rounded-full border border-saffron-300 bg-white px-2 py-0.5 text-[10px] font-bold text-saffron-700">Needs official confirmation</span>
                        {item.status && <span className="font-mono text-[10px] text-ink-500">{item.status}</span>}
                      </div>
                      <p className="mt-1.5 text-[12.5px] font-semibold text-ink-900">{item.source_title}</p>
                      <p className="mt-1 text-[12.5px] leading-relaxed text-ink-700">{item.message}</p>
                      {(item.affected_fields?.length || item.affected_documents?.length || item.affected_route_statements?.length) ? (
                        <p className="mt-1.5 text-[11px] text-ink-500">
                          Affects {[...(item.affected_fields ?? []), ...(item.affected_documents ?? []), ...(item.affected_route_statements ?? [])].slice(0, 8).join(", ")}
                        </p>
                      ) : null}
                      {item.official_url && <div className="mt-1.5"><SourceLink href={item.official_url}>Check the official source</SourceLink></div>}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {contradictions.validation_errors.length > 0 && (
              <div className="mt-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-rose-600">Validation errors</p>
                <ul className="mt-2 space-y-2">
                  {contradictions.validation_errors.map((item, index) => (
                    <li key={`${item.code}-${index}`} className="rounded-2xl border border-rose-500/15 bg-rose-50/60 px-4 py-3">
                      <p className="text-[12.5px] leading-relaxed text-ink-800">{item.message}</p>
                      <div className="mt-1.5"><SourceChip sourceId={item.source_id} /></div>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {contradictions.document_mismatches.length > 0 && (
              <div className="mt-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-saffron-700">Document mismatches</p>
                <ul className="mt-2 space-y-2">
                  {contradictions.document_mismatches.map((item, index) => (
                    <li key={`${item.code}-${index}`} className="rounded-2xl border border-saffron-200 bg-saffron-100/50 px-4 py-3">
                      <p className="text-[12.5px] leading-relaxed text-ink-800">{item.message}</p>
                      {(item.application_value || item.document_value) && (
                        <p className="mt-1 text-[11px] text-ink-500">
                          {item.application_value && <>Profile: <span className="font-medium text-ink-700">{item.application_value}</span></>}
                          {item.application_value && item.document_value && " · "}
                          {item.document_value && <>Document: <span className="font-medium text-ink-700">{item.document_value}</span></>}
                        </p>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {(contradictions.validation_warnings.length > 0 || contradictions.document_warnings.length > 0 || contradictions.route_warnings.length > 0) && (
              <div className="mt-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-saffron-700">Warnings</p>
                <ul className="mt-2 space-y-2">
                  {contradictions.route_warnings.map((item, index) => (
                    <li key={`rw-${item.code}-${index}`} className="rounded-2xl border border-ink-200 bg-ink-50 px-4 py-3 text-[12.5px] leading-relaxed text-ink-800">{item.text}</li>
                  ))}
                  {contradictions.validation_warnings.map((item, index) => (
                    <li key={`vw-${item.code}-${index}`} className="rounded-2xl border border-ink-200 bg-ink-50 px-4 py-3">
                      <p className="text-[12.5px] leading-relaxed text-ink-800">{item.message}</p>
                      {item.source_id && <div className="mt-1.5"><SourceChip sourceId={item.source_id} /></div>}
                    </li>
                  ))}
                  {contradictions.document_warnings.map((item, index) => (
                    <li key={`dw-${item.document_id}-${item.code}-${index}`} className="rounded-2xl border border-ink-200 bg-ink-50 px-4 py-3">
                      <p className="text-[12.5px] leading-relaxed text-ink-800">{item.message}</p>
                      <p className="mt-1 text-[10.5px] font-semibold uppercase tracking-wide text-ink-400">{item.requirement_code}</p>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          {/* Human review actions */}
          <section className="card p-5 sm:p-6">
            <div className="flex items-start gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-ink-950 text-sand-50"><Flag className="h-4 w-4" /></span>
              <div>
                <p className="eyebrow">Human review actions</p>
                <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">What a person must do before submission</h2>
              </div>
            </div>
            {report.human_review_actions.length === 0 ? (
              <p className="mt-4 text-[13px] text-ink-500">No additional human review actions were generated.</p>
            ) : (
              <ol className="mt-4 space-y-3">
                {report.human_review_actions.map((action, index) => (
                  <li key={`${action.code}-${index}`} className="flex items-start gap-3 rounded-2xl border border-ink-100 bg-sand-50/70 px-4 py-3">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-ink-950 font-display text-[11px] font-semibold text-sand-50">{index + 1}</span>
                    <div className="min-w-0">
                      <p className="text-[13px] leading-relaxed text-ink-800">{action.text}</p>
                      <div className="mt-2 flex flex-wrap items-center gap-1.5">
                        <span className={`rounded-full border px-2 py-0.5 text-[9.5px] font-bold uppercase tracking-wide ${PRIORITY_STYLES[action.priority] ?? PRIORITY_STYLES.LOW}`}>{action.priority}</span>
                        {(action.source_ids ?? []).map((id) => <SourceChip key={id} sourceId={id} />)}
                      </div>
                    </div>
                  </li>
                ))}
              </ol>
            )}
          </section>

          {/* Missing information */}
          {(missing.missing_fields.length > 0 || missing.route_missing_facts.length > 0) && (
            <section className="card p-5 sm:p-6">
              <div className="flex items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-saffron-100 text-saffron-700"><Info className="h-4 w-4" /></span>
                <div>
                  <p className="eyebrow">Missing information</p>
                  <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">Not yet provided</h2>
                  <p className="mt-1 text-[12.5px] text-ink-500">{missing.completeness.display}</p>
                </div>
              </div>
              {missing.route_missing_facts.length > 0 && (
                <div className="mt-4 space-y-2">
                  {missing.route_missing_facts.map((fact) => (
                    <p key={fact.code} className="rounded-2xl border border-saffron-200/70 bg-saffron-100/40 px-4 py-2.5 text-[12.5px] font-medium text-ink-800">
                      {fact.question ?? fact.code}
                    </p>
                  ))}
                </div>
              )}
              {missing.missing_fields.length > 0 && (
                <ul className="mt-4 grid gap-2 sm:grid-cols-2">
                  {missing.missing_fields.map((item) => (
                    <li key={item.key} className="flex items-start justify-between gap-2 rounded-xl border border-ink-100 bg-sand-50/70 px-3 py-2">
                      <span className="text-[12px] leading-snug text-ink-700">
                        {item.label.replace(" *", "")}
                        {item.section_label && <span className="block text-[10px] text-ink-400">{item.section_label}</span>}
                      </span>
                      <span className="shrink-0 font-mono text-[9.5px] text-saffron-700">TO_BE_CONFIRMED</span>
                    </li>
                  ))}
                </ul>
              )}
              <Link to="/profile" className="btn-teal mt-4 !py-2.5 text-sm">
                Complete missing information <ArrowRight className="h-4 w-4" />
              </Link>
            </section>
          )}

          {/* Document extraction results */}
          <section className="card p-5 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="flex items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-sky-50 text-sky-700"><ScanText className="h-4 w-4" /></span>
                <div>
                  <p className="eyebrow">Document extraction results</p>
                  <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">What RAASTA read — and did not verify</h2>
                </div>
              </div>
              <Link to="/documents" className="btn-secondary !py-2 text-xs">Open documents</Link>
            </div>
            {docResults.length === 0 ? (
              <p className="mt-4 rounded-2xl border border-dashed border-ink-200 bg-sand-50/70 px-4 py-5 text-[12.5px] leading-relaxed text-ink-500">
                No documents were uploaded for this evaluation. Upload the initial documents and confirm extracted fields to complete the
                checklist. D-1 stays pending until before connection release.
              </p>
            ) : (
              <div className="mt-4 space-y-3">
                {docResults.map((doc) => {
                  const docStyle = docStatusStyle(doc.status);
                  const flagged = (doc.mismatches?.length ?? 0) > 0 || (doc.prompt_injection_flags?.length ?? 0) > 0 || (doc.warnings?.length ?? 0) > 0;
                  return (
                    <details key={doc.document_id} open={flagged} className="group overflow-hidden rounded-2xl border border-ink-200 bg-white">
                      <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-2 px-4 py-3 hover:bg-sand-50/60">
                        <div className="min-w-0">
                          <p className="truncate text-[13px] font-semibold text-ink-900">{doc.original_filename || doc.requirement_title || "Document"}</p>
                          <p className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[11px] text-ink-500">
                            <span>{doc.requirement_title || doc.requirement_code || "Unassigned"}</span>
                            {doc.ocr_engine && <span>· {doc.ocr_engine}</span>}
                            {doc.readability_label && <span>· {doc.readability_label}</span>}
                            <span>· Not verified</span>
                          </p>
                        </div>
                        <div className="flex flex-wrap items-center gap-1.5">
                          {doc.is_synthetic && <span className="rounded-full border border-saffron-200 bg-saffron-100 px-2 py-0.5 text-[10px] font-bold text-saffron-700">Synthetic</span>}
                          {doc.prompt_injection_flags.length > 0 && <span className="rounded-full border border-rose-200 bg-rose-50 px-2 py-0.5 text-[10px] font-bold text-rose-600">Injection flag</span>}
                          {doc.mismatches.length > 0 && <span className="rounded-full border border-saffron-200 bg-saffron-100 px-2 py-0.5 text-[10px] font-bold text-saffron-700">{doc.mismatches.length} mismatch</span>}
                          <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10.5px] font-bold ${docStyle.badge}`}>
                            <span className={`h-1.5 w-1.5 rounded-full ${docStyle.dot}`} /> {doc.status_label}
                          </span>
                        </div>
                      </summary>
                      <div className="space-y-3 border-t border-ink-100 px-4 py-4">
                        {doc.prompt_injection_flags.length > 0 && (
                          <div className="rounded-xl border border-rose-300 bg-rose-50 px-3.5 py-2.5">
                            <p className="flex items-center gap-1.5 text-[12px] font-bold text-rose-700"><ShieldAlert className="h-3.5 w-3.5" /> Prompt-injection signals — text treated as data only</p>
                            <ul className="mt-1.5 space-y-1">
                              {(doc.prompt_injection_flags as PromptInjectionFlag[]).map((flag, index) => (
                                <li key={`${flag.code}-${index}`} className="text-[11.5px] text-rose-700">
                                  <span className="font-semibold">{flag.label || flag.code}</span>
                                  {flag.matched_excerpt && <span className="ml-1 font-mono text-[10.5px]">“{flag.matched_excerpt}”</span>}
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                        {doc.extracted_fields.length === 0 ? (
                          <p className="text-[12px] text-ink-500">No extracted fields recorded for this document.</p>
                        ) : (
                          <div className="overflow-hidden rounded-xl border border-ink-100">
                            <table className="w-full text-left text-[12px]">
                              <thead className="bg-ink-50 text-[10px] uppercase tracking-wide text-ink-500">
                                <tr>
                                  <th className="px-3 py-2 font-bold">Field</th>
                                  <th className="px-3 py-2 font-bold">Value read</th>
                                  <th className="px-3 py-2 font-bold">You confirmed</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-ink-100">
                                {doc.extracted_fields.map((field) => (
                                  <tr key={field.field_key}>
                                    <td className="px-3 py-2 font-medium text-ink-700">{field.label}</td>
                                    <td className="px-3 py-2 text-ink-800">{field.value || <span className="font-mono text-[10px] text-saffron-700">not found</span>}</td>
                                    <td className="px-3 py-2">
                                      {field.confirmed ? <span className="font-semibold text-teal-700">Yes</span> : <span className="text-ink-400">No</span>}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}
                        {doc.mismatches.length > 0 && (
                          <ul className="space-y-1.5">
                            {doc.mismatches.map((mismatch, index) => (
                              <li key={`${mismatch.code}-${index}`} className="rounded-xl border border-saffron-200 bg-saffron-100/50 px-3 py-2 text-[12px] leading-relaxed text-ink-800">{mismatch.message}</li>
                            ))}
                          </ul>
                        )}
                        {doc.warnings.length > 0 && (
                          <ul className="space-y-1.5">
                            {doc.warnings.map((warning, index) => (
                              <li key={`${warning.code}-${index}`} className="rounded-xl border border-ink-200 bg-ink-50 px-3 py-2 text-[12px] leading-relaxed text-ink-700">{warning.message}</li>
                            ))}
                          </ul>
                        )}
                        {doc.authenticity_note && <p className="text-[11px] leading-relaxed text-ink-500">{doc.authenticity_note}</p>}
                      </div>
                    </details>
                  );
                })}
              </div>
            )}
          </section>

          {/* Mandatory fields */}
          <section className="card overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-4 sm:px-6">
              <div>
                <p className="eyebrow">Mandatory fields</p>
                <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">Field-by-field status</h2>
              </div>
              <span className="chip border border-ink-200 bg-ink-50 text-ink-600">
                {mandatory.filter((field) => field.filled).length}/{mandatory.length} filled
              </span>
            </div>
            <div className="max-h-[420px] overflow-auto border-t border-ink-100 scroll-thin">
              <table className="w-full text-left text-[12px]">
                <thead className="sticky top-0 z-10 bg-ink-50 text-[10px] uppercase tracking-wide text-ink-500">
                  <tr>
                    <th className="px-4 py-2.5 font-bold sm:px-6">Field</th>
                    <th className="px-3 py-2.5 font-bold">Section</th>
                    <th className="px-3 py-2.5 font-bold">Value in report</th>
                    <th className="px-3 py-2.5 font-bold">Status</th>
                    <th className="px-3 py-2.5 font-bold">Source</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-100">
                  {mandatory.map((field) => {
                    const blank = !field.filled;
                    return (
                      <tr key={field.key} className={blank ? "bg-saffron-100/25" : "bg-white"}>
                        <td className="px-4 py-2.5 sm:px-6">
                          <span className="font-medium text-ink-800">{field.label.replace(" *", "")}</span>
                          {field.technical_confirmation && <span className="ml-1.5 rounded bg-saffron-100 px-1.5 py-0.5 text-[9px] font-bold uppercase text-saffron-700">technical</span>}
                          {field.verification_required && <span className="ml-1.5 rounded bg-rose-50 px-1.5 py-0.5 text-[9px] font-bold uppercase text-rose-600">verify</span>}
                        </td>
                        <td className="px-3 py-2.5 text-ink-500">{sectionTitle(field.section)}</td>
                        <td className={`max-w-[220px] break-words px-3 py-2.5 ${blank ? "font-mono text-[10.5px] font-semibold text-saffron-700" : "text-ink-800"}`}>
                          {field.filled ? valueText(field.display_value) : field.required ? "TO_BE_CONFIRMED" : "Optional — not provided"}
                        </td>
                        <td className="px-3 py-2.5">
                          {field.filled ? (
                            <span className="inline-flex items-center gap-1 font-semibold text-teal-700"><CheckCircle2 className="h-3.5 w-3.5" /> {field.verification_required ? "Needs confirmation" : "Present"}</span>
                          ) : field.required ? (
                            <span className="inline-flex items-center gap-1 font-semibold text-saffron-700"><AlertTriangle className="h-3.5 w-3.5" /> Missing</span>
                          ) : (
                            <span className="text-ink-400">Optional</span>
                          )}
                        </td>
                        <td className="px-3 py-2.5"><SourceChip sourceId={field.source_id} /></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <div className="border-t border-ink-100 px-5 py-3 sm:px-6">
              <button type="button" onClick={onToggleValues} className="text-xs font-semibold text-teal-700 hover:text-teal-600">
                {showAllValues ? "Hide collected values" : `Show all collected values (${collectedEntries.length})`}
              </button>
              {showAllValues && (
                <div className="mt-3 max-h-72 overflow-auto rounded-2xl border border-ink-100 scroll-thin">
                  <table className="w-full text-left text-[12px]">
                    <tbody className="divide-y divide-ink-100">
                      {collectedEntries.map(([key, entry]) => (
                        <tr key={key}>
                          <td className="px-3 py-2 font-medium text-ink-700">{entry.label}</td>
                          <td className={`px-3 py-2 ${entry.present ? "text-ink-800" : "font-mono text-[10.5px] text-saffron-700"}`}>{entry.present ? valueText(entry.value) : "TO_BE_CONFIRMED"}</td>
                          <td className="px-3 py-2"><SourceChip sourceId={entry.source_id} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </section>

          {/* Why this route */}
          <section className="card p-5 sm:p-6">
            <p className="eyebrow">Why this route</p>
            <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">{report.selected_route.title}</h2>
            <p className="mt-2 text-[13px] leading-relaxed text-ink-700">{report.selected_route.summary}</p>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <span className="chip border border-ink-200 bg-ink-50 font-mono !text-[10px] text-ink-600">{report.selected_route.route_code}</span>
              <span className="chip border border-ink-200 bg-ink-50 text-ink-600">{report.selected_route.outcome_label}</span>
            </div>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {why.reasons.length > 0 && (
                <div className="rounded-2xl border border-teal-100 bg-teal-50/50 p-4">
                  <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-teal-700">Matching facts</p>
                  <ul className="mt-2 space-y-2">
                    {why.reasons.map((reason) => (
                      <li key={reason.code} className="text-[12.5px] leading-relaxed text-ink-800">{reason.text}</li>
                    ))}
                  </ul>
                </div>
              )}
              {why.not_this_route_reasons.length > 0 && (
                <div className="rounded-2xl border border-rose-500/15 bg-rose-50/60 p-4">
                  <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-rose-600">Different route</p>
                  <ul className="mt-2 space-y-2">
                    {why.not_this_route_reasons.map((reason) => (
                      <li key={reason.code} className="text-[12.5px] leading-relaxed text-ink-800">{reason.text}</li>
                    ))}
                  </ul>
                </div>
              )}
              {why.human_review_reasons.length > 0 && (
                <div className="rounded-2xl border border-ink-200 bg-ink-50 p-4 sm:col-span-2">
                  <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-ink-600">Human review reasons</p>
                  <ul className="mt-2 space-y-2">
                    {why.human_review_reasons.map((reason) => (
                      <li key={reason.code} className="text-[12.5px] leading-relaxed text-ink-800">{reason.text}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
            {why.not_this_route_explanation && (
              <Callout tone="neutral" className="mt-4" title="Alternative explanation">{why.not_this_route_explanation}</Callout>
            )}
            {why.de_licensed_distinction && (
              <div className="mt-4 rounded-2xl bg-ink-950 p-4 text-sand-50">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-teal-300">De-licensed ≠ no requirements</p>
                  {!why.de_licensed_distinction.verified && <span className="rounded-full border border-saffron-400/40 bg-saffron-400/10 px-2 py-0.5 text-[10px] font-bold text-saffron-200">Needs official confirmation</span>}
                </div>
                <p className="mt-2 text-[12.5px] leading-relaxed text-ink-200">{why.de_licensed_distinction.statement}</p>
                <p className="mt-2 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-2 text-[12px] leading-relaxed">{why.de_licensed_distinction.caveat}</p>
              </div>
            )}
          </section>

          {/* Applicable sources */}
          <section className="card p-5 sm:p-6">
            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink-100 text-ink-700"><Link2 className="h-4 w-4" /></span>
              <div>
                <p className="eyebrow">Applicable sources</p>
                <h2 className="font-display text-2xl font-semibold text-ink-950">Official source register for this case</h2>
              </div>
            </div>
            <ul className="mt-4 space-y-2.5">
              {report.applicable_sources.map((source) => (
                <li key={source.id} className="rounded-2xl border border-ink-100 bg-sand-50/70 px-4 py-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <SourceChip sourceId={source.id} />
                    <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${source.needs_verification || !source.is_available ? "border-saffron-200 bg-saffron-100 text-saffron-700" : "border-teal-200 bg-teal-50 text-teal-700"}`}>
                      {source.needs_verification || !source.is_available ? "Needs official confirmation" : source.status.replaceAll("_", " ")}
                    </span>
                  </div>
                  <p className="mt-1.5 text-[12.5px] font-semibold text-ink-900">{source.title}</p>
                  <p className="text-[11.5px] text-ink-500">{source.authority}{source.relevant_section ? ` · ${source.relevant_section}` : ""}{source.last_verified_date ? ` · Last verified ${source.last_verified_date}` : ""}</p>
                  {source.official_url && <div className="mt-1.5"><SourceLink href={source.official_url}>Open official source</SourceLink></div>}
                </li>
              ))}
            </ul>
          </section>
        </div>

        <aside className="min-w-0 space-y-5">
          {/* Status summary */}
          <section className="card p-5">
            <p className="eyebrow">Report at a glance</p>
            <dl className="mt-3 divide-y divide-ink-100 text-[12px]">
              <div className="flex items-start justify-between gap-3 py-2.5">
                <dt className="text-ink-500">Readiness status</dt>
                <dd className={`text-right font-semibold ${style.text}`}>{report.readiness_label}</dd>
              </div>
              <div className="flex items-start justify-between gap-3 py-2.5">
                <dt className="text-ink-500">Ready for human review</dt>
                <dd className="text-right font-semibold text-ink-900">{report.ready_for_human_review ? "Yes" : "No"}</dd>
              </div>
              <div className="flex items-start justify-between gap-3 py-2.5">
                <dt className="text-ink-500">Government approval</dt>
                <dd className="inline-flex items-center gap-1 text-right font-semibold text-rose-600"><XCircle className="h-3.5 w-3.5" /> No</dd>
              </div>
              <div className="flex items-start justify-between gap-3 py-2.5">
                <dt className="text-ink-500">Submitted application</dt>
                <dd className="text-right font-semibold text-ink-900">No · ID: none</dd>
              </div>
              <div className="flex items-start justify-between gap-3 py-2.5">
                <dt className="text-ink-500">Official source issue</dt>
                <dd className="text-right font-semibold text-ink-900">{contradictions.needs_official_confirmation ? "Needs official confirmation" : "None found"}</dd>
              </div>
              <div className="flex items-start justify-between gap-3 py-2.5">
                <dt className="text-ink-500">Initial documents</dt>
                <dd className="text-right font-semibold text-ink-900">
                  {report.document_checklist.summary.application_documents_confirmed}/{report.document_checklist.summary.application_documents_required} confirmed
                </dd>
              </div>
              <div className="flex items-start justify-between gap-3 py-2.5">
                <dt className="text-ink-500">D-1 before release</dt>
                <dd className="text-right font-semibold text-ink-900">
                  {report.document_checklist.summary.pre_release_documents_pending.length > 0 ? "Pending (tracked separately)" : "Complete"}
                </dd>
              </div>
            </dl>
          </section>

          {/* Business snapshot */}
          <section className="card p-5">
            <p className="eyebrow">Business snapshot</p>
            <p className="mt-2 font-display text-xl font-semibold leading-tight text-ink-950">{String(report.business_profile.business.name ?? "")}</p>
            <p className="mt-1 text-[12px] text-ink-500">
              {report.business_profile.business.is_synthetic ? "Synthetic demo profile" : "User-entered profile"}
            </p>
            <dl className="mt-3 space-y-2 text-[12px]">
              <div className="flex justify-between gap-3"><dt className="text-ink-500">State</dt><dd className="font-medium text-ink-800">{valueText(report.business_profile.site?.state)}</dd></div>
              <div className="flex justify-between gap-3"><dt className="text-ink-500">District</dt><dd className="font-medium text-ink-800">{valueText(report.business_profile.site?.district)}</dd></div>
              <div className="flex justify-between gap-3"><dt className="text-ink-500">Occupancy</dt><dd className="font-medium text-ink-800">{valueText(report.business_profile.site?.occupancy_type)}</dd></div>
              <div className="flex justify-between gap-3">
                <dt className="text-ink-500">Chargers</dt>
                <dd className="max-w-[170px] text-right font-medium text-ink-800">
                  {report.business_profile.chargers.length ? valueText(report.business_profile.chargers) : "TO_BE_CONFIRMED"}
                </dd>
              </div>
            </dl>
          </section>

          {/* Technical review */}
          <section className="card p-5">
            <p className="eyebrow">Technical review</p>
            {report.technical_review_requirements.length === 0 ? (
              <p className="mt-2 text-[12.5px] text-ink-500">No technical confirmations are flagged.</p>
            ) : (
              <ul className="mt-3 space-y-2.5">
                {report.technical_review_requirements.map((item) => (
                  <li key={item.key} className="rounded-xl border border-ink-100 bg-sand-50/70 px-3 py-2.5">
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-[12px] font-semibold text-ink-900">{item.label}</p>
                      <span className={`shrink-0 rounded-full px-2 py-0.5 text-[9.5px] font-bold ${item.status === "CONFIRMED" ? "bg-teal-100 text-teal-700" : "bg-saffron-100 text-saffron-700"}`}>{item.status.replaceAll("_", " ")}</span>
                    </div>
                    <p className="mt-1 text-[11.5px] leading-relaxed text-ink-600">{item.message}</p>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* Official handoff */}
          <section className="rounded-[2rem] bg-ink-950 p-5 text-sand-50 sm:p-6">
            <div className="flex items-center justify-between gap-2">
              <p className="text-[10.5px] font-bold uppercase tracking-[0.16em] text-teal-300">Official links</p>
              <ShieldCheck className="h-4 w-4 text-teal-300" />
            </div>
            <h2 className="mt-1.5 font-display text-2xl font-semibold leading-tight">Submit only on MSEDCL’s portal.</h2>
            <p className="mt-2 text-[12px] leading-relaxed text-ink-300">
              A human reviewer should read this report and the working draft first. OTP verification and final submission happen only on the
              official portal, by you.
            </p>
            <div className="mt-4 flex flex-col gap-2">
              <a href={report.official_links.application || OFFICIAL_LINKS.application} target="_blank" rel="noreferrer noopener" className="inline-flex items-center justify-center gap-2 rounded-xl bg-sand-50 px-4 py-2.5 text-[12.5px] font-semibold text-ink-950 transition hover:bg-white">
                Official EVCS application <ExternalLink className="h-3.5 w-3.5" />
              </a>
              <a href={report.official_links.document_checklist || OFFICIAL_LINKS.checklist} target="_blank" rel="noreferrer noopener" className="inline-flex items-center justify-center gap-2 rounded-xl border border-white/20 px-4 py-2.5 text-[12.5px] font-semibold text-sand-50 transition hover:bg-white/10">
                Official document checklist <ExternalLink className="h-3.5 w-3.5" />
              </a>
              <Link to="/draft" className="inline-flex items-center justify-center gap-2 rounded-xl border border-white/20 px-4 py-2.5 text-[12.5px] font-semibold text-sand-50 transition hover:bg-white/10">
                Open working draft <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            <p className="mt-4 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-2 text-[11px] leading-relaxed text-ink-300">
              RAASTA is a regulatory navigator and drafting assistant. It is not a government portal, not a consultant and not a substitute
              for a qualified electrical professional or lawyer.
            </p>
          </section>

          <div className="rounded-3xl border border-ink-200/70 bg-white p-5">
            <NotApprovalNote />
            <Link to="/draft" className="btn-secondary mt-3 w-full !py-2 text-xs">Review the working draft <ArrowRight className="h-3.5 w-3.5" /></Link>
            <Link to="/documents" className="btn-ghost mt-1 w-full !py-2 text-xs">Go to documents</Link>
          </div>
        </aside>
      </div>
    </>
  );
}
