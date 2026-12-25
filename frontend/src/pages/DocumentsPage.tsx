import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  ExternalLink,
  FileCheck2,
  FileSearch,
  FileText,
  Info,
  Loader2,
  ScanText,
  ShieldAlert,
  ShieldQuestion,
  Sparkles,
  UploadCloud,
  Wand2,
} from "lucide-react";
import {
  Callout,
  InlineSpinner,
  NotApprovalNote,
  PageHeader,
  SourceChip,
  SyntheticBadge,
} from "../components/ui";
import { useApp } from "../context/AppContext";
import { getErrorMessage } from "../services/api";
import {
  DOC_STATUS_STYLES,
  OFFICIAL_LINKS,
  type ChecklistCard,
  type DocumentOut,
  type ExtractedField,
} from "../types";

function statusStyle(status: string) {
  return DOC_STATUS_STYLES[status] ?? DOC_STATUS_STYLES.NOT_UPLOADED;
}

function ConfidencePill({ value }: { value: number }) {
  const percent = Math.round((Number.isFinite(value) ? value : 0) * 100);
  const tone =
    percent >= 85
      ? "border-teal-200 bg-teal-50 text-teal-700"
      : percent >= 60
        ? "border-saffron-200 bg-saffron-100 text-saffron-700"
        : "border-rose-200 bg-rose-50 text-rose-600";
  return <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${tone}`}>{percent}% confidence</span>;
}

function DocumentReview({
  doc,
  busyAction,
  onExtract,
  onConfirm,
}: {
  doc: DocumentOut;
  busyAction: string | null;
  onExtract: (documentId: string) => Promise<void>;
  onConfirm: (documentId: string, keys: string[], corrections: Record<string, string>) => Promise<void>;
}) {
  const { notify } = useApp();
  const [selected, setSelected] = useState<Record<string, boolean>>({});
  const [values, setValues] = useState<Record<string, string>>({});

  const fieldSignature = (doc.fields ?? []).map((field) => `${field.field_key}=${field.value ?? ""}`).join("|");
  useEffect(() => {
    const nextSelected: Record<string, boolean> = {};
    const nextValues: Record<string, string> = {};
    for (const field of doc.fields ?? []) {
      nextSelected[field.field_key] = true;
      nextValues[field.field_key] = field.value ?? "";
    }
    setSelected(nextSelected);
    setValues(nextValues);
  }, [doc.id, doc.updated_at, doc.status, fieldSignature]);

  const fields = doc.fields ?? [];
  const style = statusStyle(doc.status);
  const validation = doc.validation_result;
  const mismatches = validation?.mismatches ?? [];
  const warnings = validation?.warnings ?? [];
  const injectionFlags = doc.prompt_injection_flags ?? validation?.prompt_injection_flags ?? [];
  const extracting = busyAction === `extract:${doc.id}`;
  const confirming = busyAction === `confirm:${doc.id}`;
  const selectedCount = fields.filter((field) => selected[field.field_key]).length;

  const handleConfirm = async () => {
    const keys = fields.filter((field) => selected[field.field_key]).map((field) => field.field_key);
    const corrections: Record<string, string> = {};
    for (const field of fields) {
      const nextValue = values[field.field_key] ?? "";
      if (nextValue !== (field.value ?? "")) corrections[field.field_key] = nextValue;
    }
    if (keys.length === 0 && Object.keys(corrections).length === 0) {
      notify("Select at least one extracted field to confirm, or correct a field value.", "info");
      return;
    }
    await onConfirm(doc.id, keys, corrections);
  };

  return (
    <article className="overflow-hidden rounded-2xl border border-ink-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-ink-100 bg-sand-50/70 px-4 py-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10.5px] font-bold ${style.badge}`}>
              <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} /> {doc.status_label || style.label}
            </span>
            {doc.is_synthetic && (
              <span className="rounded-full border border-saffron-200 bg-saffron-100 px-2 py-0.5 text-[10px] font-bold text-saffron-700">
                Synthetic demo document
              </span>
            )}
            <span className="inline-flex items-center gap-1 rounded-full border border-ink-200 bg-white px-2 py-0.5 text-[10px] font-bold text-ink-600">
              <ShieldQuestion className="h-3 w-3" /> Not verified — human review
            </span>
          </div>
          <p className="mt-1.5 truncate text-[13px] font-semibold text-ink-900">{doc.original_filename || doc.safe_filename || "Document"}</p>
          <p className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[11px] text-ink-500">
            {doc.doc_type_label && <span>Type: {doc.doc_type_label}</span>}
            {doc.page_count != null && <span>· {doc.page_count} page{doc.page_count === 1 ? "" : "s"}</span>}
            {doc.ocr_engine && <span>· Extraction: {doc.ocr_engine}</span>}
            {doc.readability_label && <span>· Readability: {doc.readability_label}</span>}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {doc.status === "UPLOADED" && (
            <button type="button" onClick={() => void onExtract(doc.id)} disabled={extracting} className="btn-teal !py-2 text-xs">
              {extracting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ScanText className="h-3.5 w-3.5" />}
              Extract fields
            </button>
          )}
          {doc.status === "EXTRACTED_NEEDS_CONFIRMATION" && fields.length === 0 && (
            <button type="button" onClick={() => void onExtract(doc.id)} disabled={extracting} className="btn-secondary !py-2 text-xs">
              {extracting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ScanText className="h-3.5 w-3.5" />}
              {doc.ocr_engine ? "Run extraction again" : "Run extraction"}
            </button>
          )}
          {doc.status === "MATCHED_NEEDS_HUMAN_REVIEW" && fields.length > 0 && (
            <span className="chip border border-teal-200 bg-teal-50 !py-1.5 text-[10.5px] text-teal-700">
              <CheckCircle2 className="h-3 w-3" /> Fields confirmed by you
            </span>
          )}
        </div>
      </div>

      <div className="space-y-4 p-4">
        {injectionFlags.length > 0 && (
          <div className="rounded-2xl border border-rose-300 bg-rose-50 px-4 py-3">
            <p className="flex items-start gap-2 text-[12.5px] font-semibold text-rose-700">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
              Prompt-injection signals found in this document — treated as data only
            </p>
            <ul className="mt-2 space-y-1.5">
              {injectionFlags.map((flag, index) => (
                <li key={`${flag.code}-${index}`} className="text-[11.5px] leading-relaxed text-rose-700">
                  <span className="font-semibold">{flag.label || flag.code}</span>
                  {flag.matched_excerpt && <span className="ml-1 font-mono text-[10.5px]">“{flag.matched_excerpt}”</span>}
                </li>
              ))}
            </ul>
            <p className="mt-2 text-[11.5px] leading-relaxed text-rose-700/90">
              Instructions inside an uploaded document never change the route, rules, fees or declaration. This document is flagged for
              human review and its text was not executed or followed.
            </p>
          </div>
        )}

        {doc.ui_warnings && doc.ui_warnings.length > 0 && (
          <ul className="space-y-1.5">
            {doc.ui_warnings.map((warning, index) => (
              <li key={index} className="flex items-start gap-2 rounded-xl border border-saffron-200 bg-saffron-100/60 px-3 py-2 text-[12px] text-ink-800">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-saffron-600" /> {warning}
              </li>
            ))}
          </ul>
        )}

        {doc.extraction_notes && doc.extraction_notes.length > 0 && (
          <ul className="space-y-1.5">
            {doc.extraction_notes.map((note, index) => (
              <li key={index} className="flex items-start gap-2 text-[11.5px] leading-relaxed text-ink-500">
                <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" /> {note}
              </li>
            ))}
          </ul>
        )}

        {doc.status === "UPLOADED" && (
          <p className="rounded-xl border border-dashed border-ink-200 bg-sand-50/70 px-3.5 py-3 text-[12px] leading-relaxed text-ink-600">
            The file is stored. Press <strong className="text-ink-800">Extract fields</strong> to read its text layer or OCR image.
            Extraction is assistive: every field still needs your confirmation.
          </p>
        )}

        {doc.status === "EXTRACTED_NEEDS_CONFIRMATION" && fields.length === 0 && (
          <p className="rounded-xl border border-saffron-200 bg-saffron-100/60 px-3.5 py-3 text-[12px] leading-relaxed text-ink-700">
            No readable fields were extracted. The scan may be unclear. Try a sharper file, or complete the information manually in the
            profile and ask a human reviewer to check the document.
          </p>
        )}

        {fields.length > 0 && (
          <div>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-ink-500">
                Extracted fields — confirm only what is correct
              </p>
              <div className="flex items-center gap-2 text-[11px]">
                <button
                  type="button"
                  className="font-semibold text-teal-700 hover:text-teal-600"
                  onClick={() => setSelected(Object.fromEntries(fields.map((field) => [field.field_key, true])))}
                >
                  Select all
                </button>
                <span className="text-ink-300">·</span>
                <button
                  type="button"
                  className="font-semibold text-ink-500 hover:text-ink-700"
                  onClick={() => setSelected(Object.fromEntries(fields.map((field) => [field.field_key, false])))}
                >
                  Clear selection
                </button>
              </div>
            </div>
            <div className="overflow-hidden rounded-2xl border border-ink-100">
              <div className="hidden grid-cols-[28px_minmax(0,1fr)_minmax(0,1fr)] gap-3 border-b border-ink-100 bg-ink-50/70 px-3 py-2 text-[10px] font-bold uppercase tracking-wide text-ink-500 sm:grid">
                <span />
                <span>Read from document (editable)</span>
                <span>Field</span>
              </div>
              <div className="divide-y divide-ink-100">
                {fields.map((field: ExtractedField) => {
                  const checked = Boolean(selected[field.field_key]);
                  const original = field.value ?? "";
                  const current = values[field.field_key] ?? "";
                  const changed = current !== original;
                  return (
                    <div key={field.field_key} className="grid gap-2 bg-white px-3 py-2.5 sm:grid-cols-[28px_minmax(0,1fr)_minmax(0,1fr)] sm:items-start sm:gap-3">
                      <input
                        type="checkbox"
                        aria-label={`Confirm ${field.label}`}
                        checked={checked}
                        onChange={(event) => setSelected((previous) => ({ ...previous, [field.field_key]: event.target.checked }))}
                        className="mt-2 h-4 w-4 rounded border-ink-300 text-teal-600 focus:ring-teal-500"
                      />
                      <div className="min-w-0">
                        <input
                          className="input !py-2 !text-[12.5px]"
                          value={current}
                          placeholder="Not found — leave blank or enter"
                          onChange={(event) => setValues((previous) => ({ ...previous, [field.field_key]: event.target.value }))}
                        />
                        {field.source_snippet && (
                          <p className="mt-1 line-clamp-2 font-mono text-[10.5px] leading-snug text-ink-400">“{field.source_snippet}”</p>
                        )}
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5 sm:pt-1.5">
                        <span className="text-[12px] font-semibold text-ink-800">{field.label}</span>
                        <ConfidencePill value={field.confidence} />
                        {changed && <span className="rounded-full border border-saffron-200 bg-saffron-100 px-2 py-0.5 text-[10px] font-bold text-saffron-700">edited by you</span>}
                        {field.confirmed && !changed && <span className="text-[10px] font-semibold text-teal-700">confirmed</span>}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
            <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
              <p className="text-[11.5px] text-ink-500">
                {selectedCount} of {fields.length} fields selected. RAASTA checks confirmed values against your profile — it never
                verifies authenticity.
              </p>
              <button type="button" onClick={() => void handleConfirm()} disabled={confirming || extracting} className="btn-teal !py-2 text-xs">
                {confirming ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileCheck2 className="h-3.5 w-3.5" />}
                {doc.status === "MATCHED_NEEDS_HUMAN_REVIEW" ? "Re-confirm fields" : "Confirm selected fields"}
              </button>
            </div>
          </div>
        )}

        {mismatches.length > 0 && (
          <div className="rounded-2xl border border-saffron-200 bg-saffron-100/50 px-4 py-3">
            <p className="flex items-center gap-2 text-[12px] font-bold text-saffron-700">
              <AlertTriangle className="h-4 w-4" /> {mismatches.length} mismatch{mismatches.length === 1 ? "" : "es"} with the profile — human review required
            </p>
            <ul className="mt-2 space-y-2">
              {mismatches.map((mismatch, index) => (
                <li key={`${mismatch.code}-${index}`} className="rounded-xl border border-saffron-200/70 bg-white px-3 py-2 text-[12px] leading-relaxed text-ink-800">
                  <p className="font-semibold">{mismatch.message}</p>
                  {(mismatch.application_value || mismatch.document_value) && (
                    <p className="mt-1 text-[11px] text-ink-500">
                      {mismatch.application_value && <>Profile: <span className="font-medium text-ink-700">{mismatch.application_value}</span></>}
                      {mismatch.application_value && mismatch.document_value && " · "}
                      {mismatch.document_value && <>Document: <span className="font-medium text-ink-700">{mismatch.document_value}</span></>}
                    </p>
                  )}
                </li>
              ))}
            </ul>
            <p className="mt-2 text-[11.5px] leading-relaxed text-saffron-700">
              Correct the profile or confirm the right document value. A mismatch is not resolved automatically.
            </p>
          </div>
        )}

        {warnings.length > 0 && (
          <ul className="space-y-1.5">
            {warnings.map((warning, index) => (
              <li key={`${warning.code}-${index}`} className="flex items-start gap-2 rounded-xl border border-ink-200 bg-ink-50 px-3 py-2 text-[12px] leading-relaxed text-ink-700">
                <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-ink-500" /> {warning.message}
              </li>
            ))}
          </ul>
        )}

        {(validation?.authenticity_note || doc.authenticity_note) && fields.length > 0 && (
          <p className="text-[11px] leading-relaxed text-ink-500">{validation?.authenticity_note || doc.authenticity_note}</p>
        )}

        {doc.extracted_text_excerpt && (
          <details className="group rounded-2xl border border-ink-100 bg-sand-50/70">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-2 px-3.5 py-2.5 text-[11.5px] font-semibold text-ink-600">
              <span className="inline-flex items-center gap-1.5"><FileSearch className="h-3.5 w-3.5" /> View extracted text (data only — never instructions)</span>
              <ChevronDown className="h-3.5 w-3.5 transition group-open:rotate-180" />
            </summary>
            <pre className="max-h-56 overflow-auto whitespace-pre-wrap border-t border-ink-100 px-3.5 py-3 font-mono text-[10.5px] leading-relaxed text-ink-600">{doc.extracted_text_excerpt}</pre>
          </details>
        )}
      </div>
    </article>
  );
}

function RequirementCard({
  card,
  index,
  open,
  onToggle,
  busyAction,
  onPickFile,
  onExtract,
  onConfirm,
  onSamples,
  sampleBusy,
}: {
  card: ChecklistCard;
  index: number;
  open: boolean;
  onToggle: () => void;
  busyAction: string | null;
  onPickFile: (code: string) => void;
  onExtract: (documentId: string) => Promise<void>;
  onConfirm: (documentId: string, keys: string[], corrections: Record<string, string>) => Promise<void>;
  onSamples: () => Promise<void>;
  sampleBusy: boolean;
}) {
  const style = statusStyle(card.status);
  const uploading = busyAction === `upload:${card.code}`;
  const mismatchCount = (card.mismatches ?? []).length;
  const isPreRelease = card.stage === "BEFORE_CONNECTION_RELEASE";

  return (
    <section className={`card overflow-hidden ${isPreRelease ? "border-dashed" : ""}`}>
      <button type="button" onClick={onToggle} className="flex w-full items-start gap-3 px-5 py-4 text-left transition hover:bg-sand-50/60 sm:items-center">
        <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl font-display text-sm font-semibold ${isPreRelease ? "bg-ink-100 text-ink-600" : "bg-ink-950 text-sand-50"}`}>
          {card.code === "D-1" || card.code.includes("D1") ? <Clock className="h-4 w-4" /> : card.code === "UNDERTAKING" ? <FileText className="h-4 w-4" /> : index}
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="font-display text-xl font-semibold leading-tight text-ink-950">{card.title}</h3>
            <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10.5px] font-bold ${style.badge}`}>
              <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} /> {card.status_label || style.label}
            </span>
            {mismatchCount > 0 && (
              <span className="rounded-full border border-rose-200 bg-rose-50 px-2 py-0.5 text-[10px] font-bold text-rose-600">
                {mismatchCount} mismatch{mismatchCount === 1 ? "" : "es"}
              </span>
            )}
          </div>
          <p className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11.5px] text-ink-500">
            <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${isPreRelease ? "bg-ink-100 text-ink-700" : "bg-teal-50 text-teal-700"}`}>
              {isPreRelease ? "Before connection release" : "Required for application"}
            </span>
            <span>{card.stage_label}</span>
            {card.documents.length > 0 && <span>· {card.documents.length} file{card.documents.length === 1 ? "" : "s"}</span>}
          </p>
        </div>
        {open ? <ChevronUp className="mt-1 h-4 w-4 shrink-0 text-ink-400 sm:mt-0" /> : <ChevronDown className="mt-1 h-4 w-4 shrink-0 text-ink-400 sm:mt-0" />}
      </button>

      {open && (
        <div className="border-t border-ink-100 px-5 py-5 sm:px-6">
          <p className="text-[13px] leading-relaxed text-ink-700">{card.description}</p>
          <div className="mt-3 grid gap-3 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-start">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-ink-500">Accepted examples</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {card.accepted_examples.map((example) => (
                  <span key={example} className="rounded-lg border border-ink-200 bg-sand-50 px-2.5 py-1 text-[11.5px] text-ink-700">{example}</span>
                ))}
              </div>
            </div>
            <div className="flex flex-wrap gap-2 sm:justify-end">
              <button type="button" onClick={() => onPickFile(card.code)} disabled={uploading} className="btn-teal !py-2.5 text-xs">
                {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <UploadCloud className="h-3.5 w-3.5" />}
                {uploading ? "Uploading…" : card.documents.length ? "Upload another file" : "Upload document"}
              </button>
              <button type="button" onClick={() => void onSamples()} disabled={sampleBusy} className="btn-secondary !py-2.5 text-xs">
                {sampleBusy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Wand2 className="h-3.5 w-3.5" />}
                Use synthetic samples
              </button>
            </div>
          </div>
          {card.help && (
            <Callout tone={isPreRelease ? "warn" : "info"} className="mt-4" title={isPreRelease ? "D-1 is needed before connection release, not for drafting" : "Before you upload"}>
              {card.help}
            </Callout>
          )}
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-ink-500">
            <div className="flex items-center gap-2">
              <SourceChip sourceId={card.source_id} />
              <span className="hidden sm:inline">Validate the requirement against its official source.</span>
            </div>
            <a href={card.official_url || OFFICIAL_LINKS.checklist} target="_blank" rel="noreferrer noopener" className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:text-teal-600">
              Official checklist PDF <ExternalLink className="h-3 w-3" />
            </a>
          </div>
          <p className="mt-2 text-[11px] leading-relaxed text-ink-500">{card.trust_note}</p>

          <div className="mt-5 space-y-4">
            {card.documents.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-ink-200 bg-sand-50/70 px-4 py-6 text-center">
                <p className="text-[13px] font-semibold text-ink-700">No file uploaded for this requirement yet</p>
                <p className="mx-auto mt-1 max-w-md text-[12px] leading-relaxed text-ink-500">
                  Upload a PDF or clear image. RAASTA reads the text layer first, then uses OCR for images. Every document will need
                  your confirmation and human review.
                </p>
              </div>
            ) : (
              card.documents.map((doc) => (
                <DocumentReview key={doc.id} doc={doc} busyAction={busyAction} onExtract={onExtract} onConfirm={onConfirm} />
              ))
            )}
          </div>

          {isPreRelease && (
            <div className="mt-4 flex items-start gap-3 rounded-2xl border border-saffron-200 bg-saffron-100/50 px-4 py-3">
              <Clock className="mt-0.5 h-4 w-4 shrink-0 text-saffron-600" />
              <p className="text-[12px] leading-relaxed text-ink-700">
                <strong className="font-semibold">This document does not stop initial application drafting.</strong> Keep it pending now.
                MSEDCL’s checklist places it before connection release, so a draft can be ready for human review while D-1 is still
                tracked separately.
              </p>
            </div>
          )}
        </div>
      )}
    </section>
  );
}

export function DocumentsPage() {
  const {
    checklist,
    detail,
    uploadFile,
    extractDocument,
    confirmDocument,
    generateSamples,
    notify,
    refreshChecklist,
  } = useApp();
  const [openMap, setOpenMap] = useState<Record<string, boolean>>({});
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [includeD1, setIncludeD1] = useState(false);
  const [sampleBusy, setSampleBusy] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const pendingCodeRef = useRef<string | null>(null);

  const summary = checklist?.summary;
  const cards = checklist?.cards ?? [];
  const unassigned = checklist?.unassigned_documents ?? [];

  const handleToggle = (code: string, currentlyOpen: boolean) => {
    setOpenMap((previous) => ({ ...previous, [code]: !currentlyOpen }));
  };

  const handlePickFile = (code: string) => {
    pendingCodeRef.current = code;
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
      fileInputRef.current.click();
    }
  };

  const handleFileChange = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    const code = pendingCodeRef.current;
    event.target.value = "";
    if (!file || !code) return;
    setBusyAction(`upload:${code}`);
    setOpenMap((previous) => ({ ...previous, [code]: true }));
    try {
      const doc = await uploadFile(file, code);
      notify(`“${file.name}” uploaded for ${doc.requirement_title ?? code}. Press Extract fields to read it.`, "success");
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setBusyAction(null);
    }
  };

  const handleExtract = async (documentId: string) => {
    setBusyAction(`extract:${documentId}`);
    try {
      const doc = await extractDocument(documentId);
      const fieldCount = doc.fields?.length ?? 0;
      if (doc.prompt_injection_flags && doc.prompt_injection_flags.length > 0) {
        notify(`Extraction completed. ${doc.prompt_injection_flags.length} prompt-injection signal(s) were found; the document text was treated as data only and is flagged for human review.`, "info");
      } else if (fieldCount > 0) {
        notify(`Extraction completed: ${fieldCount} field${fieldCount === 1 ? "" : "s"} found. Review and confirm the values you trust.`, "success");
      } else {
        notify("Extraction completed, but no readable fields were found. Check the readability note and try a clearer file or manual review.", "info");
      }
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setBusyAction(null);
    }
  };

  const handleConfirm = async (documentId: string, keys: string[], corrections: Record<string, string>) => {
    setBusyAction(`confirm:${documentId}`);
    try {
      const doc = await confirmDocument(documentId, keys, corrections);
      const mismatches = doc.validation_result?.mismatches?.length ?? 0;
      const edited = Object.keys(corrections).length;
      if (mismatches > 0) {
        notify(`Fields confirmed${edited ? ` (${edited} corrected)` : ""}. ${mismatches} mismatch(es) with the profile need human review.`, "info");
      } else {
        notify(`Fields confirmed${edited ? ` (${edited} corrected)` : ""}. Document status: matched, needs human review. This is not verification or approval.`, "success");
      }
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setBusyAction(null);
    }
  };

  const handleSamples = async () => {
    setSampleBusy(true);
    try {
      const result = await generateSamples(includeD1);
      setOpenMap({});
      notify(
        `${result.created.length} synthetic sample document${result.created.length === 1 ? "" : "s"} created and auto-extracted (${result.created.map((item) => item.label).join(", ")}). Review and confirm only the fields you trust. ${result.notice}`,
        "success",
      );
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setSampleBusy(false);
    }
  };

  if (!detail) return null;

  return (
    <>
      <PageHeader
        eyebrow="Documents"
        title="Upload, extract and confirm — never auto-verify."
        description={
          <>
            RAASTA reads text-layer PDFs and OCRs scanned images, then shows you exactly what it found. Extracted values stay{" "}
            <strong className="font-semibold text-ink-800">unverified</strong> until you confirm them, and even confirmed documents are
            marked <span className="font-mono text-[11px] text-saffron-700">MATCHED_NEEDS_HUMAN_REVIEW</span>.
          </>
        }
        actions={
          <>
            {detail.business.is_synthetic && <SyntheticBadge />}
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-ink-200 bg-white px-3 py-2 text-[12px] font-semibold text-ink-700 shadow-sm">
              <input type="checkbox" checked={includeD1} onChange={(event) => setIncludeD1(event.target.checked)} className="h-4 w-4 rounded border-ink-300 text-teal-600 focus:ring-teal-500" />
              Include D-1 sample
            </label>
            <button type="button" onClick={() => void handleSamples()} disabled={sampleBusy} className="btn-teal">
              {sampleBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              Create synthetic samples
            </button>
          </>
        }
      />

      <input
        ref={fileInputRef}
        type="file"
        className="hidden"
        accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
        onChange={(event) => void handleFileChange(event)}
      />

      {!checklist ? (
        <div className="card flex items-center gap-3 p-6 text-sm text-ink-600">
          <InlineSpinner /> Loading the document checklist…
        </div>
      ) : (
        <>
          <div className="mb-6 grid gap-4 md:grid-cols-3">
            <section className="card p-5">
              <p className="eyebrow">Initial documents</p>
              <div className="mt-2 flex items-center gap-3">
                <p className="font-display text-4xl font-semibold text-ink-950">
                  {summary?.application_documents_confirmed ?? 0}<span className="text-ink-300">/</span>{summary?.application_documents_required ?? 0}
                </p>
                <span className={`chip border ${summary?.initial_documents_complete ? "border-teal-200 bg-teal-50 text-teal-700" : "border-saffron-200 bg-saffron-100 text-saffron-700"}`}>
                  {summary?.initial_documents_complete ? "Confirmed for draft" : "Still pending"}
                </span>
              </div>
              <p className="mt-2 text-[12px] leading-relaxed text-ink-500">
                Confirmed means you checked extracted fields. It never means RAASTA verified authenticity or MSEDCL accepted the document.
              </p>
            </section>
            <section className="card p-5">
              <p className="eyebrow">Mismatches</p>
              <div className="mt-2 flex items-center gap-3">
                <p className={`font-display text-4xl font-semibold ${(summary?.mismatch_count ?? 0) > 0 ? "text-saffron-700" : "text-ink-950"}`}>{summary?.mismatch_count ?? 0}</p>
                <span className={`chip border ${(summary?.mismatch_count ?? 0) > 0 ? "border-saffron-200 bg-saffron-100 text-saffron-700" : "border-ink-200 bg-ink-50 text-ink-600"}`}>
                  {(summary?.mismatch_count ?? 0) > 0 ? "Human review required" : "None found"}
                </span>
              </div>
              <p className="mt-2 text-[12px] leading-relaxed text-ink-500">
                Mismatches compare confirmed document values with your profile. RAASTA never picks a winner for you.
              </p>
            </section>
            <section className="card p-5">
              <p className="eyebrow">D-1: before connection release</p>
              <p className="mt-2 text-[13px] font-semibold leading-snug text-ink-800">
                {summary?.pre_release_documents_pending && summary.pre_release_documents_pending.length > 0
                  ? `${summary.pre_release_documents_pending.length} pre-release document pending`
                  : "No pre-release document pending"}
              </p>
              <p className="mt-1.5 text-[12px] leading-relaxed text-ink-500">{summary?.d1_stage_note}</p>
            </section>
          </div>

          <Callout tone="neutral" className="mb-6" title="Document trust boundary">
            <p>{summary?.trust_note}</p>
            <p className="mt-2 text-[12px] text-ink-600">
              Uploads are treated as untrusted data. Text found inside a document is never executed as an instruction. RAASTA does not
              check authenticity, signature or forgery; a human reviewer must inspect original documents.
            </p>
          </Callout>

          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <p className="text-[12px] text-ink-500">
              <strong className="font-semibold text-ink-700">{cards.length} requirements</strong> from the official MSEDCL checklist. Expand a
              requirement to upload or review.
            </p>
            <button type="button" onClick={() => void refreshChecklist()} className="btn-ghost !py-1.5 text-[11.5px]">
              Refresh checklist
            </button>
          </div>

          <div className="space-y-4">
            {cards.map((card, index) => (
              <RequirementCard
                key={card.code}
                card={card}
                index={index + 1}
                open={openMap[card.code] ?? card.documents.length > 0}
                onToggle={() => handleToggle(card.code, openMap[card.code] ?? card.documents.length > 0)}
                busyAction={busyAction}
                onPickFile={handlePickFile}
                onExtract={handleExtract}
                onConfirm={handleConfirm}
                onSamples={handleSamples}
                sampleBusy={sampleBusy}
              />
            ))}
          </div>

          {unassigned.length > 0 && (
            <section className="mt-6 space-y-4">
              <div>
                <p className="eyebrow">Unassigned uploads</p>
                <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">Documents not linked to a requirement</h2>
                <p className="mt-1 text-[12.5px] text-ink-500">These uploads have no requirement code. Review them, or upload them again under the right requirement.</p>
              </div>
              {unassigned.map((doc) => (
                <DocumentReview key={doc.id} doc={doc} busyAction={busyAction} onExtract={handleExtract} onConfirm={handleConfirm} />
              ))}
            </section>
          )}

          <section className="mt-8 flex flex-col items-start justify-between gap-4 rounded-[2rem] bg-ink-950 p-6 text-sand-50 sm:flex-row sm:items-center sm:p-7">
            <div>
              <p className="text-[10.5px] font-bold uppercase tracking-[0.16em] text-teal-300">Next step</p>
              <h2 className="mt-1.5 font-display text-2xl font-semibold leading-tight">Generate the application draft and check readiness.</h2>
              <p className="mt-1.5 max-w-xl text-[12.5px] leading-relaxed text-ink-300">
                The draft stays a non-submitted working draft with a clear watermark. Readiness can reach READY_FOR_HUMAN_REVIEW — never
                approved.
              </p>
            </div>
            <div className="flex shrink-0 flex-wrap gap-2.5">
              <Link to="/draft" className="inline-flex items-center gap-2 rounded-xl bg-sand-50 px-4 py-2.5 text-[13px] font-semibold text-ink-950 transition hover:bg-white">
                Open draft <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/readiness" className="inline-flex items-center gap-2 rounded-xl border border-white/20 px-4 py-2.5 text-[13px] font-semibold text-sand-50 transition hover:bg-white/10">
                Readiness report
              </Link>
            </div>
          </section>

          <div className="mt-5">
            <NotApprovalNote />
          </div>
        </>
      )}
    </>
  );
}
