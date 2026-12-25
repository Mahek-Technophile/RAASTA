import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  BookOpen,
  ExternalLink,
  Info,
  Link2,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import {
  Callout,
  InlineSpinner,
  PageHeader,
  SourceChip,
} from "../components/ui";
import { useApp } from "../context/AppContext";
import { OFFICIAL_LINKS, type SourceItem } from "../types";

function needsConfirmation(source: SourceItem): boolean {
  return Boolean(source.needs_verification || !source.is_available || source.status !== "AVAILABLE");
}

function statusLabel(source: SourceItem): string {
  if (needsConfirmation(source)) return "Needs official confirmation";
  return source.status.replaceAll("_", " ").toLowerCase().replace(/\b\w/g, (char) => char.toUpperCase());
}

function SourceCard({ source }: { source: SourceItem }) {
  const flagged = needsConfirmation(source);
  const used = source.used_by;
  const usedTotal = (used?.fields?.length ?? 0) + (used?.documents?.length ?? 0) + (used?.route_statements?.length ?? 0);

  return (
    <article className={`card flex flex-col p-5 ${flagged ? "border-saffron-300 bg-saffron-100/20" : ""}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <SourceChip sourceId={source.id} />
        <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-bold ${
          flagged ? "border-saffron-300 bg-saffron-100 text-saffron-700" : "border-teal-200 bg-teal-50 text-teal-700"
        }`}>
          {flagged ? <ShieldAlert className="h-3 w-3" /> : <ShieldCheck className="h-3 w-3" />}
          {statusLabel(source)}
        </span>
      </div>

      <h3 className="mt-3 font-display text-xl font-semibold leading-tight text-ink-950">{source.title}</h3>
      <p className="mt-1 text-[12px] font-semibold text-ink-600">{source.authority}</p>

      <dl className="mt-3 grid grid-cols-2 gap-x-3 gap-y-2 text-[11px]">
        <div>
          <dt className="font-bold uppercase tracking-wide text-ink-400">Document type</dt>
          <dd className="mt-0.5 text-ink-700">{source.document_type.replaceAll("_", " ")}</dd>
        </div>
        <div>
          <dt className="font-bold uppercase tracking-wide text-ink-400">Confidence</dt>
          <dd className="mt-0.5 text-ink-700">{source.confidence ? source.confidence.replaceAll("_", " ") : "—"}</dd>
        </div>
        {source.publication_date && (
          <div>
            <dt className="font-bold uppercase tracking-wide text-ink-400">Published</dt>
            <dd className="mt-0.5 text-ink-700">{source.publication_date}</dd>
          </div>
        )}
        {source.effective_date && (
          <div>
            <dt className="font-bold uppercase tracking-wide text-ink-400">Effective</dt>
            <dd className="mt-0.5 text-ink-700">{source.effective_date}</dd>
          </div>
        )}
        {source.last_verified_date && (
          <div>
            <dt className="font-bold uppercase tracking-wide text-ink-400">Last verified</dt>
            <dd className="mt-0.5 text-ink-700">{source.last_verified_date}</dd>
          </div>
        )}
      </dl>

      {source.relevant_section && (
        <p className="mt-3 rounded-xl border border-ink-100 bg-sand-50/70 px-3 py-2 text-[11.5px] leading-relaxed text-ink-700">
          <span className="font-semibold text-ink-800">Relevant section:</span> {source.relevant_section}
        </p>
      )}
      {source.supports_summary && (
        <p className="mt-2 text-[12.5px] leading-relaxed text-ink-700">{source.supports_summary}</p>
      )}
      {source.version_notes && (
        <p className="mt-2 flex items-start gap-1.5 text-[11.5px] leading-relaxed text-ink-500">
          <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" /> {source.version_notes}
        </p>
      )}

      {usedTotal > 0 && (
        <details className="group mt-3 rounded-xl border border-ink-100 bg-white/70">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-2 px-3 py-2 text-[11px] font-semibold text-ink-600">
            <span>Used by {used?.fields.length ?? 0} fields · {used?.documents.length ?? 0} documents · {used?.route_statements.length ?? 0} route statements</span>
            <span className="text-ink-400 transition group-open:rotate-180">▾</span>
          </summary>
          <div className="space-y-2 border-t border-ink-100 px-3 py-2.5 text-[11px] leading-relaxed text-ink-600">
            {(used?.fields?.length ?? 0) > 0 && (
              <p><span className="font-semibold text-ink-800">Fields:</span> <span className="font-mono text-[10px]">{used!.fields.join(", ")}</span></p>
            )}
            {(used?.documents?.length ?? 0) > 0 && (
              <p><span className="font-semibold text-ink-800">Documents:</span> <span className="font-mono text-[10px]">{used!.documents.join(", ")}</span></p>
            )}
            {(used?.route_statements?.length ?? 0) > 0 && (
              <p><span className="font-semibold text-ink-800">Route statements:</span> <span className="font-mono text-[10px]">{used!.route_statements.join(", ")}</span></p>
            )}
          </div>
        </details>
      )}

      <div className="mt-auto pt-4">
        {source.official_url ? (
          <a href={source.official_url} target="_blank" rel="noreferrer noopener" className="inline-flex items-center gap-1.5 text-[12px] font-semibold text-teal-700 hover:text-teal-600">
            Open official source <ExternalLink className="h-3.5 w-3.5" />
          </a>
        ) : (
          <span className="text-[11.5px] text-ink-400">No public URL recorded in the register</span>
        )}
      </div>
    </article>
  );
}

export function SourcesPage() {
  const { sourcesPayload, refreshAll, busy } = useApp();
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<"all" | "available" | "confirm">("all");

  const items = sourcesPayload?.items ?? [];
  const filtered = useMemo(() => {
    const query = search.trim().toLowerCase();
    return items.filter((source) => {
      const flagged = needsConfirmation(source);
      if (filter === "available" && flagged) return false;
      if (filter === "confirm" && !flagged) return false;
      if (!query) return true;
      return [source.id, source.title, source.authority, source.supports_summary ?? "", source.relevant_section ?? ""]
        .join(" ")
        .toLowerCase()
        .includes(query);
    });
  }, [items, search, filter]);

  const flaggedCount = items.filter(needsConfirmation).length;

  return (
    <>
      <PageHeader
        eyebrow="Regulatory sources"
        title="Every claim has an official source."
        description={
          <>
            RAASTA uses official MSEDCL, Ministry of Power and MERC sources only. When a source is unavailable, outdated or cannot be
            checked, the affected requirement shows <strong className="font-semibold text-saffron-700">Needs official confirmation</strong>{" "}
            instead of guessing a fee, deadline, load limit, tariff or document rule.
          </>
        }
        actions={
          <>
            <button type="button" onClick={() => void refreshAll()} disabled={busy === "refresh"} className="btn-secondary">
              <RefreshCw className={`h-4 w-4 ${busy === "refresh" ? "animate-spin" : ""}`} /> Refresh register
            </button>
            <a href={OFFICIAL_LINKS.application} target="_blank" rel="noreferrer noopener" className="btn-teal">
              Official MSEDCL form <ExternalLink className="h-4 w-4" />
            </a>
          </>
        }
      />

      {!sourcesPayload ? (
        <div className="card flex items-center gap-3 p-6 text-sm text-ink-600"><InlineSpinner /> Loading the source register…</div>
      ) : (
        <>
          <div className="mb-6 grid gap-4 md:grid-cols-3">
            <section className="card p-5">
              <p className="eyebrow">Registered sources</p>
              <p className="mt-2 font-display text-4xl font-semibold text-ink-950">{sourcesPayload.total}</p>
              <p className="mt-1 text-[12px] text-ink-500">Each source is versioned and mapped to fields, documents and route statements.</p>
            </section>
            <section className={`card p-5 ${flaggedCount > 0 ? "border-saffron-300 bg-saffron-100/30" : ""}`}>
              <p className="eyebrow">Needs official confirmation</p>
              <p className={`mt-2 font-display text-4xl font-semibold ${flaggedCount > 0 ? "text-saffron-700" : "text-ink-950"}`}>{flaggedCount}</p>
              <p className="mt-1 text-[12px] text-ink-500">
                {flaggedCount > 0
                  ? "Affected requirements are flagged and are not treated as verified."
                  : "Every registered source is currently available in the register."}
              </p>
            </section>
            <section className="card p-5">
              <p className="eyebrow">Register last verified</p>
              <p className="mt-2 font-display text-2xl font-semibold text-ink-950">{sourcesPayload.last_verified_date}</p>
              <p className="mt-1 text-[12px] text-ink-500">Source availability is part of readiness: unavailable sources block a clean human-review pack.</p>
            </section>
          </div>

          <Callout tone="neutral" className="mb-6" title="Source governance">
            <p>{sourcesPayload.governance_note}</p>
            <p className="mt-2 text-[12px] text-ink-600">
              RAASTA never invents fees, deadlines, tariff values, load limits, required documents or approval timelines. If an official
              page changes, the affected item is marked <strong className="font-semibold text-saffron-700">Needs official confirmation</strong>{" "}
              until a person checks it.
            </p>
          </Callout>

          <div className="no-print mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="relative w-full sm:max-w-sm">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" />
              <input
                className="input !pl-9"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search by title, ID, authority or section…"
                aria-label="Search sources"
              />
            </div>
            <div className="flex flex-wrap gap-1.5">
              {([
                { id: "all", label: `All (${items.length})` },
                { id: "available", label: `Available (${items.length - flaggedCount})` },
                { id: "confirm", label: `Needs official confirmation (${flaggedCount})` },
              ] as const).map((option) => (
                <button
                  key={option.id}
                  type="button"
                  onClick={() => setFilter(option.id)}
                  aria-pressed={filter === option.id}
                  className={`rounded-full border px-3 py-1.5 text-[11.5px] font-semibold transition ${
                    filter === option.id
                      ? "border-ink-950 bg-ink-950 text-sand-50"
                      : "border-ink-200 bg-white text-ink-600 hover:border-ink-300 hover:bg-ink-50"
                  }`}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>

          {filtered.length === 0 ? (
            <div className="card flex flex-col items-center gap-2 p-10 text-center">
              <BookOpen className="h-7 w-7 text-ink-300" />
              <p className="font-display text-xl font-semibold text-ink-900">No source matches that filter</p>
              <p className="text-[12.5px] text-ink-500">Clear the search or choose another filter.</p>
              <button type="button" onClick={() => { setSearch(""); setFilter("all"); }} className="btn-secondary mt-2 !py-2 text-xs">
                Reset filters
              </button>
            </div>
          ) : (
            <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
              {filtered.map((source) => <SourceCard key={source.id} source={source} />)}
            </div>
          )}

          <section className="mt-8 grid gap-5 lg:grid-cols-2">
            <div className="card p-5 sm:p-6">
              <div className="flex items-center gap-2.5">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink-100 text-ink-700"><Link2 className="h-4 w-4" /></span>
                <h2 className="font-display text-2xl font-semibold text-ink-950">Official links used by RAASTA</h2>
              </div>
              <ul className="mt-4 space-y-2.5 text-[13px]">
                <li>
                  <a href={sourcesPayload.official_links.application} target="_blank" rel="noreferrer noopener" className="flex items-start justify-between gap-3 rounded-2xl border border-ink-100 bg-sand-50/70 px-4 py-3 font-medium text-ink-800 transition hover:border-teal-200 hover:bg-teal-50/50">
                    <span>MSEDCL EVCS new connection application form</span>
                    <ExternalLink className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" />
                  </a>
                </li>
                {sourcesPayload.official_links.checklist && (
                  <li>
                    <a href={sourcesPayload.official_links.checklist} target="_blank" rel="noreferrer noopener" className="flex items-start justify-between gap-3 rounded-2xl border border-ink-100 bg-sand-50/70 px-4 py-3 font-medium text-ink-800 transition hover:border-teal-200 hover:bg-teal-50/50">
                      <span>MSEDCL EVCS required documents checklist (PDF)</span>
                      <ExternalLink className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" />
                    </a>
                  </li>
                )}
              </ul>
            </div>
            <div className="card p-5 sm:p-6">
              <div className="flex items-center gap-2.5">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-saffron-100 text-saffron-700"><ShieldAlert className="h-4 w-4" /></span>
                <h2 className="font-display text-2xl font-semibold text-ink-950">When a source cannot be confirmed</h2>
              </div>
              <ol className="mt-4 space-y-2.5 text-[12.5px] leading-relaxed text-ink-700">
                <li className="flex gap-2.5"><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-ink-950 font-display text-[10px] font-semibold text-sand-50">1</span> The affected field, document or route statement is flagged &ldquo;Needs official confirmation&rdquo;.</li>
                <li className="flex gap-2.5"><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-ink-950 font-display text-[10px] font-semibold text-sand-50">2</span> The readiness report lists the unavailable source and what it affects.</li>
                <li className="flex gap-2.5"><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-ink-950 font-display text-[10px] font-semibold text-sand-50">3</span> The draft and route do not claim the unverified requirement as settled.</li>
                <li className="flex gap-2.5"><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-ink-950 font-display text-[10px] font-semibold text-sand-50">4</span> A person checks the official MSEDCL / MERC / Ministry of Power source before relying on it.</li>
              </ol>
              <Link to="/readiness" className="btn-secondary mt-4 !py-2.5 text-xs">See readiness flags <span aria-hidden="true">→</span></Link>
            </div>
          </section>
        </>
      )}
    </>
  );
}
