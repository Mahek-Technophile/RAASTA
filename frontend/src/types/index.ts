/** Shared RAASTA frontend types. Shapes mirror the FastAPI response models. */

export type LanguageCode = "en" | "hi" | "mr" | "hinglish" | "marathi-english";

export interface LanguageOption {
  code: LanguageCode;
  label: string;
  native: string;
  short: string;
  sarvamName: "English" | "Hindi" | "Marathi";
}

export const LANGUAGES: LanguageOption[] = [
  { code: "en", label: "English", native: "English", short: "EN", sarvamName: "English" },
  { code: "hi", label: "Hindi", native: "हिन्दी", short: "HI", sarvamName: "Hindi" },
  { code: "mr", label: "Marathi", native: "मराठी", short: "MR", sarvamName: "Marathi" },
  { code: "hinglish", label: "Hinglish", native: "Hindi + English", short: "HI-EN", sarvamName: "Hindi" },
  { code: "marathi-english", label: "Marathi + English", native: "मराठी + English", short: "MR-EN", sarvamName: "Marathi" },
];

export function languageOption(code: string | undefined | null): LanguageOption {
  return LANGUAGES.find((item) => item.code === code) ?? LANGUAGES[0];
}

export interface MissingVariable {
  [key: string]: unknown;
}

export interface ConfigStatus {
  status: string;
  app: string;
  version: string;
  environment: string;
  demo_mode: boolean;
  database: { backend: string; configured: boolean };
  sarvam: {
    configured: boolean;
    proxy_ready: boolean;
    missing_variables: string[];
    api_key_set: boolean;
    org_id_set: boolean;
    workspace_id_set: boolean;
    app_id_set: boolean;
    agent_version_set: boolean;
    base_url: string;
    note: string;
  };
  tool_api: { configured: boolean; uses_default_key: boolean; header: string };
  ocr: { pdf_text_layer: boolean; rapidocr: boolean; tesseract: boolean };
  limits: { max_upload_mb: number; rate_limit_per_minute: number; rate_limit_enabled: boolean };
  official_application_url: string;
  official_checklist_url: string;
  route_code: string;
  route_title: string;
  demo_business_name: string;
  privacy_notice: string;
}

export interface VoiceConfigAvailable {
  available: true;
  proxy_base: string;
  org_id: string;
  workspace_id: string;
  app_id: string;
  agent_version: number | null;
  api_key_exposed: false;
  initial_language_names: Record<string, string>;
  note: string;
}

export interface VoiceConfigUnavailable {
  available: false;
  reason: string;
  missing_variables: string[];
}

export type VoiceConfig = VoiceConfigAvailable | VoiceConfigUnavailable;

export interface SessionInfo {
  id: string;
  user_identifier: string;
  mode: string;
  language: LanguageCode;
  status: string;
  business_id: string | null;
  created_at: string;
  updated_at: string;
  last_active_at: string;
  welcome_message?: string;
  synthetic?: boolean;
  notice?: string;
}

export interface TranscriptEntry {
  id: string;
  role: "user" | "bot" | "system";
  content: string;
  language: string;
  source: string;
  interaction_id?: string | null;
  created_at: string;
}

export interface MessageReply {
  reply: string;
  language: LanguageCode;
  role: string;
  pending_field: string | null;
  next_question: { field?: string; question?: string; label?: string; kind?: string } | null;
  route_outcome: string | null;
  route_summary: string | null;
  progress: { required_fields?: number; filled_required_fields?: number; percent?: number; display?: string };
  transcript: TranscriptEntry[];
}

export interface ReasonItem {
  code: string;
  text: string;
  source_ids?: string[];
  severity?: string;
}

export interface MissingFact {
  code: string;
  field?: string;
  question?: string;
}

export interface RouteResult {
  route_code: string;
  title: string;
  outcome: "EVCS_ROUTE_IDENTIFIED" | "ACTION_REQUIRED" | "NOT_THIS_ROUTE" | "HUMAN_REVIEW_REQUIRED" | string;
  outcome_label: string;
  summary: string;
  reasons: ReasonItem[];
  not_this_route_reasons: ReasonItem[];
  human_review_reasons: ReasonItem[];
  warnings: ReasonItem[];
  missing_facts: MissingFact[];
  next_actions: string[];
  facts?: Record<string, unknown>;
  not_this_route_explanation?: string | null;
  de_licensed_distinction?: {
    statement: string;
    caveat: string;
    separate_steps: string[];
    source_ids: string[];
    verified: boolean;
    needs_official_confirmation: boolean;
  };
  tariff_category_note?: { statement: string; source_ids: string[]; verified: boolean };
  requires_official_confirmation?: boolean;
  official_sources?: { id: string; title: string | null; url: string | null }[];
  evaluated_at?: string;
  case_id?: string;
}

export interface DeclarationInfo {
  accepted: boolean;
  accepted_at?: string | null;
  place?: string | null;
  paragraphs: string[];
  source_note: string;
  source_id: string;
  manual_acceptance_required: boolean;
}

export interface Completeness {
  required_fields: number;
  filled_required_fields: number;
  percent: number;
  display: string;
}

export interface MissingField {
  key: string;
  label: string;
  section?: string;
  section_label?: string;
  question?: string;
  source_id?: string;
  required?: boolean;
  verification_required?: boolean;
  display_value?: string;
}

export interface ChargerRow {
  id?: string;
  charger_type: string;
  quantity: number | null;
  other_description?: string | null;
  notes?: string | null;
}

export interface BusinessDetail {
  business: {
    id: string;
    session_id?: string | null;
    is_synthetic: boolean;
    name: string;
    business_type?: string | null;
    entity_type?: string | null;
    description?: string | null;
    is_establishing_ev_station?: boolean | null;
    station_facility_type?: string | null;
    has_existing_electricity_connection?: boolean | null;
    new_dedicated_connection_required?: boolean | null;
    existing_connection_notes?: string | null;
    proposed_charger_count?: number | null;
    charger_configuration_note?: string | null;
    declaration_accepted: boolean;
    declaration_accepted_at?: string | null;
    latest_case_id?: string | null;
    latest_application_id?: string | null;
    [key: string]: unknown;
  };
  site: {
    id: string;
    business_id: string;
    [key: string]: unknown;
  } | null;
  chargers: ChargerRow[];
  application_data: Record<string, unknown>;
  route_facts: Record<string, unknown>;
  route_preview: RouteResult;
  application_progress: Completeness;
  missing_fields: MissingField[];
  declaration: DeclarationInfo;
  disclaimer: string;
}

export interface FieldSpec {
  key: string;
  label: string;
  section: string;
  section_label: string;
  type: "text" | "email" | "tel" | "date" | "select" | "number" | "boolean" | "multiselect" | "charger_table" | "declaration" | string;
  options: string[];
  required: boolean;
  help?: string | null;
  question: string;
  max_length?: number | null;
  technical_confirmation?: boolean;
  sensitive?: boolean;
  conditional_on?: { field: string; equals: unknown } | null;
  placeholder?: string | null;
  source_id: string;
}

export interface DocumentRequirement {
  code: string;
  title: string;
  short_title: string;
  stage: string;
  stage_label: string;
  required_for_application: boolean;
  required_for_release: boolean;
  accepted_examples: string[];
  description: string;
  help: string;
  source_id: string;
  question: string;
  official_url: string;
  sort_order: number;
}

export interface SourceItem {
  id: string;
  title: string;
  authority: string;
  official_url: string;
  document_type: string;
  publication_date?: string | null;
  effective_date?: string | null;
  last_verified_date?: string | null;
  relevant_section?: string | null;
  supports_summary?: string | null;
  version_notes?: string | null;
  confidence?: string | null;
  status: string;
  is_available: boolean;
  needs_verification: boolean;
  used_by?: { fields: string[]; documents: string[]; route_statements: string[] };
}

export interface RequirementsPayload {
  route_code: string;
  route_title: string;
  fields: FieldSpec[];
  documents: DocumentRequirement[];
  sources: SourceItem[];
  declaration: { paragraphs: string[]; source_note: string; source_id: string; manual_acceptance_required: boolean };
  official_application_url: string;
  banner: string;
  disclaimer: string;
  rules: Record<string, unknown>[];
  validation_summary?: Record<string, unknown>;
}

export interface SourcesPayload {
  items: SourceItem[];
  total: number;
  last_verified_date: string;
  governance_note: string;
  official_links: { application: string; checklist: string | null };
}

export interface ExtractedField {
  id: string;
  field_key: string;
  label: string;
  value: string | null;
  confidence: number;
  confirmed: boolean;
  source_snippet?: string | null;
}

export interface PromptInjectionFlag {
  code: string;
  label?: string;
  handling?: string;
  matched_excerpt?: string;
}

export interface DocumentValidationResult {
  validated_at?: string;
  confirmed_field_keys?: string[];
  mismatches?: { code: string; field: string; label: string; severity: string; message: string; application_value?: string; document_value?: string }[];
  warnings?: { code: string; label: string; severity: string; message: string }[];
  prompt_injection_flags?: PromptInjectionFlag[];
  authenticity_note?: string;
  status?: string;
  status_label?: string;
  is_verified?: boolean;
  human_review_required?: boolean;
}

export interface DocumentOut {
  id: string;
  business_id: string;
  requirement_code: string | null;
  requirement_title?: string | null;
  requirement_stage?: string | null;
  requirement_stage_label?: string | null;
  original_filename?: string;
  safe_filename?: string;
  content_type?: string;
  file_size?: number;
  status: "NOT_UPLOADED" | "UPLOADED" | "EXTRACTED_NEEDS_CONFIRMATION" | "MATCHED_NEEDS_HUMAN_REVIEW" | string;
  status_label: string;
  doc_type?: string | null;
  doc_type_label?: string | null;
  classification_confidence?: number | null;
  readability_score?: number | null;
  readability_label?: string | null;
  page_count?: number | null;
  ocr_engine?: string | null;
  extracted_text_excerpt?: string | null;
  prompt_injection_flags?: PromptInjectionFlag[];
  extraction_notes?: string[];
  validation_result?: DocumentValidationResult;
  is_synthetic?: boolean;
  is_verified: boolean;
  authenticity_note?: string;
  fields: ExtractedField[];
  created_at?: string;
  updated_at?: string;
  uploaded?: boolean;
  extracted?: boolean;
  ui_warnings?: string[];
}

export interface ChecklistCard extends DocumentRequirement {
  source?: { id: string; title?: string | null; official_url?: string | null; status?: string | null; is_available?: boolean };
  status: string;
  status_label: string;
  best_document_id?: string | null;
  documents: DocumentOut[];
  mismatches: DocumentValidationResult["mismatches"];
  missing_or_pending: boolean;
  verification_required: boolean;
  trust_note: string;
}

export interface DocumentChecklist {
  business_id: string;
  cards: ChecklistCard[];
  unassigned_documents: DocumentOut[];
  summary: {
    application_documents_confirmed: number;
    application_documents_required: number;
    initial_documents_complete: boolean;
    pre_release_documents_pending: string[];
    d1_stage_note: string;
    mismatch_count: number;
    all_mismatches: NonNullable<DocumentValidationResult["mismatches"]>;
    is_verified: boolean;
    trust_note: string;
  };
}

export interface SampleDocumentsResponse {
  created: {
    id: string;
    label: string;
    filename: string;
    status: string;
    doc_type: string;
    requirement_code: string | null;
    is_synthetic: boolean;
    is_verified: boolean;
  }[];
  synthetic: boolean;
  notice: string;
  checklist: DocumentChecklist;
  profile_progress: Completeness;
}

export interface DraftOut {
  id: string;
  business_id: string;
  case_id?: string | null;
  version: number;
  status: string;
  banner: string;
  is_submitted: false;
  official_application_id: null;
  data: Record<string, unknown>;
  missing_fields: MissingField[];
  errors: { key: string; code: string; message: string; source_id: string }[];
  warnings: { key?: string | null; code: string; message: string; source_id?: string }[];
  technical_confirmations: { key: string; label: string; status: string; professional_confirmation_required: boolean; message: string; source_id: string }[];
  source_map: Record<string, { source_id: string; field_key?: string; label?: string; url?: string | null }>;
  content_hash?: string;
  reused?: boolean;
  generated_at?: string;
  updated_at?: string;
  official_application_url: string;
  official_checklist_url: string;
  declaration: DeclarationInfo;
  submission_note: string;
  disclaimer: string;
  validation_summary?: { is_valid: boolean; completeness: Completeness; needs_official_confirmation: boolean };
  changed?: boolean;
}

export interface ReadinessReport {
  case_id: string;
  business_id: string;
  readiness_status: "READY_FOR_HUMAN_REVIEW" | "ACTION_REQUIRED" | "NOT_THIS_ROUTE" | "HUMAN_REVIEW_REQUIRED" | string;
  readiness_label: string;
  ready_for_human_review: boolean;
  is_approval: false;
  evaluated_at: string;
  disclaimer: string;
  official_application_id: null;
  event_source?: string;
  idempotent_replay?: boolean;
  business_profile: {
    business: Record<string, unknown> & { name: string; is_synthetic?: boolean };
    site: Record<string, unknown> | null;
    chargers: ChargerRow[];
  };
  selected_route: { route_code: string; title: string; outcome: string; outcome_label: string; summary: string };
  why_this_route: {
    reasons: ReasonItem[];
    not_this_route_reasons: ReasonItem[];
    human_review_reasons: ReasonItem[];
    not_this_route_explanation?: string | null;
    de_licensed_distinction?: RouteResult["de_licensed_distinction"];
    tariff_category_note?: RouteResult["tariff_category_note"];
  };
  applicable_sources: SourceItem[];
  mandatory_fields: {
    key: string; label: string; section: string; required: boolean; filled: boolean;
    source_id: string; technical_confirmation?: boolean; verification_required?: boolean; display_value: unknown;
  }[];
  collected_values: Record<string, { label: string; section: string; value: unknown; present: boolean; source_id: string; technical_confirmation?: boolean }>;
  missing_information: {
    missing_fields: MissingField[];
    route_missing_facts: MissingFact[];
    completeness: Completeness;
  };
  document_checklist: { cards: ChecklistCard[]; summary: DocumentChecklist["summary"] };
  document_extraction_results: {
    document_id: string;
    requirement_code: string | null;
    requirement_title?: string;
    original_filename?: string;
    status: string;
    status_label: string;
    doc_type?: string | null;
    doc_type_label?: string | null;
    classification_confidence?: number | null;
    readability_label?: string | null;
    ocr_engine?: string | null;
    is_synthetic?: boolean;
    is_verified: boolean;
    extracted_fields: ExtractedField[];
    mismatches: NonNullable<DocumentValidationResult["mismatches"]>;
    warnings: NonNullable<DocumentValidationResult["warnings"]>;
    prompt_injection_flags: PromptInjectionFlag[];
    authenticity_note?: string;
  }[];
  technical_review_requirements: { key: string; label: string; status: string; professional_confirmation_required: boolean; message: string; source_id: string }[];
  contradictions_and_warnings: {
    route_warnings: ReasonItem[];
    validation_warnings: { key?: string | null; code: string; message: string; source_id?: string; label?: string; severity?: string }[];
    validation_errors: { key: string; code: string; message: string; source_id: string }[];
    document_mismatches: NonNullable<DocumentValidationResult["mismatches"]>;
    document_warnings: { document_id: string; requirement_code: string; code: string; label?: string; severity?: string; message: string }[];
    unverified_requirements: { source_id: string; source_title: string; official_url?: string; status?: string; message: string; affected_fields?: string[]; affected_documents?: string[]; affected_route_statements?: string[] }[];
    needs_official_confirmation: boolean;
  };
  human_review_actions: { code: string; priority: string; text: string; source_ids?: string[] }[];
  official_links: { application: string; document_checklist: string };
}

export interface ApiErrorShape {
  detail?: string | { msg?: string; loc?: (string | number)[] }[];
}

export const ROUTE_OUTCOME_STYLES: Record<string, { label: string; badge: string; dot: string; panel: string }> = {
  EVCS_ROUTE_IDENTIFIED: {
    label: "Route identified",
    badge: "bg-teal-100 text-teal-700 border-teal-200",
    dot: "bg-teal-500",
    panel: "border-teal-200 bg-teal-50",
  },
  ACTION_REQUIRED: {
    label: "Action required",
    badge: "bg-saffron-100 text-saffron-700 border-saffron-200",
    dot: "bg-saffron-500",
    panel: "border-saffron-200 bg-saffron-100/60",
  },
  NOT_THIS_ROUTE: {
    label: "Not this route",
    badge: "bg-rose-100 text-rose-600 border-rose-500/20",
    dot: "bg-rose-500",
    panel: "border-rose-500/20 bg-rose-50",
  },
  HUMAN_REVIEW_REQUIRED: {
    label: "Human review required",
    badge: "bg-ink-100 text-ink-800 border-ink-200",
    dot: "bg-ink-600",
    panel: "border-ink-200 bg-ink-50",
  },
};

export const READINESS_STYLES: Record<string, { badge: string; panel: string; ring: string; text: string }> = {
  READY_FOR_HUMAN_REVIEW: {
    badge: "bg-teal-100 text-teal-700 border-teal-200",
    panel: "border-teal-200 bg-teal-50",
    ring: "#12968B",
    text: "text-teal-700",
  },
  ACTION_REQUIRED: {
    badge: "bg-saffron-100 text-saffron-700 border-saffron-200",
    panel: "border-saffron-200 bg-saffron-100/60",
    ring: "#E07A1F",
    text: "text-saffron-700",
  },
  NOT_THIS_ROUTE: {
    badge: "bg-rose-100 text-rose-600 border-rose-500/20",
    panel: "border-rose-500/20 bg-rose-50",
    ring: "#D33A50",
    text: "text-rose-600",
  },
  HUMAN_REVIEW_REQUIRED: {
    badge: "bg-ink-100 text-ink-800 border-ink-200",
    panel: "border-ink-200 bg-ink-50",
    ring: "#234866",
    text: "text-ink-800",
  },
};

export const DOC_STATUS_STYLES: Record<string, { badge: string; dot: string; label: string }> = {
  NOT_UPLOADED: { badge: "bg-ink-100 text-ink-600 border-ink-200", dot: "bg-ink-400", label: "Not uploaded" },
  UPLOADED: { badge: "bg-saffron-100 text-saffron-700 border-saffron-200", dot: "bg-saffron-500", label: "Uploaded — extraction pending" },
  EXTRACTED_NEEDS_CONFIRMATION: { badge: "bg-sky-100 text-sky-800 border-sky-200", dot: "bg-sky-500", label: "Extracted — needs your confirmation" },
  MATCHED_NEEDS_HUMAN_REVIEW: { badge: "bg-teal-100 text-teal-700 border-teal-200", dot: "bg-teal-500", label: "Matched — needs human review" },
};

export const OFFICIAL_LINKS = {
  application: "https://wss.mahadiscom.in/wss/wss?Lang=English&uiActionName=getNewConnectionRequestEVCS",
  checklist: "https://wss.mahadiscom.in/wss/images/EVCS_required_documents-converted.pdf",
};
