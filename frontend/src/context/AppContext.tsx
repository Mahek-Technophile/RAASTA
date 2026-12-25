import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { api, getErrorMessage } from "../services/api";
import {
  LANGUAGES,
  type BusinessDetail,
  type ConfigStatus,
  type DocumentChecklist,
  type DocumentOut,
  type DraftOut,
  type LanguageCode,
  type MessageReply,
  type ReadinessReport,
  type RequirementsPayload,
  type RouteResult,
  type SampleDocumentsResponse,
  type SessionInfo,
  type SourcesPayload,
  type TranscriptEntry,
  type VoiceConfig,
} from "../types";

const SESSION_KEY = "raasta_session_id";
const LANGUAGE_KEY = "raasta_language";

export interface ToastMessage {
  id: number;
  kind: "success" | "error" | "info";
  message: string;
}

interface AppContextValue {
  booting: boolean;
  busy: string | null;
  config: ConfigStatus | null;
  voiceConfig: VoiceConfig | null;
  requirements: RequirementsPayload | null;
  sourcesPayload: SourcesPayload | null;
  session: SessionInfo | null;
  detail: BusinessDetail | null;
  route: RouteResult | null;
  checklist: DocumentChecklist | null;
  draft: DraftOut | null;
  report: ReadinessReport | null;
  language: LanguageCode;
  toast: ToastMessage | null;
  notify: (message: string, kind?: ToastMessage["kind"]) => void;
  clearToast: () => void;
  setLanguage: (language: LanguageCode) => Promise<void>;
  bootDemo: (language?: LanguageCode) => Promise<void>;
  bootBlank: (language?: LanguageCode, mode?: "voice" | "text") => Promise<void>;
  resetWorkspace: () => void;
  refreshAll: () => Promise<void>;
  refreshDetail: () => Promise<BusinessDetail | null>;
  refreshChecklist: () => Promise<DocumentChecklist | null>;
  saveProfile: (data: Record<string, unknown>) => Promise<BusinessDetail>;
  acceptDeclaration: (accepted: boolean, place?: string | null) => Promise<BusinessDetail>;
  runRoute: () => Promise<RouteResult>;
  runDraft: () => Promise<DraftOut>;
  runReadiness: () => Promise<ReadinessReport>;
  uploadFile: (file: File, requirementCode?: string | null) => Promise<DocumentOut>;
  extractDocument: (documentId: string) => Promise<DocumentOut>;
  confirmDocument: (documentId: string, fieldKeys: string[], corrections?: Record<string, string>) => Promise<DocumentOut>;
  generateSamples: (includeD1?: boolean) => Promise<SampleDocumentsResponse>;
  sendMessage: (content: string) => Promise<MessageReply>;
  loadTranscript: () => Promise<TranscriptEntry[]>;
  setDraft: (draft: DraftOut | null) => void;
  setReport: (report: ReadinessReport | null) => void;
  setRoute: (route: RouteResult | null) => void;
}

const AppContext = createContext<AppContextValue | null>(null);

function readStoredLanguage(): LanguageCode {
  const stored = typeof window !== "undefined" ? window.localStorage.getItem(LANGUAGE_KEY) : null;
  return LANGUAGES.some((item) => item.code === stored) ? (stored as LanguageCode) : "en";
}

export function AppProvider({ children }: { children: ReactNode }) {
  const [booting, setBooting] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [config, setConfig] = useState<ConfigStatus | null>(null);
  const [voiceConfig, setVoiceConfig] = useState<VoiceConfig | null>(null);
  const [requirements, setRequirements] = useState<RequirementsPayload | null>(null);
  const [sourcesPayload, setSourcesPayload] = useState<SourcesPayload | null>(null);
  const [session, setSession] = useState<SessionInfo | null>(null);
  const [detail, setDetail] = useState<BusinessDetail | null>(null);
  const [route, setRoute] = useState<RouteResult | null>(null);
  const [checklist, setChecklist] = useState<DocumentChecklist | null>(null);
  const [draft, setDraft] = useState<DraftOut | null>(null);
  const [report, setReport] = useState<ReadinessReport | null>(null);
  const [language, setLanguageState] = useState<LanguageCode>(readStoredLanguage);
  const [toast, setToast] = useState<ToastMessage | null>(null);
  const toastTimer = useRef<number | null>(null);
  const toastCounter = useRef(0);

  const notify = useCallback((message: string, kind: ToastMessage["kind"] = "info") => {
    toastCounter.current += 1;
    setToast({ id: toastCounter.current, kind, message });
    if (toastTimer.current) window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), kind === "error" ? 7000 : 4200);
  }, []);

  const clearToast = useCallback(() => setToast(null), []);

  const loadStatic = useCallback(async () => {
    const [configResult, voiceResult, reqResult, sourcesResult] = await Promise.allSettled([
      api.getConfigStatus(),
      api.getVoiceConfig(),
      api.getRequirements(),
      api.getSources(),
    ]);
    if (configResult.status === "fulfilled") setConfig(configResult.value);
    if (voiceResult.status === "fulfilled") setVoiceConfig(voiceResult.value);
    if (reqResult.status === "fulfilled") setRequirements(reqResult.value);
    if (sourcesResult.status === "fulfilled") setSourcesPayload(sourcesResult.value);
  }, []);

  const loadChecklistFor = useCallback(async (businessId: string): Promise<DocumentChecklist | null> => {
    try {
      const result = await api.getChecklist(businessId);
      setChecklist(result);
      return result;
    } catch (error) {
      notify(getErrorMessage(error), "error");
      return null;
    }
  }, [notify]);

  const loadDetailFor = useCallback(async (businessId: string): Promise<BusinessDetail | null> => {
    const result = await api.getBusiness(businessId);
    setDetail(result);
    setRoute(result.route_preview);
    void loadChecklistFor(businessId);
    return result;
  }, [loadChecklistFor]);

  const activateSession = useCallback(async (sessionInfo: SessionInfo, businessId?: string | null) => {
    const linkedId = businessId ?? sessionInfo.business_id ?? null;
    setSession({ ...sessionInfo, business_id: linkedId });
    window.localStorage.setItem(SESSION_KEY, sessionInfo.id);
    setDraft(null);
    setReport(null);
    setChecklist(null);
    setDetail(null);
    setRoute(null);
    if (sessionInfo.language) {
      setLanguageState(sessionInfo.language);
      window.localStorage.setItem(LANGUAGE_KEY, sessionInfo.language);
    }
    if (linkedId) {
      await loadDetailFor(linkedId);
    }
  }, [loadDetailFor]);

  const restoreStoredSession = useCallback(async () => {
    const storedId = window.localStorage.getItem(SESSION_KEY);
    if (!storedId) return;
    try {
      const existing = await api.getSession(storedId);
      setSession(existing);
      if (existing.language) {
        setLanguageState(existing.language);
        window.localStorage.setItem(LANGUAGE_KEY, existing.language);
      }
      if (existing.business_id) {
        const loaded = await loadDetailFor(existing.business_id);
        if (loaded?.business.latest_application_id) {
          try {
            setDraft(await api.getDraft(loaded.business.latest_application_id));
          } catch {
            setDraft(null);
          }
        }
        if (loaded?.business.latest_case_id) {
          try {
            setReport(await api.getReadinessReport(loaded.business.latest_case_id));
          } catch {
            setReport(null);
          }
        }
      }
    } catch {
      window.localStorage.removeItem(SESSION_KEY);
    }
  }, [loadDetailFor]);

  useEffect(() => {
    let active = true;
    (async () => {
      await loadStatic();
      if (active) await restoreStoredSession();
      if (active) setBooting(false);
    })();
    return () => {
      active = false;
      if (toastTimer.current) window.clearTimeout(toastTimer.current);
    };
  }, [loadStatic, restoreStoredSession]);

  const bootDemo = useCallback(async (lang?: LanguageCode) => {
    const useLang = lang ?? language;
    setBusy("session");
    try {
      const created = await api.createDemoSession(useLang);
      await activateSession(created, created.business_id);
      notify("Synthetic VoltForge demo workspace is ready.", "success");
    } catch (error) {
      notify(getErrorMessage(error), "error");
      throw error;
    } finally {
      setBusy(null);
    }
  }, [activateSession, language, notify]);

  const bootBlank = useCallback(async (lang?: LanguageCode, mode: "voice" | "text" = "text") => {
    const useLang = lang ?? language;
    setBusy("session");
    try {
      const created = await api.createSession(useLang, mode, "blank");
      const business = await api.createBusiness({
        name: "My EV charging business (new profile)",
        session_id: created.id,
        is_synthetic: false,
      });
      await activateSession(created, business.business.id);
      notify("New blank workspace created. Add your business details to start.", "success");
    } catch (error) {
      notify(getErrorMessage(error), "error");
      throw error;
    } finally {
      setBusy(null);
    }
  }, [activateSession, language, notify]);

  const resetWorkspace = useCallback(() => {
    window.localStorage.removeItem(SESSION_KEY);
    setSession(null);
    setDetail(null);
    setRoute(null);
    setChecklist(null);
    setDraft(null);
    setReport(null);
    notify("Workspace cleared from this browser.", "info");
  }, [notify]);

  const businessId = detail?.business.id ?? session?.business_id ?? null;

  const refreshDetail = useCallback(async (): Promise<BusinessDetail | null> => {
    if (!businessId) return null;
    try {
      return await loadDetailFor(businessId);
    } catch (error) {
      notify(getErrorMessage(error), "error");
      return null;
    }
  }, [businessId, loadDetailFor, notify]);

  const refreshChecklist = useCallback(async (): Promise<DocumentChecklist | null> => {
    if (!businessId) return null;
    return loadChecklistFor(businessId);
  }, [businessId, loadChecklistFor]);

  const refreshAll = useCallback(async () => {
    setBusy("refresh");
    try {
      await loadStatic();
      if (businessId) {
        const loaded = await loadDetailFor(businessId);
        if (loaded?.business.latest_application_id) {
          try {
            setDraft(await api.getDraft(loaded.business.latest_application_id));
          } catch {
            // no draft yet
          }
        }
        if (loaded?.business.latest_case_id) {
          try {
            setReport(await api.getReadinessReport(loaded.business.latest_case_id));
          } catch {
            // no report yet
          }
        }
      }
    } finally {
      setBusy(null);
    }
  }, [businessId, loadDetailFor, loadStatic]);

  const setLanguage = useCallback(async (next: LanguageCode) => {
    setLanguageState(next);
    window.localStorage.setItem(LANGUAGE_KEY, next);
    if (session) {
      try {
        const updated = await api.updateSession(session.id, { language: next });
        setSession((previous) => (previous ? { ...previous, ...updated, business_id: previous.business_id } : previous));
      } catch (error) {
        notify(getErrorMessage(error), "error");
      }
    }
  }, [notify, session]);

  const saveProfile = useCallback(async (data: Record<string, unknown>): Promise<BusinessDetail> => {
    if (!businessId) throw new Error("No business profile is loaded.");
    const updated = await api.patchBusiness(businessId, data);
    setDetail(updated);
    setRoute(updated.route_preview);
    void loadChecklistFor(businessId);
    return updated;
  }, [businessId, loadChecklistFor]);

  const acceptDeclaration = useCallback(async (accepted: boolean, place?: string | null): Promise<BusinessDetail> => {
    if (!businessId) throw new Error("No business profile is loaded.");
    const updated = await api.acceptDeclaration(businessId, accepted, place);
    setDetail(updated);
    setRoute(updated.route_preview);
    return updated;
  }, [businessId]);

  const runRoute = useCallback(async (): Promise<RouteResult> => {
    if (!businessId) throw new Error("No business profile is loaded.");
    const result = await api.evaluateRoute(businessId);
    setRoute(result);
    setDetail((previous) => (previous ? { ...previous, route_preview: result } : previous));
    return result;
  }, [businessId]);

  const runDraft = useCallback(async (): Promise<DraftOut> => {
    if (!businessId) throw new Error("No business profile is loaded.");
    const result = await api.generateDraft(businessId);
    setDraft(result);
    void refreshDetail();
    return result;
  }, [businessId, refreshDetail]);

  const runReadiness = useCallback(async (): Promise<ReadinessReport> => {
    if (!businessId) throw new Error("No business profile is loaded.");
    const result = await api.evaluateReadiness(businessId);
    setReport(result);
    void refreshDetail();
    return result;
  }, [businessId, refreshDetail]);

  const uploadFile = useCallback(async (file: File, requirementCode?: string | null): Promise<DocumentOut> => {
    if (!businessId) throw new Error("No business profile is loaded.");
    const doc = await api.uploadDocument(businessId, file, requirementCode);
    await loadChecklistFor(businessId);
    return doc;
  }, [businessId, loadChecklistFor]);

  const extractDocument = useCallback(async (documentId: string): Promise<DocumentOut> => {
    const doc = await api.extractDocument(documentId);
    if (businessId) await loadChecklistFor(businessId);
    return doc;
  }, [businessId, loadChecklistFor]);

  const confirmDocument = useCallback(async (documentId: string, fieldKeys: string[], corrections: Record<string, string> = {}): Promise<DocumentOut> => {
    const doc = await api.validateDocument(documentId, fieldKeys, corrections);
    if (businessId) await loadChecklistFor(businessId);
    return doc;
  }, [businessId, loadChecklistFor]);

  const generateSamples = useCallback(async (includeD1 = false): Promise<SampleDocumentsResponse> => {
    if (!businessId) throw new Error("No business profile is loaded.");
    const result = await api.generateSampleDocuments(businessId, includeD1);
    setChecklist(result.checklist);
    return result;
  }, [businessId]);

  const sendMessage = useCallback(async (content: string): Promise<MessageReply> => {
    if (!session) throw new Error("No session is active.");
    const result = await api.sendMessage(session.id, content, language);
    if (result.language && result.language !== language) {
      setLanguageState(result.language);
      window.localStorage.setItem(LANGUAGE_KEY, result.language);
      setSession((previous) => (previous ? { ...previous, language: result.language } : previous));
    }
    void refreshDetail();
    void refreshChecklist();
    return result;
  }, [language, refreshChecklist, refreshDetail, session]);

  const loadTranscript = useCallback(async (): Promise<TranscriptEntry[]> => {
    if (!session) return [];
    try {
      return await api.getTranscript(session.id);
    } catch {
      return [];
    }
  }, [session]);

  const value = useMemo<AppContextValue>(() => ({
    booting, busy, config, voiceConfig, requirements, sourcesPayload, session, detail, route, checklist, draft, report,
    language, toast, notify, clearToast, setLanguage, bootDemo, bootBlank, resetWorkspace, refreshAll, refreshDetail,
    refreshChecklist, saveProfile, acceptDeclaration, runRoute, runDraft, runReadiness, uploadFile, extractDocument,
    confirmDocument, generateSamples, sendMessage, loadTranscript, setDraft, setReport, setRoute,
  }), [
    booting, busy, config, voiceConfig, requirements, sourcesPayload, session, detail, route, checklist, draft, report,
    language, toast, notify, clearToast, setLanguage, bootDemo, bootBlank, resetWorkspace, refreshAll, refreshDetail,
    refreshChecklist, saveProfile, acceptDeclaration, runRoute, runDraft, runReadiness, uploadFile, extractDocument,
    confirmDocument, generateSamples, sendMessage, loadTranscript,
  ]);

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp(): AppContextValue {
  const context = useContext(AppContext);
  if (!context) throw new Error("useApp must be used inside AppProvider.");
  return context;
}
