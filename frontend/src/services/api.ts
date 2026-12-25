import type {
  BusinessDetail,
  ConfigStatus,
  DocumentChecklist,
  DocumentOut,
  DraftOut,
  LanguageCode,
  MessageReply,
  ReadinessReport,
  RequirementsPayload,
  RouteResult,
  SampleDocumentsResponse,
  SessionInfo,
  SourceItem,
  SourcesPayload,
  TranscriptEntry,
  VoiceConfig,
} from "../types";

const API_BASE = ((import.meta.env.VITE_API_BASE as string | undefined) ?? "").replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(message: string, status: number, detail?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export function apiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

function describeDetail(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (item && typeof item === "object" && "msg" in item) {
          const record = item as { msg?: string; loc?: (string | number)[] };
          const where = Array.isArray(record.loc) ? record.loc.filter((part) => part !== "body").join(".") : "";
          return where ? `${where}: ${record.msg ?? "Invalid value"}` : record.msg ?? "Invalid value";
        }
        return String(item);
      })
      .join("; ");
  }
  if (detail && typeof detail === "object" && "message" in detail) {
    return String((detail as { message: unknown }).message);
  }
  return "";
}

async function parseError(response: Response): Promise<ApiError> {
  let detail: unknown = undefined;
  let text = "";
  try {
    text = await response.text();
    if (text) {
      try {
        const parsed = JSON.parse(text);
        detail = parsed?.detail ?? parsed;
      } catch {
        detail = text;
      }
    }
  } catch {
    // Ignore body parse failures.
  }
  const described = describeDetail(detail);
  const fallback =
    response.status === 0
      ? "Could not reach the RAASTA backend."
      : `Request failed (${response.status}).`;
  return new ApiError(described || fallback, response.status, detail);
}

export function getErrorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error) {
    if (error.name === "NotAllowedError" || /permission|denied/i.test(error.message)) {
      return "Microphone permission was denied. Allow microphone access in your browser, or use the text guide below.";
    }
    if (error.name === "NotFoundError" || /device not found|no microphone/i.test(error.message)) {
      return "No microphone was found. Connect a microphone, or use the text guide below.";
    }
    if (/Failed to fetch|NetworkError|network/i.test(error.message)) {
      return "Network connection failed. Check that the RAASTA backend is running on http://127.0.0.1:8000.";
    }
    return error.message;
  }
  return "Something went wrong. Please try again.";
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers ?? {});
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  let response: Response;
  try {
    response = await fetch(apiUrl(path), { ...options, headers });
  } catch (error) {
    throw new ApiError(getErrorMessage(error), 0, error);
  }
  if (!response.ok) {
    throw await parseError(response);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

function jsonBody(value: unknown): string {
  return JSON.stringify(value);
}

async function downloadFile(path: string, fallbackFilename: string): Promise<void> {
  let response: Response;
  try {
    response = await fetch(apiUrl(path));
  } catch (error) {
    throw new ApiError(getErrorMessage(error), 0, error);
  }
  if (!response.ok) throw await parseError(response);
  const blob = await response.blob();
  const disposition = response.headers.get("content-disposition") ?? "";
  const match = /filename\*?=(?:UTF-8''|")?([^";]+)/i.exec(disposition);
  const filename = match ? decodeURIComponent(match[1].replace(/"/g, "")) : fallbackFilename;
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1500);
}

export const api = {
  // System
  health: () => request<{ status: string; service: string; version: string }>("/health"),
  getConfigStatus: () => request<ConfigStatus>("/api/config/status"),
  getVoiceConfig: () => request<VoiceConfig>("/api/voice/config"),
  getSources: () => request<SourcesPayload>("/api/regulatory/sources"),
  getRequirements: (businessId?: string | null) =>
    request<RequirementsPayload>(`/api/regulatory/requirements${businessId ? `?business_id=${encodeURIComponent(businessId)}` : ""}`),

  // Sessions
  createDemoSession: (language: LanguageCode) =>
    request<SessionInfo>("/api/demo/session", {
      method: "POST",
      body: jsonBody({ language, mode: "demo" }),
    }),
  createSession: (language: LanguageCode, mode: "voice" | "text" | "demo" = "voice", profile: "blank" | "demo" = "blank") =>
    request<SessionInfo>("/api/sessions", {
      method: "POST",
      body: jsonBody({ language, mode, profile }),
    }),
  getSession: (sessionId: string) => request<SessionInfo & { transcript?: TranscriptEntry[]; business?: unknown }>(`/api/sessions/${sessionId}`),
  updateSession: (sessionId: string, payload: { language?: LanguageCode; mode?: "voice" | "text" | "demo" }) =>
    request<SessionInfo>(`/api/sessions/${sessionId}`, { method: "PATCH", body: jsonBody(payload) }),
  sendMessage: (sessionId: string, content: string, language?: LanguageCode) =>
    request<MessageReply>(`/api/sessions/${sessionId}/messages`, {
      method: "POST",
      body: jsonBody({ content, ...(language ? { language } : {}) }),
    }),
  getTranscript: (sessionId: string) => request<TranscriptEntry[]>(`/api/sessions/${sessionId}/transcript`),
  appendTranscript: (sessionId: string, payload: { role: "user" | "bot" | "system"; content: string; language?: string; interaction_id?: string | null; source?: string }) =>
    request<TranscriptEntry>(`/api/sessions/${sessionId}/transcript`, { method: "POST", body: jsonBody(payload) }),

  // Business / profile
  createBusiness: (payload: { name: string; session_id?: string | null; is_synthetic?: boolean }) =>
    request<BusinessDetail>("/api/businesses", { method: "POST", body: jsonBody(payload) }),
  getBusiness: (businessId: string) => request<BusinessDetail>(`/api/businesses/${businessId}`),
  patchBusiness: (businessId: string, data: Record<string, unknown>) =>
    request<BusinessDetail>(`/api/businesses/${businessId}`, { method: "PATCH", body: jsonBody(data) }),
  acceptDeclaration: (businessId: string, accepted: boolean, place?: string | null) =>
    request<BusinessDetail>(`/api/businesses/${businessId}/declaration/accept`, {
      method: "POST",
      body: jsonBody({ accepted, place: place ?? null, confirmed_by_user: true }),
    }),

  // Regulatory
  evaluateRoute: (businessId: string) =>
    request<RouteResult>("/api/regulatory/evaluate-route", { method: "POST", body: jsonBody({ business_id: businessId, persist: true }) }),
  validateCase: (businessId: string) =>
    request<Record<string, unknown>>("/api/regulatory/validate-case", { method: "POST", body: jsonBody({ business_id: businessId }) }),

  // Documents
  getChecklist: (businessId: string) => request<DocumentChecklist>(`/api/documents/checklist?business_id=${encodeURIComponent(businessId)}`),
  listDocuments: (businessId: string) =>
    request<{ business_id: string; documents: DocumentOut[]; checklist: DocumentChecklist }>(`/api/businesses/${businessId}/documents`),
  uploadDocument: async (businessId: string, file: File, requirementCode?: string | null): Promise<DocumentOut> => {
    const form = new FormData();
    form.append("business_id", businessId);
    if (requirementCode) form.append("requirement_code", requirementCode);
    form.append("file", file, file.name);
    return request<DocumentOut>("/api/documents/upload", { method: "POST", body: form });
  },
  getDocument: (documentId: string) => request<DocumentOut>(`/api/documents/${documentId}`),
  extractDocument: (documentId: string) => request<DocumentOut>(`/api/documents/${documentId}/extract`, { method: "POST" }),
  validateDocument: (documentId: string, confirmedFields: string[] | null, corrections: Record<string, string> = {}) =>
    request<DocumentOut>(`/api/documents/${documentId}/validate`, {
      method: "POST",
      body: jsonBody({ confirmed_fields: confirmedFields, corrections }),
    }),
  generateSampleDocuments: (businessId: string, includeD1 = false) =>
    request<SampleDocumentsResponse>("/api/demo/sample-documents", {
      method: "POST",
      body: jsonBody({ business_id: businessId, include_d1: includeD1 }),
    }),

  // Draft
  generateDraft: (businessId: string) =>
    request<DraftOut>("/api/applications/draft", { method: "POST", body: jsonBody({ business_id: businessId }) }),
  getDraft: (applicationId: string) => request<DraftOut>(`/api/applications/${applicationId}`),
  patchDraft: (applicationId: string, data: Record<string, unknown>) =>
    request<DraftOut>(`/api/applications/${applicationId}`, { method: "PATCH", body: jsonBody({ data }) }),
  exportDraftPdf: (applicationId: string, version = 1) =>
    downloadFile(`/api/applications/${applicationId}/export/pdf`, `RAASTA_application_draft_v${version}.pdf`),
  exportDraftJson: (applicationId: string, version = 1) =>
    downloadFile(`/api/applications/${applicationId}/export/json`, `RAASTA_application_draft_v${version}.json`),

  // Readiness
  evaluateReadiness: (businessId: string) =>
    request<ReadinessReport>("/api/readiness/evaluate", { method: "POST", body: jsonBody({ business_id: businessId }) }),
  getReadinessReport: (caseId: string) => request<ReadinessReport>(`/api/readiness/${caseId}/report`),
  exportReadinessPdf: (caseId: string) =>
    downloadFile(`/api/readiness/${caseId}/export/pdf`, `RAASTA_readiness_report_${caseId.slice(0, 8)}.pdf`),
};

export type { SourceItem };
