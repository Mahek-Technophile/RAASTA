import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileText,
  Gavel,
  Info,
  ListChecks,
  Loader2,
  RefreshCw,
  Route as RouteIcon,
  ShieldAlert,
  Sparkles,
  XCircle,
} from "lucide-react";
import { useState } from "react";
import {
  Callout,
  EmptyState,
  NotApprovalNote,
  PageHeader,
  RouteOutcomeBadge,
  SourceChip,
  SourceLink,
  SyntheticBadge,
} from "../components/ui";
import { useApp } from "../context/AppContext";
import { getErrorMessage } from "../services/api";
import { OFFICIAL_LINKS, ROUTE_OUTCOME_STYLES } from "../types";

const FACT_ROWS: { key: string; label: string }[] = [
  { key: "establishing_ev_charging_station", label: "Establishing an EV charging station" },
  { key: "station_type", label: "Facility type" },
  { key: "site_state", label: "State" },
  { key: "site_district", label: "District" },
  { key: "jurisdiction_confirmed", label: "MSEDCL jurisdiction confirmed" },
  { key: "has_existing_electricity_connection", label: "Existing electricity connection" },
  { key: "new_dedicated_connection_required", label: "New dedicated connection required" },
  { key: "occupancy_type", label: "Occupancy type" },
  { key: "requested_load_known", label: "Requested load known" },
  { key: "contract_demand_known", label: "Contract demand known" },
  { key: "charger_configuration_known", label: "Charger configuration known" },
  { key: "different_journey_requested", label: "Different journey requested" },
];

function displayFact(value: unknown): string {
  if (value === true) return "Yes";
  if (value === false) return "No";
  if (value === null || value === undefined || value === "") return "TO_BE_CONFIRMED";
  return String(value).replaceAll("_", " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

export function RoutePage() {
  const { route, detail, runRoute, notify, requirements } = useApp();
  const [checking, setChecking] = useState(false);

  const handleEvaluate = async () => {
    setChecking(true);
    try {
      const result = await runRoute();
      notify(`Route re-evaluated: ${result.outcome_label}.`, "success");
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setChecking(false);
    }
  };

  if (!detail) return null;

  if (!route) {
    return (
      <>
        <PageHeader eyebrow="Regulatory route" title="Route decision" />
        <EmptyState
          icon={<RouteIcon className="h-6 w-6" />}
          title="No route evaluation yet"
          description="RAASTA evaluates the route when the profile loads. You can also run the rules engine now."
          action={
            <button type="button" onClick={() => void handleEvaluate()} className="btn-teal" disabled={checking}>
              {checking ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />} Evaluate route
            </button>
          }
        />
      </>
    );
  }

  const style = ROUTE_OUTCOME_STYLES[route.outcome] ?? ROUTE_OUTCOME_STYLES.ACTION_REQUIRED;
  const facts = { ...(detail.route_facts ?? {}), ...(route.facts ?? {}) };
  const routeRequiredFields = requirements?.fields ?? [];

  return (
    <>
      <PageHeader
        eyebrow="Regulatory route"
        title="The rules engine decides. The agent explains."
        description={
          <>
            The route outcome depends only on explicit facts and the official source registry. The voice agent and language model do not
            invent eligibility, requirements, fees or deadlines.
          </>
        }
        actions={
          <>
            {detail.business.is_synthetic && <SyntheticBadge />}
            <Link to="/profile" className="btn-secondary">
              Edit route facts
            </Link>
            <button type="button" onClick={() => void handleEvaluate()} disabled={checking} className="btn-teal">
              {checking ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
              Re-evaluate route
            </button>
          </>
        }
      />

      {route.requires_official_confirmation && (
        <Callout tone="warn" className="mb-6" title="Needs official confirmation">
          One or more official sources are marked unavailable, outdated or needing verification. Affected requirements are not treated
          as verified. Check the official source before relying on this route.
        </Callout>
      )}

      {/* Outcome hero */}
      <section className={`relative mb-6 overflow-hidden rounded-[2rem] border p-6 shadow-card sm:p-8 ${style.panel}`}>
        <div className="paper-grid pointer-events-none absolute inset-0 opacity-40" />
        <div className="relative flex flex-col gap-6 lg:flex-row lg:items-start lg:justify-between">
          <div className="max-w-3xl">
            <div className="flex flex-wrap items-center gap-2.5">
              <RouteOutcomeBadge outcome={route.outcome} label={route.outcome_label} />
              <span className="chip border border-ink-200/70 bg-white/70 font-mono !text-[10px] text-ink-600">{route.route_code}</span>
              <span className="chip border border-ink-200/70 bg-white/70 text-ink-600">Single supported journey</span>
            </div>
            <h2 className="mt-4 font-display text-[30px] font-semibold leading-[1.08] text-ink-950 sm:text-[38px]">{route.title}</h2>
            <p className="mt-3 max-w-2xl text-[14.5px] leading-relaxed text-ink-700">{route.summary}</p>
            {route.evaluated_at && (
              <p className="mt-3 text-[11px] text-ink-500">Evaluated {new Date(route.evaluated_at).toLocaleString()}</p>
            )}
          </div>
          <div className="flex shrink-0 flex-col gap-2.5 sm:flex-row lg:flex-col">
            <a href={OFFICIAL_LINKS.application} target="_blank" rel="noreferrer noopener" className="btn-primary">
              <FileText className="h-4 w-4" /> Official MSEDCL form
            </a>
            <Link to="/readiness" className="btn-secondary">
              <ListChecks className="h-4 w-4" /> Open readiness report
            </Link>
          </div>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.15fr)_minmax(300px,0.85fr)]">
        <div className="min-w-0 space-y-5">
          {route.not_this_route_reasons.length > 0 && (
            <section className="card border-rose-500/25 p-5 sm:p-6">
              <div className="flex items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-rose-50 text-rose-600">
                  <XCircle className="h-5 w-5" />
                </span>
                <div>
                  <p className="eyebrow !text-rose-600">Different route or no route</p>
                  <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">Why this journey does not fit</h2>
                </div>
              </div>
              <ul className="mt-4 space-y-3">
                {route.not_this_route_reasons.map((reason) => (
                  <li key={reason.code} className="rounded-2xl border border-rose-500/15 bg-rose-50/60 px-4 py-3">
                    <p className="text-[13.5px] leading-relaxed text-ink-800">{reason.text}</p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {(reason.source_ids ?? []).map((id) => <SourceChip key={id} sourceId={id} />)}
                    </div>
                  </li>
                ))}
              </ul>
              {route.not_this_route_explanation && (
                <Callout tone="neutral" className="mt-4" title="Alternative explanation">
                  {route.not_this_route_explanation}
                </Callout>
              )}
              <p className="mt-4 text-[12.5px] leading-relaxed text-ink-600">
                RAASTA supports only the MSEDCL EVCS new-connection journey. It does not complete GST, incorporation, subsidy, fire NOC,
                municipal permissions or an existing-connection load-change application. Use the proper authority or a qualified
                professional for those.
              </p>
            </section>
          )}

          {route.human_review_reasons.length > 0 && (
            <section className="card p-5 sm:p-6">
              <div className="flex items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-ink-100 text-ink-800">
                  <ShieldAlert className="h-5 w-5" />
                </span>
                <div>
                  <p className="eyebrow !text-ink-600">Human review required</p>
                  <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">Issues a person must review first</h2>
                </div>
              </div>
              <ul className="mt-4 space-y-3">
                {route.human_review_reasons.map((reason) => (
                  <li key={reason.code} className="rounded-2xl border border-ink-200 bg-ink-50/70 px-4 py-3">
                    <p className="text-[13.5px] leading-relaxed text-ink-800">{reason.text}</p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {(reason.source_ids ?? []).map((id) => <SourceChip key={id} sourceId={id} />)}
                    </div>
                  </li>
                ))}
              </ul>
              {route.not_this_route_explanation && route.not_this_route_reasons.length === 0 && (
                <Callout tone="info" className="mt-4" title="New connection or load change?">
                  {route.not_this_route_explanation}
                </Callout>
              )}
            </section>
          )}

          <section className="card p-5 sm:p-6">
            <div className="flex items-start gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-teal-50 text-teal-700">
                <CheckCircle2 className="h-5 w-5" />
              </span>
              <div>
                <p className="eyebrow">Why this route was selected</p>
                <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">Facts that match the journey</h2>
              </div>
            </div>
            {route.reasons.length === 0 ? (
              <p className="mt-4 rounded-2xl border border-dashed border-ink-200 px-4 py-5 text-sm text-ink-500">
                No positive route facts are recorded yet. Complete the route context and profile fields, then re-evaluate.
              </p>
            ) : (
              <ul className="mt-4 space-y-3">
                {route.reasons.map((reason) => (
                  <li key={reason.code} className="rounded-2xl border border-teal-100 bg-teal-50/50 px-4 py-3">
                    <p className="text-[13.5px] leading-relaxed text-ink-800">{reason.text}</p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {(reason.source_ids ?? []).map((id) => <SourceChip key={id} sourceId={id} />)}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {route.warnings.length > 0 && (
            <section className="card p-5 sm:p-6">
              <div className="flex items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-saffron-100 text-saffron-700">
                  <AlertTriangle className="h-5 w-5" />
                </span>
                <div>
                  <p className="eyebrow !text-saffron-700">Warnings</p>
                  <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">What still needs attention</h2>
                </div>
              </div>
              <ul className="mt-4 space-y-2.5">
                {route.warnings.map((warning, index) => (
                  <li key={`${warning.code}-${index}`} className="flex items-start gap-3 rounded-2xl border border-saffron-200/70 bg-saffron-100/50 px-4 py-3">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-saffron-600" />
                    <div>
                      <p className="text-[13px] leading-relaxed text-ink-800">{warning.text}</p>
                      <div className="mt-1.5 flex flex-wrap gap-1.5">
                        {(warning.source_ids ?? []).map((id) => <SourceChip key={id} sourceId={id} />)}
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {route.missing_facts.length > 0 && (
            <section className="card p-5 sm:p-6">
              <div className="flex items-start gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-sky-50 text-sky-700">
                  <Info className="h-5 w-5" />
                </span>
                <div>
                  <p className="eyebrow !text-sky-700">Missing core facts</p>
                  <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">Answer these before the route can settle</h2>
                </div>
              </div>
              <ul className="mt-4 space-y-2.5">
                {route.missing_facts.map((fact) => (
                  <li key={fact.code} className="rounded-2xl border border-sky-100 bg-sky-50/60 px-4 py-3 text-[13.5px] leading-relaxed text-ink-800">
                    {fact.question}
                  </li>
                ))}
              </ul>
              <div className="mt-4">
                <Link to="/profile" className="btn-teal !py-2.5 text-sm">
                  Answer in business profile <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </section>
          )}

          {route.next_actions.length > 0 && (
            <section className="card p-5 sm:p-6">
              <p className="eyebrow">Next actions</p>
              <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">What to do next</h2>
              <ol className="mt-4 space-y-2.5">
                {route.next_actions.map((action, index) => (
                  <li key={index} className="flex items-start gap-3 text-[13.5px] leading-relaxed text-ink-700">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-ink-950 font-display text-[11px] font-semibold text-sand-50">
                      {index + 1}
                    </span>
                    {action}
                  </li>
                ))}
              </ol>
            </section>
          )}

          {routeRequiredFields.length > 0 && (
            <section className="card p-5 sm:p-6">
              <p className="eyebrow">What the route requires</p>
              <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">Fields this journey collects</h2>
              <p className="mt-2 text-[12.5px] leading-relaxed text-ink-500">
                The MSEDCL EVCS form groups its fields by applicant, connection, site, station and declaration. RAASTA validates all of
                them and keeps missing values as missing.
              </p>
              <div className="mt-4 grid gap-2 sm:grid-cols-2">
                {routeRequiredFields.map((field) => {
                  const present = detail.application_data?.[field.key];
                  const filled = field.key === "declaration_accepted" ? Boolean(present) : field.type === "charger_table" ? Boolean(present && (present as unknown[]).length) : field.type === "multiselect" ? Boolean(present && (present as unknown[]).length) : present !== null && present !== undefined && present !== "";
                  return (
                    <div key={field.key} className="flex items-start justify-between gap-2 rounded-xl border border-ink-100 bg-sand-50/70 px-3 py-2">
                      <span className="text-[12px] leading-snug text-ink-700">
                        {field.label.replace(" *", "")}
                        {field.technical_confirmation && <span className="ml-1.5 rounded bg-saffron-100 px-1.5 py-0.5 text-[9px] font-bold uppercase text-saffron-700">technical</span>}
                      </span>
                      <span className={`shrink-0 text-[10px] font-bold uppercase tracking-wide ${filled ? "text-teal-700" : field.required ? "text-saffron-700" : "text-ink-400"}`}>
                        {filled ? "Filled" : field.required ? "Missing" : "Optional"}
                      </span>
                    </div>
                  );
                })}
              </div>
              <p className="mt-3 text-[11.5px] leading-relaxed text-ink-500">
                Every field maps to its source ID. For example, the live form is the source for fields, the declaration and the OTP
                handoff.
              </p>
            </section>
          )}
        </div>

        <aside className="min-w-0 space-y-5">
          {route.de_licensed_distinction && (
            <section className="rounded-[2rem] bg-ink-950 p-5 text-sand-50 sm:p-6">
              <div className="flex items-center justify-between gap-2">
                <p className="text-[10.5px] font-bold uppercase tracking-[0.16em] text-teal-300">The regulatory distinction</p>
                <Gavel className="h-4 w-4 text-saffron-300" />
              </div>
              <h2 className="mt-2 font-display text-2xl font-semibold leading-tight">De-licensed does not mean “no requirements”.</h2>
              {!route.de_licensed_distinction.verified && (
                <p className="mt-3 rounded-xl border border-saffron-400/30 bg-saffron-400/10 px-3 py-2 text-[12px] font-semibold text-saffron-200">
                  Needs official confirmation: the Ministry of Power 2024 source is unavailable.
                </p>
              )}
              <p className="mt-3 text-[13px] leading-relaxed text-ink-200">{route.de_licensed_distinction.statement}</p>
              <p className="mt-2.5 rounded-xl border border-white/10 bg-white/[0.05] px-3 py-2.5 text-[12px] leading-relaxed text-sand-50">
                {route.de_licensed_distinction.caveat}
              </p>
              <ol className="mt-4 space-y-2">
                {route.de_licensed_distinction.separate_steps.map((step, index) => (
                  <li key={index} className="flex gap-2.5 text-[12px] leading-relaxed text-ink-200">
                    <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-teal-500/20 font-display text-[10px] font-semibold text-teal-200">
                      {index + 1}
                    </span>
                    {step}
                  </li>
                ))}
              </ol>
              <div className="mt-4 flex flex-wrap gap-1.5">
                {route.de_licensed_distinction.source_ids.map((id) => (
                  <span key={id} className="rounded-md border border-white/10 bg-white/[0.05] px-1.5 py-0.5 font-mono text-[10px] text-ink-300">{id}</span>
                ))}
              </div>
            </section>
          )}

          {route.tariff_category_note && (
            <section className="card p-5">
              <div className="flex items-center justify-between gap-2">
                <p className="eyebrow">Tariff category note</p>
                <span className={`chip border ${route.tariff_category_note.verified ? "border-teal-200 bg-teal-50 text-teal-700" : "border-saffron-200 bg-saffron-100 text-saffron-700"}`}>
                  {route.tariff_category_note.verified ? "Source available" : "Needs official confirmation"}
                </span>
              </div>
              <p className="mt-2.5 text-[13px] leading-relaxed text-ink-700">{route.tariff_category_note.statement}</p>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {route.tariff_category_note.source_ids.map((id) => <SourceChip key={id} sourceId={id} />)}
              </div>
            </section>
          )}

          <section className="card p-5">
            <p className="eyebrow">Route facts snapshot</p>
            <h2 className="mt-1 font-display text-xl font-semibold text-ink-950">What the engine evaluated</h2>
            <dl className="mt-3 divide-y divide-ink-100">
              {FACT_ROWS.map((row) => (
                <div key={row.key} className="flex items-start justify-between gap-3 py-2 text-[12px]">
                  <dt className="text-ink-600">{row.label}</dt>
                  <dd className={`text-right font-semibold ${displayFact(facts[row.key]) === "TO_BE_CONFIRMED" ? "font-mono text-[10.5px] text-saffron-700" : "text-ink-900"}`}>
                    {displayFact(facts[row.key])}
                  </dd>
                </div>
              ))}
            </dl>
            <Link to="/profile" className="btn-secondary mt-4 w-full !py-2 text-xs">
              Update facts in profile <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </section>

          {route.official_sources && route.official_sources.length > 0 && (
            <section className="card p-5">
              <p className="eyebrow">Official sources for this route</p>
              <ul className="mt-3 space-y-3">
                {route.official_sources.map((source) => (
                  <li key={source.id} className="rounded-2xl border border-ink-100 bg-sand-50/70 px-3.5 py-3">
                    <SourceChip sourceId={source.id} />
                    <p className="mt-1.5 text-[12.5px] font-semibold leading-snug text-ink-800">{source.title}</p>
                    {source.url && (
                      <div className="mt-1 text-[11.5px]">
                        <SourceLink href={source.url}>Open official document</SourceLink>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
              <Link to="/sources" className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-teal-700 hover:text-teal-600">
                Full source register <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </section>
          )}

          <section className="rounded-3xl border border-ink-200/70 bg-white p-5">
            <p className="flex items-center gap-2 text-xs font-semibold text-ink-800">
              <Sparkles className="h-4 w-4 text-saffron-500" /> Route is not approval
            </p>
            <p className="mt-2 text-[12px] leading-relaxed text-ink-500">
              An EVCS route indication is not an eligibility certificate, approval or guarantee of connection. Only MSEDCL can approve or
              reject after its official process.
            </p>
            <div className="mt-3">
              <NotApprovalNote />
            </div>
          </section>
        </aside>
      </div>
    </>
  );
}
