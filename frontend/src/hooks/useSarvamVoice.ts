import { useCallback, useEffect, useRef, useState } from "react";
import {
  AgentState,
  BrowserAudioInterface,
  ConversationAgent,
  InteractionType,
  type ServerTextChunkMsg,
  type ServerTextMsgType,
} from "@sarvam/voice-agents-sdk/browser";
import { api, getErrorMessage } from "../services/api";
import { languageOption, type LanguageCode, type SessionInfo, type VoiceConfigAvailable } from "../types";

export interface LiveTranscriptEntry {
  id: string;
  role: "user" | "bot";
  text: string;
  language?: string;
  at: string;
}

export type VoiceUiState = "idle" | "connecting" | "connected" | "listening" | "speaking" | "error";

interface UseSarvamVoiceOptions {
  voiceConfig: VoiceConfigAvailable | null;
  session: SessionInfo | null;
  businessId: string | null;
  language: LanguageCode;
  onBusinessRefresh?: () => void;
}

const STATE_MAP: Record<string, VoiceUiState> = {
  [AgentState.IDLE]: "idle",
  [AgentState.CONNECTING]: "connecting",
  [AgentState.CONNECTED]: "connected",
  [AgentState.LISTENING]: "listening",
  [AgentState.SPEAKING]: "speaking",
  [AgentState.ERROR]: "error",
};

export function useSarvamVoice({ voiceConfig, session, businessId, language, onBusinessRefresh }: UseSarvamVoiceOptions) {
  const [uiState, setUiState] = useState<VoiceUiState>("idle");
  const [connected, setConnected] = useState(false);
  const [muted, setMuted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [liveEntries, setLiveEntries] = useState<LiveTranscriptEntry[]>([]);
  const [streamingText, setStreamingText] = useState("");
  const agentRef = useRef<ConversationAgent | null>(null);
  const audioRef = useRef<BrowserAudioInterface | null>(null);
  const mountedRef = useRef(true);
  const refreshRef = useRef(onBusinessRefresh);
  refreshRef.current = onBusinessRefresh;
  const sessionRef = useRef(session);
  sessionRef.current = session;
  const languageRef = useRef(language);
  languageRef.current = language;

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      const agent = agentRef.current;
      agentRef.current = null;
      if (agent) {
        void agent.stop().catch(() => undefined);
      }
      audioRef.current = null;
    };
  }, []);

  // Stop an active call if the workspace/session changes.
  useEffect(() => {
    const agent = agentRef.current;
    if (!agent) return;
    agentRef.current = null;
    audioRef.current = null;
    void agent.stop().catch(() => undefined);
    setConnected(false);
    setMuted(false);
    setUiState("idle");
    setLiveEntries([]);
    setStreamingText("");
  }, [session?.id]);

  const pushEntry = useCallback((role: "user" | "bot", text: string) => {
    const cleaned = text.trim();
    if (!cleaned) return;
    if (!mountedRef.current) return;
    setLiveEntries((previous) => {
      const last = previous[previous.length - 1];
      if (last && last.role === role && last.text === cleaned) return previous;
      return [
        ...previous,
        {
          id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
          role,
          text: cleaned,
          language: languageRef.current,
          at: new Date().toISOString(),
        },
      ];
    });
  }, []);

  const persistEntry = useCallback(async (role: "user" | "bot", content: string, interactionId?: string | null) => {
    const currentSession = sessionRef.current;
    if (!currentSession) return;
    try {
      await api.appendTranscript(currentSession.id, {
        role,
        content,
        language: languageRef.current,
        interaction_id: interactionId ?? null,
        source: "sarvam",
      });
    } catch {
      // Transcript persistence is best-effort and must never break the live call.
    }
  }, []);

  const start = useCallback(async () => {
    if (!voiceConfig) {
      setError("Sarvam voice is not configured on the backend.");
      setUiState("error");
      return;
    }
    if (!session) {
      setError("Open a workspace before starting a voice session.");
      setUiState("error");
      return;
    }
    if (agentRef.current) return;
    setError(null);
    setStreamingText("");
    setLiveEntries([]);
    setUiState("connecting");

    try {
      const audioInterface = new BrowserAudioInterface();
      const config = {
        user_identifier_type: "custom",
        user_identifier: session.user_identifier || "raasta-web-user",
        org_id: voiceConfig.org_id,
        workspace_id: voiceConfig.workspace_id,
        app_id: voiceConfig.app_id,
        ...(voiceConfig.agent_version ? { version: voiceConfig.agent_version } : {}),
        interaction_type: InteractionType.CALL,
        input_sample_rate: 16000 as const,
        output_sample_rate: 16000 as const,
        initial_language_name: languageOption(languageRef.current).sarvamName,
        agent_variables: {
          business_id: businessId ?? "",
          session_id: session.id,
          raasta_tool_base_url: `${window.location.origin}/api/tools`,
        },
      } as ConstructorParameters<typeof ConversationAgent>[0]["config"];

      const agent = new ConversationAgent({
        apiKey: "",
        platform: "browser",
        baseUrl: voiceConfig.proxy_base || "/api/sarvam/",
        audioInterface,
        config,
        transcriptCallback: async (msg) => {
          const role = String(msg.role) === "user" ? "user" : "bot";
          const text = (msg.content ?? "").trim();
          if (!text) return;
          pushEntry(role, text);
          if (role === "bot") setStreamingText("");
          void persistEntry(role, text, agent.getInteractionId?.() ?? null);
          if (role === "bot") {
            // Tool calls may have updated backend state; pull it without blocking the voice loop.
            window.setTimeout(() => refreshRef.current?.(), 350);
          }
        },
        textCallback: async (msg: ServerTextMsgType | ServerTextChunkMsg) => {
          if (!msg || typeof msg.text !== "string") return;
          if (!msg.text) return;
          setStreamingText((previous) => (previous + msg.text).slice(-2000));
        },
        stateCallback: (newState) => {
          if (!mountedRef.current) return;
          setUiState(STATE_MAP[String(newState)] ?? "connected");
        },
        eventCallback: async (event) => {
          if (event.type === "server.event.user_interrupt") {
            setStreamingText("");
          }
          if (event.type === "server.action.interaction_end") {
            setConnected(false);
          }
        },
        startCallback: async () => {
          if (mountedRef.current) setConnected(true);
        },
        endCallback: async () => {
          if (!mountedRef.current) return;
          setConnected(false);
          setMuted(false);
          setStreamingText("");
          if (agentRef.current === agent) {
            agentRef.current = null;
            audioRef.current = null;
            setUiState("idle");
          }
        },
      });

      agentRef.current = agent;
      audioRef.current = audioInterface;
      await agent.start();
      const ok = await agent.waitForConnect(15);
      if (!ok) {
        await agent.stop().catch(() => undefined);
        if (agentRef.current === agent) {
          agentRef.current = null;
          audioRef.current = null;
        }
        throw new Error("Voice connection timed out. Check your network and the Sarvam dashboard settings, then try again.");
      }
      if (mountedRef.current) setConnected(true);
    } catch (caught) {
      const message = getErrorMessage(caught);
      if (mountedRef.current) {
        setError(message);
        setUiState("error");
        setConnected(false);
      }
      const agent = agentRef.current;
      agentRef.current = null;
      audioRef.current = null;
      if (agent) void agent.stop().catch(() => undefined);
    }
  }, [businessId, persistEntry, pushEntry, session, voiceConfig]);

  const stop = useCallback(async () => {
    const agent = agentRef.current;
    agentRef.current = null;
    audioRef.current = null;
    if (agent) {
      try {
        await agent.stop();
      } catch {
        // The session may already be closed by Sarvam.
      }
    }
    setConnected(false);
    setMuted(false);
    setStreamingText("");
    setUiState((previous) => (previous === "error" ? "error" : "idle"));
  }, []);

  const toggleMute = useCallback(() => {
    const agent = agentRef.current;
    if (!agent) return;
    try {
      if (agent.isMuted()) {
        agent.unmute();
        setMuted(false);
      } else {
        agent.mute();
        setMuted(true);
      }
    } catch {
      // Ignore mute errors when a session is closing.
    }
  }, []);

  const clearError = useCallback(() => {
    setError(null);
    setUiState((previous) => (previous === "error" ? "idle" : previous));
  }, []);

  return { start, stop, toggleMute, clearError, uiState, connected, muted, error, liveEntries, streamingText };
}
