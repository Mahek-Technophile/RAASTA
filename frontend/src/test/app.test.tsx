import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import App from "../App";
import { LanguageSelector } from "../components/LanguageSelector";
import { AppProvider } from "../context/AppContext";
import { api, ApiError } from "../services/api";
import type {
  BusinessDetail,
  ChecklistCard,
  ConfigStatus,
  DocumentChecklist,
  MessageReply,
  ReadinessReport,
  RequirementsPayload,
  RouteResult,
  SessionInfo,
  SourcesPayload,
  VoiceConfig,
} from "../types";

const NOW = "2026-12-24T10:00:00+00:00";

const configFixture: ConfigStatus = {
  status: "ok",
  app: "RAASTA",
  version: "1.0.0",
  environment: "demo",
  demo_mode: true,
  database: { backend: "sqlite", configured: true },
  sarvam: {
    configured: false,
    proxy_ready: false,
    missing_variables: ["SARVAM_API_KEY", "SARVAM_ORG_ID", "SARVAM_WORKSPACE_ID", "SARVAM_APP_ID"],
    api_key_set: false,
    org_id_set: false,
    workspace_id_set: false,
    app_id_set: false,
    agent_version_set: false,
    base_url: "https://apps.sarvam.ai/api/app-runtime",
    note: "Sarvam is not configured. The text guide works without credentials.",
  },
  tool_api: { configured: false, uses_default_key: true, header: "X-RAASTA-Tool-Key" },
  ocr: { pdf_text_layer: true, rapidocr: true, tesseract: false },
  limits: { max_upload_mb: 10, rate_limit_per_minute: 120, rate_limit_enabled: false },
  official_application_url: "https://wss.mahadiscom.in/wss/wss?Lang=English&uiActionName=getNewConnectionRequestEVCS",
  official_checklist_url: "https://wss.mahadiscom.in/wss/images/EVCS_required_documents-converted.pdf",
  route_code: "MSEDCL_EVCS_NEW_CONNECTION",
  route_title: "MSEDCL EV Charging Station New Connection",
  demo_business_name: "VoltForge ChargePoint Pvt. Ltd.",
  privacy_notice: "Synthetic demo data only.",
};

const voiceUnavailable: VoiceConfig = {
  available: false,
  reason: "Sarvam voice is not configured on this backend. Use the text guide instead.",
  missing_variables: ["SARVAM_API_KEY", "SARVAM_ORG_ID", "SARVAM_WORKSPACE_ID", "SARVAM_APP_ID"],
};

const requirementsFixture: RequirementsPayload = {
  route_code: "MSEDCL_EVCS_NEW_CONNECTION",
  route_title: "MSEDCL EV Charging Station New Connection",
  fields: [],
  documents: [],
  sources: [],
  declaration: {
    paragraphs: ["I declare that the information given is true."],
    source_note: "Official MSEDCL declaration.",
    source_id: "SRC-MSEDCL-EVCS-FORM",
    manual_acceptance_required: true,
  },
  official_application_url: "https://wss.mahadiscom.in/wss/wss",
  banner: "Not an approval.",
  disclaimer: "RAASTA is not a government portal.",
  rules: [],
};

const sourcesFixture: SourcesPayload = {
  items: [],
  total: 0,
  last_verified_date: "2026-12-24",
  governance_note: "Official sources only.",
  official_links: { application: "https://wss.mahadiscom.in/wss/wss", checklist: null },
};

const routeFixture: RouteResult = {
  route_code: "MSEDCL_EVCS_NEW_CONNECTION",
  title: "MSEDCL EV Charging Station New Connection",
  outcome: "ACTION_REQUIRED",
  outcome_label: "Action required",
  summary: "Core facts are missing before the route can settle.",
  reasons: [],
  not_this_route_reasons: [],
  human_review_reasons: [],
  warnings: [],
  missing_facts: [{ code: "state", field: "state", question: "Which state is the site in?" }],
  next_actions: ["Confirm the site jurisdiction."],
  facts: {},
  requires_official_confirmation: false,
  evaluated_at: NOW,
};

const businessDetailFixture: BusinessDetail = {
  business: {
    id: "biz-1",
    session_id: "sess-1",
    is_synthetic: true,
    name: "VoltForge ChargePoint Pvt. Ltd.",
    declaration_accepted: false,
    latest_case_id: null,
    latest_application_id: null,
  },
  site: { id: "site-1", business_id: "biz-1", state: "Maharashtra", district: "Pune" },
  chargers: [{ charger_type: "Combined Charging System CCS", quantity: 2 }],
  application_data: {},
  route_facts: {},
  route_preview: routeFixture,
  application_progress: { required_fields: 50, filled_required_fields: 20, percent: 40, display: "20 of 50 required fields filled." },
  missing_fields: [],
  declaration: {
    accepted: false,
    paragraphs: ["I declare that the information given is true."],
    source_note: "Official MSEDCL declaration.",
    source_id: "SRC-MSEDCL-EVCS-FORM",
    manual_acceptance_required: true,
  },
  disclaimer: "Not an approval.",
};

const sessionFixture: SessionInfo = {
  id: "sess-1",
  user_identifier: "demo-user",
  mode: "demo",
  language: "en",
  status: "active",
  business_id: "biz-1",
  created_at: NOW,
  updated_at: NOW,
  last_active_at: NOW,
};

function card(code: string, title: string): ChecklistCard {
  return {
    code,
    title,
    short_title: title,
    stage: "APPLICATION",
    stage_label: "Required with the application",
    required_for_application: true,
    required_for_release: false,
    accepted_examples: ["Example"],
    description: "Description",
    help: "Help text",
    source_id: "SRC-MSEDCL-EVCS-CHECKLIST",
    question: "Upload?",
    official_url: "https://wss.mahadiscom.in/wss/images/EVCS_required_documents-converted.pdf",
    sort_order: 1,
    status: "NOT_UPLOADED",
    status_label: "Not uploaded",
    best_document_id: null,
    documents: [],
    mismatches: [],
    missing_or_pending: true,
    verification_required: true,
    trust_note: "Not verified.",
  };
}

const checklistFixture: DocumentChecklist = {
  business_id: "biz-1",
  cards: [card("OCCUPANCY_PROOF", "Occupancy proof"), card("IDENTITY_PROOF", "Identity proof"), card("UNDERTAKING", "Undertaking")],
  unassigned_documents: [],
  summary: {
    application_documents_confirmed: 0,
    application_documents_required: 3,
    initial_documents_complete: false,
    pre_release_documents_pending: ["D-1"],
    d1_stage_note: "D-1 is required before connection release, not before initial application submission.",
    mismatch_count: 0,
    all_mismatches: [],
    is_verified: false,
    trust_note: "Documents are never verified automatically.",
  },
};

const messageReplyFixture: MessageReply = {
  reply: "Main aapki madad ke liye taiyaar hoon. Pehle site ka state bataiye.",
  language: "en",
  role: "assistant",
  pending_field: null,
  next_question: null,
  route_outcome: "ACTION_REQUIRED",
  route_summary: "Core facts are missing before the route can settle.",
  progress: { required_fields: 50, filled_required_fields: 20, percent: 40, display: "20 of 50 required fields filled." },
  transcript: [
    { id: "t-1", role: "user", content: "Hello RAASTA", language: "en", source: "text", created_at: NOW },
    { id: "t-2", role: "bot", content: "Main aapki madad ke liye taiyaar hoon. Pehle site ka state bataiye.", language: "en", source: "text", created_at: NOW },
  ],
};

function jsonResponse(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
}

type RouteHandler = (body: any) => Response | Promise<Response>;

function stubFetch(overrides: Record<string, RouteHandler> = {}) {
  const handlers: Record<string, RouteHandler> = {
    "GET /api/config/status": () => jsonResponse(configFixture),
    "GET /api/voice/config": () => jsonResponse(voiceUnavailable),
    "GET /api/regulatory/requirements": () => jsonResponse(requirementsFixture),
    "GET /api/regulatory/sources": () => jsonResponse(sourcesFixture),
    "POST /api/demo/session": () => jsonResponse(sessionFixture, 201),
    "GET /api/businesses/biz-1": () => jsonResponse(businessDetailFixture),
    "GET /api/documents/checklist": () => jsonResponse(checklistFixture),
    "GET /api/sessions/sess-1": () => jsonResponse(sessionFixture),
    "GET /api/sessions/sess-1/transcript": () => jsonResponse([]),
    "POST /api/sessions/sess-1/messages": () => jsonResponse(messageReplyFixture),
    ...overrides,
  };
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const raw = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    const url = new URL(raw, "http://127.0.0.1");
    const method = (init?.method ?? "GET").toUpperCase();
    const key = `${method} ${url.pathname}`;
    const handler = handlers[key];
    if (!handler) throw new Error(`Unhandled fetch in test: ${key}`);
    let parsedBody: any = undefined;
    if (typeof init?.body === "string") {
      try {
        parsedBody = JSON.parse(init.body);
      } catch {
        parsedBody = init.body;
      }
    }
    return handler(parsedBody);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AppProvider>
        <App />
      </AppProvider>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  window.localStorage.clear();
});

describe("RAASTA frontend flows", () => {
  it("renders the landing page with voice and text entry points", async () => {
    stubFetch();
    renderAt("/");
    expect(await screen.findByRole("heading", { level: 1, name: /your voice/i })).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /start with voice/i }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("button", { name: /continue with text/i }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: /demo mode/i }).length).toBeGreaterThan(0);
  });

  it("gates workspace pages, boots the synthetic demo, shows the voice-unavailable state and completes a text-fallback turn", async () => {
    const fetchMock = stubFetch();
    renderAt("/workspace");

    expect(await screen.findByRole("heading", { name: /start with the synthetic voltforge demo/i })).toBeInTheDocument();
    const openDemo = screen.getByRole("button", { name: /open the voltforge demo/i });
    expect(screen.queryByRole("heading", { name: /talk to raasta about voltforge/i })).not.toBeInTheDocument();
    fireEvent.click(openDemo);

    expect(await screen.findByRole("heading", { level: 1, name: /talk to raasta about voltforge/i })).toBeInTheDocument();
    expect(await screen.findByText(/live voice needs sarvam credentials on the backend/i)).toBeInTheDocument();
    expect(screen.getAllByText("SARVAM_API_KEY").length).toBeGreaterThan(0);

    const input = screen.getByLabelText("Message to RAASTA");
    fireEvent.change(input, { target: { value: "Hello RAASTA" } });
    fireEvent.click(screen.getByRole("button", { name: /^send$/i }));

    expect(await screen.findByText(/Main aapki madad ke liye taiyaar hoon/i)).toBeInTheDocument();
    expect(screen.getByText("Hello RAASTA")).toBeInTheDocument();
    await waitFor(() => {
      const called = fetchMock.mock.calls.some(
        ([url, init]) => String(url).includes("/api/sessions/sess-1/messages") && (init?.method ?? "GET") === "POST",
      );
      expect(called).toBe(true);
    });
  });

  it("shows readiness status without ever using approval language", async () => {
    const reportFixture: Partial<ReadinessReport> = {
      case_id: "case-1",
      business_id: "biz-1",
      readiness_status: "READY_FOR_HUMAN_REVIEW",
      readiness_label: "Ready for human review",
      ready_for_human_review: true,
      is_approval: false,
      evaluated_at: NOW,
      disclaimer: "This is not government approval.",
      official_application_id: null,
      business_profile: {
        business: { name: "VoltForge ChargePoint Pvt. Ltd.", is_synthetic: true },
        site: { state: "Maharashtra", district: "Pune", occupancy_type: "leased" },
        chargers: [{ charger_type: "Combined Charging System CCS", quantity: 2 }],
      },
      selected_route: { route_code: "MSEDCL_EVCS_NEW_CONNECTION", title: "MSEDCL EV Charging Station New Connection", outcome: "EVCS_ROUTE_IDENTIFIED", outcome_label: "Route identified", summary: "Fits this route." },
      why_this_route: { reasons: [], not_this_route_reasons: [], human_review_reasons: [] },
      applicable_sources: [],
      mandatory_fields: [],
      collected_values: {},
      missing_information: {
        missing_fields: [],
        route_missing_facts: [],
        completeness: { required_fields: 50, filled_required_fields: 50, percent: 100, display: "50 of 50 required fields filled." },
      },
      document_checklist: {
        cards: [],
        summary: { ...checklistFixture.summary, application_documents_confirmed: 3, initial_documents_complete: true, pre_release_documents_pending: ["D-1"] },
      },
      document_extraction_results: [],
      technical_review_requirements: [],
      contradictions_and_warnings: {
        route_warnings: [], validation_warnings: [], validation_errors: [], document_mismatches: [], document_warnings: [], unverified_requirements: [], needs_official_confirmation: false,
      },
      human_review_actions: [],
      official_links: { application: "https://wss.mahadiscom.in/wss/wss", document_checklist: "https://wss.mahadiscom.in/wss/images/EVCS_required_documents-converted.pdf" },
    };
    stubFetch({
      "POST /api/readiness/evaluate": () => jsonResponse(reportFixture),
    });
    window.localStorage.setItem("raasta_session_id", "sess-1");
    renderAt("/readiness");

    expect(await screen.findByRole("heading", { level: 1, name: /ready for human review\. never approved\./i })).toBeInTheDocument();
    fireEvent.click(screen.getAllByRole("button", { name: /evaluate readiness/i })[0]);
    expect(await screen.findByText(/everything needed for human review is ready/i)).toBeInTheDocument();
    expect(screen.getAllByText(/not approved/i).length).toBeGreaterThan(0);
    expect(screen.getByText("is_approval: false")).toBeInTheDocument();
    expect(screen.queryByText(/application approved/i)).not.toBeInTheDocument();
  });

  it("lets the user switch language from the selector", async () => {
    const onChange = vi.fn();
    render(<LanguageSelector value="en" onChange={onChange} />);
    fireEvent.click(screen.getByRole("button", { name: /change language/i }));
    fireEvent.click(screen.getByRole("option", { name: /^मराठी Marathi$/i }));
    expect(onChange).toHaveBeenCalledWith("mr");
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("surfaces structured FastAPI validation errors through ApiError", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        jsonResponse({ detail: [{ loc: ["body", "requested_load"], msg: "Input should be a valid number" }] }, 422),
      ),
    );
    await expect(api.health()).rejects.toBeInstanceOf(ApiError);
    await api.health().catch((error: unknown) => {
      expect(error).toBeInstanceOf(ApiError);
      expect((error as ApiError).status).toBe(422);
      expect((error as ApiError).message).toBe("requested_load: Input should be a valid number");
    });
  });

  it("turns network failures into a clear backend-unavailable message", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new TypeError("Failed to fetch");
      }),
    );
    await expect(api.getConfigStatus()).rejects.toThrow(/could not reach|network connection failed|backend/i);
  });
});
