import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Building2,
  Check,
  CheckCircle2,
  FileSignature,
  Info,
  Loader2,
  MapPin,
  PlugZap,
  Save,
  ShieldCheck,
  Sparkles,
  User,
  Wand2,
  Zap,
} from "lucide-react";
import { ChargerEditor, fromChargerDraftRows, toChargerDraftRows, type ChargerDraftRow } from "../components/ChargerEditor";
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
import type { BusinessDetail, FieldSpec } from "../types";

type TabId = "applicant" | "connection" | "site" | "station" | "declaration";
type FormState = Record<string, any>;

const TABS: { id: TabId; label: string; icon: typeof User; hint: string }[] = [
  { id: "applicant", label: "Applicant", icon: User, hint: "Name, email, mobile, ID" },
  { id: "connection", label: "Connection", icon: PlugZap, hint: "Category, load, demand" },
  { id: "site", label: "Site & occupancy", icon: MapPin, hint: "Address and jurisdiction" },
  { id: "station", label: "Station & chargers", icon: Zap, hint: "Timings, chargers, vehicles" },
  { id: "declaration", label: "Declaration", icon: FileSignature, hint: "Personal acceptance" },
];

const ROUTE_BOOLEAN_KEYS = new Set([
  "is_establishing_ev_station",
  "has_existing_electricity_connection",
  "new_dedicated_connection_required",
  "jurisdiction_confirmed",
  "advance_booking_available",
  "multiparty_secondary_consumers",
]);

const ROUTE_NUMBER_KEYS = new Set([
  "proposed_charger_count",
  "requested_load",
  "contract_demand",
  "operation_timings_hours",
  "operation_timings_minutes",
]);

const SITE_EXTRA_KEYS = ["state", "jurisdiction_confirmed", "jurisdiction_notes", "occupancy_type", "occupancy_notes"];
const ROUTE_FACT_KEYS = [
  "is_establishing_ev_station",
  "station_facility_type",
  "has_existing_electricity_connection",
  "new_dedicated_connection_required",
  "existing_connection_notes",
  "proposed_charger_count",
  "charger_configuration_note",
];
const BUSINESS_BASE_KEYS = ["name", "business_type", "entity_type", "description"];

const FACILITY_OPTIONS: { value: string; label: string }[] = [
  { value: "public", label: "Public charging station" },
  { value: "semi_public", label: "Semi-public charging station" },
  { value: "private", label: "Private charging station" },
  { value: "captive", label: "Captive charging facility" },
];

const OCCUPANCY_OPTIONS: { value: string; label: string }[] = [
  { value: "owned", label: "Owned" },
  { value: "leased", label: "Leased" },
  { value: "licensed", label: "Licensed premises" },
  { value: "unclear", label: "Unclear / needs review" },
];

function buildInitialForm(detail: BusinessDetail): FormState {
  const data = detail.application_data ?? {};
  const business = detail.business;
  const site = (detail.site ?? {}) as Record<string, any>;
  return {
    ...data,
    name: business.name ?? "",
    business_type: business.business_type ?? "",
    entity_type: business.entity_type ?? "",
    description: business.description ?? "",
    is_establishing_ev_station: business.is_establishing_ev_station ?? null,
    station_facility_type: business.station_facility_type ?? null,
    has_existing_electricity_connection: business.has_existing_electricity_connection ?? null,
    new_dedicated_connection_required: business.new_dedicated_connection_required ?? null,
    existing_connection_notes: business.existing_connection_notes ?? "",
    proposed_charger_count: business.proposed_charger_count ?? "",
    charger_configuration_note: business.charger_configuration_note ?? "",
    state: site.state ?? "",
    jurisdiction_confirmed: site.jurisdiction_confirmed ?? null,
    jurisdiction_notes: site.jurisdiction_notes ?? "",
    occupancy_type: site.occupancy_type ?? "",
    occupancy_notes: site.occupancy_notes ?? "",
    chargers: toChargerDraftRows(detail.chargers),
    vehicle_types: Array.isArray(data.vehicle_types) ? data.vehicle_types : [],
  };
}

function syntheticDemoForm(base: FormState): FormState {
  return {
    ...base,
    name: "VoltForge ChargePoint Pvt. Ltd.",
    business_type: "Public EV charging station operator (MSME)",
    entity_type: "Private Limited Company",
    description:
      "Synthetic demonstration business. VoltForge ChargePoint Pvt. Ltd. plans to establish a public EV charging station on a leased commercial plot in Pune, Maharashtra, with four charging points using a combination of CCS DC fast charging and Type-2 AC charging.",
    salutation: "M/S",
    first_name: "Synthetic",
    middle_name: "",
    last_name: "Applicant",
    consumer_full_name: "VoltForge ChargePoint Pvt. Ltd.",
    email: "demo@example.invalid",
    mobile: "9000000001",
    phone: "",
    application_date: "2026-12-24",
    aadhaar_number: "",
    gst_number: "",
    consumer_category: "1-LT-SUPPLY",
    supply_type: "THREE-THREE PHASE",
    requested_load: "60",
    load_unit: "KW",
    contract_demand: "75",
    contract_demand_unit: "KVA",
    nearest_consumer_number: "SYNTHETIC-NEAREST-0001",
    plot_flat_survey_house_building: "Plot No. TEST-01 (Synthetic)",
    society_name: "Not applicable",
    street_landmark: "Synthetic Test Road",
    district: "Pune",
    taluka: "Pune City",
    village: "Synthetic Ward",
    pincode: "411001",
    highway_milestone: "Not applicable",
    ownership_details: "Public Charging Station",
    state: "Maharashtra",
    occupancy_type: "leased",
    occupancy_notes: "Synthetic scenario: leased commercial plot. No exact address or real lease data is used.",
    jurisdiction_confirmed: true,
    jurisdiction_notes:
      "Synthetic demo assumption only: the fictional site is inside MSEDCL's licensed area. In a real case, confirm from a recent bill or the nearest MSEDCL office.",
    operation_timings_hours: "24",
    operation_timings_minutes: "0",
    mode_of_payment: "UPI",
    advance_booking_available: true,
    manned_unmanned: "Manual + Automatic",
    vehicle_types: ["2-Wheeler", "4-Wheeler"],
    multiparty_secondary_consumers: false,
    multiparty_group: "",
    primary_consumer_number: "",
    payment_option: "Only Processing Fees",
    chargers: [
      { charger_type: "Combined Charging System CCS", quantity: "2", other_description: "" },
      { charger_type: "Type-2 AC", quantity: "2", other_description: "" },
    ],
    is_establishing_ev_station: true,
    station_facility_type: "public",
    has_existing_electricity_connection: false,
    new_dedicated_connection_required: true,
    existing_connection_notes: "Synthetic scenario: no dedicated EV charging connection exists. Site connection status must be confirmed in a real case.",
    proposed_charger_count: "4",
    charger_configuration_note: "Synthetic scenario: four charging points combining CCS and Type-2 AC. The per-type split is entered here for the demo.",
  };
}

function BooleanControl({
  value,
  onChange,
  yesLabel = "Yes",
  noLabel = "No",
  unknownLabel = "Not sure",
  disabled,
}: {
  value: boolean | null | undefined;
  onChange: (next: boolean | null) => void;
  yesLabel?: string;
  noLabel?: string;
  unknownLabel?: string;
  disabled?: boolean;
}) {
  const options: { val: boolean | null; label: string }[] = [
    { val: true, label: yesLabel },
    { val: false, label: noLabel },
    { val: null, label: unknownLabel },
  ];
  const activeIndex = options.findIndex((option) => option.val === (value ?? null));
  return (
    <div className="inline-flex flex-wrap rounded-xl border border-ink-200 bg-ink-50/70 p-1" role="group">
      {options.map((option, index) => {
        const active = index === activeIndex;
        return (
          <button
            key={option.label}
            type="button"
            disabled={disabled}
            onClick={() => onChange(option.val)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              active
                ? option.val === true
                  ? "bg-teal-600 text-white shadow-sm"
                  : option.val === false
                    ? "bg-ink-800 text-white shadow-sm"
                    : "bg-saffron-500 text-white shadow-sm"
                : "text-ink-600 hover:bg-white"
            } disabled:opacity-50`}
            aria-pressed={active}
          >
            {option.label}
          </button>
        );
      })}
    </div>
  );
}

function FieldInput({
  field,
  value,
  onChange,
  disabled,
}: {
  field: FieldSpec;
  value: any;
  onChange: (next: any) => void;
  disabled?: boolean;
}) {
  const id = `field-${field.key}`;
  const isMulti = field.type === "multiselect";
  const selected: string[] = Array.isArray(value) ? value : [];

  if (field.type === "boolean") {
    return (
      <div>
        <label className="label" htmlFor={id}>
          {field.label.replace(" *", "")}
          {field.required && <span className="text-rose-500">*</span>}
        </label>
        <BooleanControl value={value} onChange={onChange} disabled={disabled} />
        <FieldMeta field={field} />
      </div>
    );
  }

  if (field.type === "multiselect") {
    return (
      <div className="sm:col-span-2">
        <label className="label">
          {field.label.replace(" *", "")} {field.required && <span className="text-rose-500">*</span>}
        </label>
        <div className="flex flex-wrap gap-2">
          {field.options.map((option) => {
            const active = selected.includes(option);
            return (
              <button
                key={option}
                type="button"
                disabled={disabled}
                aria-pressed={active}
                onClick={() => onChange(active ? selected.filter((item) => item !== option) : [...selected, option])}
                className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
                  active
                    ? "border-teal-500 bg-teal-50 text-teal-700"
                    : "border-ink-200 bg-white text-ink-600 hover:border-ink-300 hover:bg-ink-50"
                } disabled:opacity-50`}
              >
                {active && <Check className="h-3 w-3" />}
                {option}
              </button>
            );
          })}
        </div>
        <FieldMeta field={field} />
      </div>
    );
  }

  if (field.type === "charger_table") {
    const rows: ChargerDraftRow[] = Array.isArray(value) ? value : [];
    return (
      <div className="sm:col-span-2">
        <label className="label">
          {field.label.replace(" *", "")} {field.required && <span className="text-rose-500">*</span>}
        </label>
        <ChargerEditor rows={rows} options={field.options} onChange={onChange} disabled={disabled} />
        <FieldMeta field={field} />
      </div>
    );
  }

  if (field.type === "select") {
    const knownValues = new Set(field.options);
    const current = value === null || value === undefined ? "" : String(value);
    const orphan = current && !knownValues.has(current);
    return (
      <div>
        <label className="label" htmlFor={id}>
          {field.label.replace(" *", "")} {field.required && <span className="text-rose-500">*</span>}
        </label>
        <select id={id} className="input" value={current} disabled={disabled} onChange={(event) => onChange(event.target.value || null)}>
          <option value="">TO_BE_CONFIRMED — choose…</option>
          {orphan && <option value={current}>{current} (current value)</option>}
          {field.options.map((option) => (
            <option key={option} value={option}>{option}</option>
          ))}
        </select>
        <FieldMeta field={field} />
      </div>
    );
  }

  const isNumber = field.type === "number";
  const current = value === null || value === undefined ? "" : String(value);
  return (
    <div className={field.key === "consumer_full_name" || field.key === "email" ? "sm:col-span-2" : ""}>
      <label className="label" htmlFor={id}>
        {field.label.replace(" *", "")} {field.required && <span className="text-rose-500">*</span>}
        {field.technical_confirmation && (
          <span className="chip border border-saffron-200 bg-saffron-100 !px-2 !py-0.5 !text-[9.5px] text-saffron-700">technical</span>
        )}
      </label>
      <input
        id={id}
        className="input"
        type={field.type === "date" ? "date" : isNumber ? "number" : field.type === "email" ? "email" : field.type === "tel" ? "tel" : "text"}
        inputMode={isNumber ? "decimal" : undefined}
        step={isNumber ? "any" : undefined}
        min={isNumber ? 0 : undefined}
        maxLength={field.max_length ?? undefined}
        value={current}
        placeholder={field.key === "aadhaar_number" ? "Leave blank in the demo — optional" : "TO_BE_CONFIRMED"}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
      />
      <FieldMeta field={field} />
    </div>
  );
}

function FieldMeta({ field }: { field: FieldSpec }) {
  return (
    <div className="mt-1.5 flex flex-col gap-1">
      {field.help && (
        <p className="flex items-start gap-1.5 text-[11.5px] leading-snug text-ink-500">
          <Info className="mt-0.5 h-3 w-3 shrink-0 text-ink-400" />
          <span>{field.help}</span>
        </p>
      )}
      <div className="flex items-center gap-2">
        <SourceChip sourceId={field.source_id} />
      </div>
    </div>
  );
}

export function ProfilePage() {
  const { detail, requirements, saveProfile, acceptDeclaration, notify, refreshDetail, refreshAll } = useApp();
  const [form, setForm] = useState<FormState>(() => (detail ? buildInitialForm(detail) : {}));
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [activeTab, setActiveTab] = useState<TabId>("applicant");
  const [accepting, setAccepting] = useState(false);
  const [declPlace, setDeclPlace] = useState("");
  const [declChecked, setDeclChecked] = useState(false);

  useEffect(() => {
    if (detail && !dirty) setForm(buildInitialForm(detail));
  }, [detail, dirty]);

  useEffect(() => {
    if (detail) setDeclPlace(detail.declaration.place ?? "");
  }, [detail?.business.id, detail?.declaration.place]);

  useEffect(() => {
    setDeclChecked(false);
  }, [detail?.declaration.accepted]);

  const fieldSpecs = useMemo(
    () => (requirements?.fields ?? []).filter((field) => field.section !== "declaration" && field.key !== "declaration_accepted"),
    [requirements],
  );
  const fieldBySection = useMemo(() => {
    const map: Record<string, FieldSpec[]> = { applicant: [], connection: [], site: [], station: [] };
    for (const field of fieldSpecs) {
      if (map[field.section]) map[field.section].push(field);
    }
    return map;
  }, [fieldSpecs]);

  const updateField = (key: string, value: any) => {
    setDirty(true);
    setForm((previous) => {
      const next = { ...previous, [key]: value };
      if (key === "multiparty_secondary_consumers" && value !== true) {
        next.multiparty_group = "";
        next.primary_consumer_number = "";
      }
      if (key === "chargers") {
        const rows: ChargerDraftRow[] = Array.isArray(value) ? value : [];
        const total = rows.reduce((sum, row) => sum + (Number(row.quantity) > 0 ? Number(row.quantity) : 0), 0);
        if (total > 0) next.proposed_charger_count = String(total);
      }
      return next;
    });
  };

  const isApplicable = (field: FieldSpec) => {
    if (!field.conditional_on) return true;
    return form[field.conditional_on.field] === field.conditional_on.equals;
  };

  const buildPayload = (): Record<string, unknown> => {
    const name = String(form.name ?? "").trim();
    if (!name) throw new Error("Business name cannot be empty.");
    const payload: Record<string, unknown> = {};
    const keys = new Set([
      ...BUSINESS_BASE_KEYS,
      ...ROUTE_FACT_KEYS,
      ...SITE_EXTRA_KEYS,
      ...fieldSpecs.map((field) => field.key),
    ]);

    for (const key of keys) {
      if (key === "chargers") continue;
      const raw = form[key];
      if (raw === null || raw === undefined) {
        payload[key] = null;
      } else if (ROUTE_BOOLEAN_KEYS.has(key)) {
        payload[key] = typeof raw === "boolean" ? raw : null;
      } else if (ROUTE_NUMBER_KEYS.has(key)) {
        const text = String(raw).trim();
        if (!text) payload[key] = null;
        else {
          const num = Number(text);
          payload[key] = Number.isFinite(num) ? num : null;
        }
      } else if (Array.isArray(raw)) {
        payload[key] = raw.length ? raw : null;
      } else if (typeof raw === "string") {
        const trimmed = raw.trim();
        payload[key] = trimmed === "" ? null : trimmed;
      } else {
        payload[key] = raw;
      }
    }
    // Conditional multiparty fields are cleared unless the answer is Yes.
    if (form.multiparty_secondary_consumers !== true) {
      payload.multiparty_group = null;
      payload.primary_consumer_number = null;
    }
    // Chargers
    const rows: ChargerDraftRow[] = Array.isArray(form.chargers) ? form.chargers : [];
    const nonEmptyRows = rows.filter((row) => row.charger_type || row.quantity);
    for (const row of nonEmptyRows) {
      if (!row.charger_type) throw new Error("Each charger row needs a charger type.");
      const qty = Number(row.quantity);
      if (!row.quantity || !Number.isFinite(qty) || qty <= 0 || !Number.isInteger(qty)) {
        throw new Error("Each charger row needs a whole-number quantity greater than zero.");
      }
      if (row.charger_type === "Other type Charger" && !row.other_description.trim()) {
        throw new Error("Describe the 'Other type Charger' when that option is selected.");
      }
    }
    payload.chargers = fromChargerDraftRows(nonEmptyRows);
    return payload;
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const payload = buildPayload();
      const updated = await saveProfile(payload);
      setForm(buildInitialForm(updated));
      setDirty(false);
      notify("Business profile saved. The route and validation were re-evaluated.", "success");
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setSaving(false);
    }
  };

  const handleFillSynthetic = () => {
    setForm((previous) => syntheticDemoForm({ ...previous, ...syntheticDemoForm(buildInitialForm(detail!)) }));
    setDirty(true);
    notify("Synthetic demo values loaded into the form. Review them and press Save changes. The declaration still needs your own acceptance.", "info");
  };

  const handleAccept = async () => {
    if (!declChecked) {
      notify("Tick the box to confirm that you personally read and accept the declaration.", "info");
      return;
    }
    if (!declPlace.trim()) {
      notify("Enter the place recorded against the declaration.", "info");
      return;
    }
    setAccepting(true);
    try {
      await acceptDeclaration(true, declPlace.trim());
      notify("Declaration accepted by you. This is not an approval of the application.", "success");
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setAccepting(false);
    }
  };

  const handleWithdraw = async () => {
    setAccepting(true);
    try {
      await acceptDeclaration(false, null);
      setDeclChecked(false);
      notify("Declaration acceptance withdrawn.", "info");
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setAccepting(false);
    }
  };

  if (!detail) return null;

  const missingBySection = (section: string) =>
    detail.missing_fields.filter((item) => item.section === section && item.required).length;
  const progress = detail.application_progress;
  const isSynthetic = detail.business.is_synthetic;

  return (
    <>
      <PageHeader
        eyebrow="Business profile"
        title="Your business, site and connection details."
        description={
          <>
            The form mirrors the live MSEDCL EVCS application. Unknown values stay empty and are shown as{" "}
            <span className="font-mono text-xs font-semibold text-saffron-700">TO_BE_CONFIRMED</span>. RAASTA re-evaluates the route
            every time you save.
          </>
        }
        actions={
          <>
            {isSynthetic && <SyntheticBadge />}
            {dirty && (
              <span className="chip border border-saffron-200 bg-saffron-100 text-saffron-700">
                <AlertTriangle className="h-3 w-3" /> Unsaved changes
              </span>
            )}
            {!dirty && detail.business.updated_at && (
              <span className="hidden items-center gap-1 text-[11px] text-ink-500 lg:inline-flex">
                <CheckCircle2 className="h-3.5 w-3.5 text-teal-600" /> Saved
              </span>
            )}
            {isSynthetic && (
              <button type="button" onClick={handleFillSynthetic} className="btn-secondary" disabled={saving}>
                <Wand2 className="h-4 w-4" /> Fill synthetic demo values
              </button>
            )}
            <button type="button" onClick={() => void handleSave()} disabled={saving || !dirty} className="btn-teal">
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
              Save changes
            </button>
          </>
        }
      />

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_280px]">
        <div className="min-w-0 space-y-6">
          {/* Route context */}
          <section className="card overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-ink-100 bg-ink-950 px-5 py-3.5 text-sand-50 sm:px-6">
              <div className="flex items-center gap-2.5">
                <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-teal-500 text-ink-950">
                  <Building2 className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-teal-300">Route context</p>
                  <p className="text-[12px] text-ink-200">Core facts that decide whether this new-connection journey fits.</p>
                </div>
              </div>
              <Link to="/route" className="rounded-full border border-white/15 px-3 py-1.5 text-[11px] font-semibold text-ink-100 transition hover:bg-white/10">
                View route decision →
              </Link>
            </div>
            <div className="grid gap-4 p-5 sm:grid-cols-2 sm:p-6">
              <div>
                <label className="label" htmlFor="business-name">Business name <span className="text-rose-500">*</span></label>
                <input
                  id="business-name"
                  className="input"
                  value={form.name ?? ""}
                  onChange={(event) => updateField("name", event.target.value)}
                  placeholder="Registered or trading name"
                />
              </div>
              <div>
                <label className="label" htmlFor="business-type">Business type</label>
                <input
                  id="business-type"
                  className="input"
                  value={form.business_type ?? ""}
                  onChange={(event) => updateField("business_type", event.target.value)}
                  placeholder="e.g. Public EV charging station operator (MSME)"
                />
              </div>
              <div>
                <label className="label">Setting up an EV charging station?</label>
                <BooleanControl value={form.is_establishing_ev_station} onChange={(next) => updateField("is_establishing_ev_station", next)} />
              </div>
              <div>
                <label className="label" htmlFor="facility-type">Facility type</label>
                <select
                  id="facility-type"
                  className="input"
                  value={form.station_facility_type ?? ""}
                  onChange={(event) => updateField("station_facility_type", event.target.value || null)}
                >
                  <option value="">TO_BE_CONFIRMED — choose…</option>
                  {FACILITY_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
                <p className="mt-1.5 text-[11.5px] leading-snug text-ink-500">Private or captive facilities are flagged for human review because this journey is scoped to public/semi-public stations.</p>
              </div>
              <div>
                <label className="label">Already have an electricity connection at the site?</label>
                <BooleanControl
                  value={form.has_existing_electricity_connection}
                  onChange={(next) => updateField("has_existing_electricity_connection", next)}
                />
              </div>
              <div>
                <label className="label">Is a new dedicated connection required?</label>
                <BooleanControl
                  value={form.new_dedicated_connection_required}
                  onChange={(next) => updateField("new_dedicated_connection_required", next)}
                  yesLabel="Yes, new connection"
                  noLabel="No, load change"
                />
                <p className="mt-1.5 text-[11.5px] leading-snug text-ink-500">If you only need more load or want to add chargers to an existing connection, RAASTA flags it for human review instead of treating it as this new-connection journey.</p>
              </div>
              <div>
                <label className="label" htmlFor="proposed-count">Proposed charger count (overview)</label>
                <input
                  id="proposed-count"
                  type="number"
                  min={0}
                  step={1}
                  className="input"
                  value={form.proposed_charger_count ?? ""}
                  onChange={(event) => updateField("proposed_charger_count", event.target.value)}
                  placeholder="TO_BE_CONFIRMED"
                />
              </div>
              <div>
                <label className="label" htmlFor="existing-notes">Existing connection notes</label>
                <input
                  id="existing-notes"
                  className="input"
                  value={form.existing_connection_notes ?? ""}
                  onChange={(event) => updateField("existing_connection_notes", event.target.value)}
                  placeholder="Optional context for human review"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="label" htmlFor="charger-note">Charger configuration note</label>
                <input
                  id="charger-note"
                  className="input"
                  value={form.charger_configuration_note ?? ""}
                  onChange={(event) => updateField("charger_configuration_note", event.target.value)}
                  placeholder="Optional note — enter per-type quantities in the Station tab"
                />
              </div>
            </div>
          </section>

          {/* Section tabs */}
          <div className="no-print flex gap-2 overflow-x-auto pb-1 scroll-thin" role="tablist" aria-label="Profile sections">
            {TABS.map((tab) => {
              const Icon = tab.icon;
              const missing = missingBySection(tab.id);
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => setActiveTab(tab.id)}
                  className={`inline-flex shrink-0 items-center gap-2 rounded-2xl border px-4 py-2.5 text-left transition ${
                    active
                      ? "border-ink-950 bg-ink-950 text-sand-50 shadow-lg shadow-ink-950/15"
                      : "border-ink-200 bg-white text-ink-700 hover:border-ink-300 hover:bg-ink-50"
                  }`}
                >
                  <Icon className={`h-4 w-4 ${active ? "text-teal-300" : "text-ink-500"}`} />
                  <span>
                    <span className="block text-[13px] font-semibold">{tab.label}</span>
                    <span className={`block text-[10px] ${active ? "text-ink-300" : "text-ink-500"}`}>
                      {tab.id === "declaration"
                        ? detail.declaration.accepted
                          ? "Accepted by you"
                          : "Not accepted"
                        : missing > 0
                          ? `${missing} missing`
                          : "Complete"}
                    </span>
                  </span>
                  {tab.id !== "declaration" && missing > 0 && (
                    <span className={`ml-1 flex h-5 min-w-5 items-center justify-center rounded-full px-1.5 text-[10px] font-bold ${active ? "bg-saffron-400 text-ink-950" : "bg-saffron-100 text-saffron-700"}`}>
                      {missing}
                    </span>
                  )}
                </button>
              );
            })}
          </div>

          <section className="card p-5 sm:p-6" role="tabpanel">
            {activeTab !== "declaration" && (
              <>
                <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="font-display text-2xl font-semibold text-ink-950">{TABS.find((tab) => tab.id === activeTab)?.label}</h2>
                    <p className="mt-1 text-[12.5px] text-ink-500">{TABS.find((tab) => tab.id === activeTab)?.hint}</p>
                  </div>
                  <span className="chip border border-ink-200 bg-ink-50 text-ink-600">
                    <ShieldCheck className="h-3 w-3 text-teal-600" /> Official MSEDCL form fields
                  </span>
                </div>

                {activeTab === "site" && (
                  <div className="mb-6 rounded-2xl border border-teal-200 bg-teal-50/60 p-4">
                    <p className="eyebrow">Jurisdiction &amp; occupancy facts</p>
                    <p className="mt-1 text-[12px] leading-relaxed text-ink-600">
                      RAASTA never assumes MSEDCL jurisdiction from the city name. Confirm the exact site from a recent electricity bill
                      or the nearest MSEDCL office. A city name alone is not treated as proof.
                    </p>
                    <div className="mt-4 grid gap-4 sm:grid-cols-2">
                      <div>
                        <label className="label" htmlFor="site-state">State <span className="text-rose-500">*</span></label>
                        <input
                          id="site-state"
                          className="input"
                          value={form.state ?? ""}
                          onChange={(event) => updateField("state", event.target.value)}
                          placeholder="TO_BE_CONFIRMED — e.g. Maharashtra"
                        />
                        <p className="mt-1.5 text-[11.5px] text-ink-500">Sites outside Maharashtra are not claimed as eligible for MSEDCL.</p>
                      </div>
                      <div>
                        <label className="label">Is the exact site within MSEDCL’s licensed distribution area?</label>
                        <BooleanControl
                          value={form.jurisdiction_confirmed}
                          onChange={(next) => updateField("jurisdiction_confirmed", next)}
                          yesLabel="Yes, confirmed"
                          noLabel="No"
                        />
                        <p className="mt-1.5 text-[11.5px] text-ink-500">This is your confirmation, not a verification by RAASTA.</p>
                      </div>
                      <div>
                        <label className="label" htmlFor="occupancy-type">Site occupancy type <span className="text-rose-500">*</span></label>
                        <select
                          id="occupancy-type"
                          className="input"
                          value={form.occupancy_type ?? ""}
                          onChange={(event) => updateField("occupancy_type", event.target.value || null)}
                        >
                          <option value="">TO_BE_CONFIRMED — choose…</option>
                          {OCCUPANCY_OPTIONS.map((option) => (
                            <option key={option.value} value={option.value}>{option.label}</option>
                          ))}
                        </select>
                        <p className="mt-1.5 text-[11.5px] text-ink-500">Unclear occupancy is flagged for human review. A lease is one accepted occupancy-proof example, not a legal-validity certificate.</p>
                      </div>
                      <div>
                        <label className="label" htmlFor="jurisdiction-notes">Jurisdiction notes</label>
                        <input
                          id="jurisdiction-notes"
                          className="input"
                          value={form.jurisdiction_notes ?? ""}
                          onChange={(event) => updateField("jurisdiction_notes", event.target.value)}
                          placeholder="How was jurisdiction confirmed?"
                        />
                      </div>
                      <div className="sm:col-span-2">
                        <label className="label" htmlFor="occupancy-notes">Occupancy notes</label>
                        <input
                          id="occupancy-notes"
                          className="input"
                          value={form.occupancy_notes ?? ""}
                          onChange={(event) => updateField("occupancy_notes", event.target.value)}
                          placeholder="Lease, ownership or site context for a human reviewer"
                        />
                      </div>
                    </div>
                  </div>
                )}

                <div className="grid gap-x-5 gap-y-5 sm:grid-cols-2">
                  {fieldBySection[activeTab]
                    .filter(isApplicable)
                    .map((field) => (
                      <FieldInput
                        key={field.key}
                        field={field}
                        value={form[field.key]}
                        onChange={(next) => updateField(field.key, next)}
                        disabled={saving}
                      />
                    ))}
                </div>

                {activeTab === "connection" && (
                  <Callout tone="warn" className="mt-5" title="RAASTA does not calculate or guess electrical values">
                    Requested load and contract demand must come from a qualified electrical professional’s written calculation. Charger
                    counts are never converted into load. Consumer category, supply type and tariff are not chosen for you.
                  </Callout>
                )}
                {activeTab === "station" && (
                  <Callout tone="info" className="mt-5" title="Per-type charger split is required, never guessed">
                    The MSEDCL form asks for charger type and number of chargers. In the VoltForge demo, four charging points combine CCS
                    and Type-2 AC, but the per-type split stays <span className="font-mono">TO_BE_CONFIRMED</span> until you enter it.
                  </Callout>
                )}

                <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-ink-100 pt-5">
                  <p className="text-[11.5px] text-ink-500">
                    {dirty ? "You have unsaved changes." : "All saved changes are already included in the backend rules."}
                  </p>
                  <button type="button" onClick={() => void handleSave()} disabled={saving || !dirty} className="btn-teal">
                    {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
                    Save changes
                  </button>
                </div>
              </>
            )}

            {activeTab === "declaration" && (
              <div>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="font-display text-2xl font-semibold text-ink-950">Official MSEDCL declaration</h2>
                    <p className="mt-1 text-[12.5px] text-ink-500">Shown in plain form from the live MSEDCL EVCS application. Read it yourself.</p>
                  </div>
                  {detail.declaration.accepted ? (
                    <span className="chip border border-teal-200 bg-teal-50 text-teal-700">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Accepted by you
                    </span>
                  ) : (
                    <span className="chip border border-saffron-200 bg-saffron-100 text-saffron-700">
                      <AlertTriangle className="h-3.5 w-3.5" /> Not accepted
                    </span>
                  )}
                </div>

                <div className="mt-5 rounded-2xl border border-ink-200 bg-sand-50 p-5">
                  <ol className="space-y-3.5">
                    {detail.declaration.paragraphs.map((paragraph, index) => (
                      <li key={index} className="flex gap-3 text-[13.5px] leading-relaxed text-ink-700">
                        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-ink-950 font-display text-[11px] font-semibold text-sand-50">
                          {index + 1}
                        </span>
                        <span>{paragraph}</span>
                      </li>
                    ))}
                  </ol>
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-ink-200 pt-3 text-[11.5px] text-ink-500">
                    <span>{detail.declaration.source_note}</span>
                    <SourceChip sourceId={detail.declaration.source_id} />
                  </div>
                </div>

                {detail.declaration.accepted ? (
                  <div className="mt-5">
                    <Callout tone="success" title="You accepted the declaration personally">
                      <p>
                        Accepted {detail.declaration.accepted_at ? new Date(detail.declaration.accepted_at).toLocaleString() : ""}
                        {detail.declaration.place ? ` · Place: ${detail.declaration.place}` : ""}. Acceptance is not an approval. OTP
                        verification and final submission remain on the official MSEDCL portal.
                      </p>
                    </Callout>
                    <div className="mt-4 flex flex-wrap items-center gap-3">
                      <button type="button" onClick={() => void handleWithdraw()} disabled={accepting} className="btn-secondary">
                        {accepting && <InlineSpinner />} Withdraw acceptance
                      </button>
                      <Link to="/draft" className="btn-primary">Open application draft →</Link>
                    </div>
                  </div>
                ) : (
                  <div className="mt-5 space-y-4">
                    <Callout tone="neutral" title="RAASTA cannot accept this declaration for you">
                      The voice agent, text guide and backend tools are blocked from accepting it. You must tick the box and press the
                      button yourself. OTP verification and final submission also stay on the official MSEDCL portal.
                    </Callout>
                    <div className="grid gap-4 sm:grid-cols-[minmax(0,1fr)_280px]">
                      <label className="flex cursor-pointer items-start gap-3 rounded-2xl border border-ink-200 bg-white px-4 py-3.5 text-[13px] leading-relaxed text-ink-700 shadow-sm">
                        <input
                          type="checkbox"
                          checked={declChecked}
                          onChange={(event) => setDeclChecked(event.target.checked)}
                          className="mt-0.5 h-4 w-4 rounded border-ink-300 text-teal-600 focus:ring-teal-500"
                        />
                        <span>
                          <strong className="font-semibold text-ink-900">I have read the declaration above and accept it personally.</strong>{" "}
                          I understand that this draft is not an approval and that I must complete OTP verification and submission on the
                          official MSEDCL portal.
                        </span>
                      </label>
                      <div>
                        <label className="label" htmlFor="declaration-place">Place recorded against the declaration <span className="text-rose-500">*</span></label>
                        <input
                          id="declaration-place"
                          className="input"
                          value={declPlace}
                          onChange={(event) => setDeclPlace(event.target.value)}
                          placeholder="e.g. Pune"
                          maxLength={120}
                        />
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-3">
                      <button
                        type="button"
                        onClick={() => void handleAccept()}
                        disabled={accepting || !declChecked || !declPlace.trim()}
                        className="btn-teal"
                      >
                        {accepting ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileSignature className="h-4 w-4" />}
                        Accept declaration personally
                      </button>
                      <p className="text-[11.5px] text-ink-500">Never auto-accepted. You can withdraw at any time before manual submission.</p>
                    </div>
                  </div>
                )}
              </div>
            )}
          </section>
        </div>

        {/* Side summary */}
        <aside className="min-w-0 space-y-4">
          <section className="card p-5">
            <p className="eyebrow">Profile completeness</p>
            <div className="mt-3 flex items-end justify-between gap-3">
              <p className="font-display text-4xl font-semibold text-ink-950">{progress.percent}%</p>
              <p className="pb-1 text-[12px] text-ink-500">{progress.filled_required_fields} of {progress.required_fields} required fields</p>
            </div>
            <div className="mt-3 h-2 overflow-hidden rounded-full bg-ink-100">
              <div className="h-full rounded-full bg-teal-500 transition-all" style={{ width: `${progress.percent}%` }} />
            </div>
            <p className="mt-3 text-[12px] leading-relaxed text-ink-500">{progress.display}</p>
          </section>

          <section className="card p-5">
            <p className="eyebrow">Still missing</p>
            {detail.missing_fields.length === 0 ? (
              <p className="mt-2 flex items-start gap-2 text-[13px] text-teal-700">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" /> All required application fields are filled. Check the documents and
                declaration next.
              </p>
            ) : (
              <ul className="mt-3 space-y-2">
                {detail.missing_fields.slice(0, 8).map((item) => (
                  <li key={item.key}>
                    <button
                      type="button"
                      onClick={() => {
                        const tab = item.section as TabId | undefined;
                        if (tab && TABS.some((entry) => entry.id === tab)) setActiveTab(tab);
                        else if (item.key === "state" || item.key.includes("jurisdiction") || item.key.includes("occupancy")) setActiveTab("site");
                        else if (item.key.includes("charger") || item.key.includes("vehicle") || item.key.includes("operation") || item.key.includes("manned") || item.key.includes("payment") || item.key.includes("advance") || item.key.includes("multiparty") || item.key.includes("primary_consumer")) setActiveTab("station");
                        else if (item.key.includes("load") || item.key.includes("demand") || item.key.includes("supply") || item.key.includes("consumer_category") || item.key.includes("nearest")) setActiveTab("connection");
                        else setActiveTab("applicant");
                      }}
                      className="flex w-full items-start justify-between gap-2 rounded-xl border border-ink-100 bg-sand-50 px-3 py-2 text-left text-[12px] font-medium text-ink-700 transition hover:border-teal-200 hover:bg-teal-50/50"
                    >
                      <span>{item.label.replace(" *", "")}</span>
                      <span className="shrink-0 font-mono text-[9.5px] text-saffron-700">TO_BE_CONFIRMED</span>
                    </button>
                  </li>
                ))}
                {detail.missing_fields.length > 8 && (
                  <li className="px-1 text-[11px] text-ink-500">+ {detail.missing_fields.length - 8} more across the tabs.</li>
                )}
              </ul>
            )}
          </section>

          <section className="rounded-3xl border border-ink-200/70 bg-white p-5">
            <p className="flex items-center gap-2 text-xs font-semibold text-ink-800">
              <Sparkles className="h-4 w-4 text-saffron-500" /> Demo tip
            </p>
            <p className="mt-2 text-[12px] leading-relaxed text-ink-500">
              The demo seed leaves contact details, address, load, contract demand and tax IDs blank on purpose. Use{" "}
              <strong className="text-ink-700">Fill synthetic demo values</strong> to complete the form with clearly synthetic test data,
              then press <strong className="text-ink-700">Save changes</strong>.
            </p>
            <p className="mt-2 rounded-xl border border-saffron-200 bg-saffron-100/60 px-3 py-2 text-[11px] leading-relaxed text-saffron-700">
              Load 60 KW and contract demand 75 KVA in the demo are synthetic test entries. A qualified electrical professional must
              confirm real values.
            </p>
          </section>

          <section className="rounded-3xl border border-ink-200/70 bg-white p-5">
            <NotApprovalNote />
            <button type="button" onClick={() => void refreshDetail()} className="btn-ghost mt-3 w-full !py-2 text-xs">
              Reload saved profile
            </button>
            <button type="button" onClick={() => void refreshAll()} className="btn-ghost mt-1 w-full !py-2 text-xs">
              Refresh all workspace data
            </button>
          </section>
        </aside>
      </div>
    </>
  );
}
