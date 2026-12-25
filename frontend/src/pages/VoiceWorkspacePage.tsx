import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  CheckCircle2,
  FileText,
  Keyboard,
  Loader2,
  MessageSquareText,
  Mic,
  RefreshCw,
  Send,
  ShieldCheck,
  Sparkles,
  User,
} from "lucide-react";
import { VoiceOrb } from "../components/VoiceOrb";
import { LanguageSelector } from "../components/LanguageSelector";
import { useSarvamVoice } from "../hooks/useSarvamVoice";
import { useApp } from "../context/AppContext";
import { getErrorMessage } from "../services/api";
import {
  Callout,
  DocStatusBadge,
  InlineSpinner,
  MiniDocCard,
  NotApprovalNote,
  PageHeader,
  RouteOutcomeBadge,
  ScoreRing,
  SyntheticBadge,
} from "../components/ui";
import { languageOption, type TranscriptEntry } from "../types";

export function VoiceWorkspacePage() {
  const {
    voiceConfig, config, session, detail, route, checklist, language, setLanguage, sendMessage, loadTranscript,
    refreshDetail, refreshChecklist, generateSamples, notify, busy,
  } = useApp();
  const [consent, setConsent] = useState(false);
  const [persisted, setPersisted] = useState<TranscriptEntry[]>([]);
  const [transcriptLoading, setTranscriptLoading] = useState(true);
  const [textInput, setTextInput] = useState("");
  const [sendingText, setSendingText] = useState(false);
  const [samplesBusy, setSamplesBusy] = useState(false);
  const transcriptEndRef = useRef<HTMLDivElement>(null);

  const businessId = detail?.business.id ?? null;
  const availableVoice = voiceConfig && voiceConfig.available ? voiceConfig : null;
  const missingVoiceVars = voiceConfig && !voiceConfig.available ? voiceConfig.missing_variables : [];

  const refreshTranscript = useCallback(async () => {
    setTranscriptLoading(true);
    const entries = await loadTranscript();
    setPersisted(entries);
    setTranscriptLoading(false);
  }, [loadTranscript]);

  useEffect(() => {
    void refreshTranscript();
  }, [refreshTranscript, session?.id]);

  const handleVoiceRefresh = useCallback(() => {
    void refreshDetail();
    void refreshChecklist();
  }, [refreshChecklist, refreshDetail]);

  const voice = useSarvamVoice({
    voiceConfig: availableVoice,
    session,
    businessId,
    language,
    onBusinessRefresh: handleVoiceRefresh,
  });

  const voiceActive = voice.uiState !== "idle" && voice.uiState !== "error";
  const showLive = voiceActive || (voice.liveEntries.length > 0 && voice.connected);

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [persisted.length, voice.liveEntries.length, voice.streamingText, textInput]);

  const handleStart = async () => {
    if (!consent) {
      notify("Tick the microphone consent box before starting a voice session.", "info");
      return;
    }
    if (!availableVoice) {
      notify("Live voice is not configured on this backend. Use the text guide instead.", "info");
      return;
    }
    await voice.start();
  };

  const handleStop = async () => {
    await voice.stop();
    window.setTimeout(() => {
      void refreshTranscript();
      void refreshDetail();
    }, 300);
  };

  const submitText = async (raw?: string) => {
    const content = (raw ?? textInput).trim();
    if (!content || sendingText) return;
    setSendingText(true);
    try {
      const reply = await sendMessage(content);
      setPersisted(reply.transcript ?? []);
      setTextInput("");
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setSendingText(false);
    }
  };

  const addSamples = async () => {
    setSamplesBusy(true);
    try {
      const result = await generateSamples(false);
      notify(
        `Added ${result.created.length} synthetic samples. Open Document Centre to review and confirm the extracted fields.`,
        "success",
      );
    } catch (error) {
      notify(getErrorMessage(error), "error");
    } finally {
      setSamplesBusy(false);
    }
  };

  const nextMissing = detail?.missing_fields?.[0];
  const nextRouteFact = route?.missing_facts?.[0];
  const progress = detail?.application_progress;
  const percent = progress?.percent ?? 0;

  const entriesToShow: { id: string; role: "user" | "bot" | "system"; text: string; source?: string; language?: string }[] = showLive
    ? voice.liveEntries.map((entry) => ({ id: entry.id, role: entry.role, text: entry.text, source: "voice" }))
    : persisted.map((entry) => ({
        id: entry.id,
        role: entry.role,
        text: entry.content,
        source: entry.source,
        language: entry.language,
      }));

  return (
    <>
      <PageHeader
        eyebrow="Voice-first workspace"
        title={detail?.business.is_synthetic ? "Talk to RAASTA about VoltForge." : "Talk to RAASTA about your project."}
        description={
          <>
            Use a live Sarvam voice session, or type in the text fallback. RAASTA asks one question at a time, saves confirmed answers
            to the business profile and never submits anything to MSEDCL.
          </>
        }
        actions={
          <>
            {detail?.business.is_synthetic && <SyntheticBadge />}
            <LanguageSelector value={language} onChange={(next) => void setLanguage(next)} />
            <Link to="/demo" className="btn-secondary !py-2 text-xs">
              <Sparkles className="h-3.5 w-3.5" /> Demo guide
            </Link>
          </>
        }
      />

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.36fr)_minmax(320px,0.64fr)]">
        <div className="min-w-0 space-y-6">
          {/* Voice stage */}
          <section className="card relative overflow-hidden">
            <div className="paper-grid border-b border-ink-100 bg-gradient-to-b from-sand-50 to-white px-5 pb-8 pt-6 sm:px-8">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="eyebrow">Live Sarvam voice agent</p>
                  <h2 className="mt-1 font-display text-2xl font-semibold text-ink-950">Your voice is the interface.</h2>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10.5px] font-bold uppercase tracking-[0.12em] ${
                      voice.error
                        ? "border-rose-500/25 bg-rose-50 text-rose-600"
                        : voiceActive
                          ? "border-teal-200 bg-teal-50 text-teal-700"
                          : "border-ink-200 bg-ink-50 text-ink-500"
                    }`}
                  >
                    <span className={`h-1.5 w-1.5 rounded-full ${voiceActive ? "animate-pulse bg-teal-500" : voice.error ? "bg-rose-500" : "bg-ink-400"}`} />
                    {voice.error ? "Voice error" : voiceActive ? "Session active" : "Not connected"}
                  </span>
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-ink-200 bg-white px-2.5 py-1 text-[10.5px] font-semibold text-ink-600">
                    <Mic className="h-3 w-3 text-teal-600" /> {voiceActive ? (voice.muted ? "Mic muted" : "Mic on") : "Mic off"}
                  </span>
                </div>
              </div>

              <div className="mt-4 flex flex-col items-center">
                <VoiceOrb
                  state={voice.uiState}
                  muted={voice.muted}
                  canStart={Boolean(availableVoice && session && consent) && busy !== "session"}
                  connected={voice.connected}
                  onStart={() => void handleStart()}
                  onStop={() => void handleStop()}
                  onToggleMute={voice.toggleMute}
                />

                {voice.error && (
                  <Callout tone="danger" title="Voice could not connect" className="mt-5 w-full max-w-xl">
                    <p>{voice.error}</p>
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <button type="button" onClick={voice.clearError} className="btn-secondary !py-1.5 !text-xs">
                        Dismiss
                      </button>
                      <a href="#text-fallback" className="btn-ghost !py-1.5 !text-xs">
                        Use text fallback <ArrowRight className="h-3.5 w-3.5" />
                      </a>
                    </div>
                  </Callout>
                )}

                {!availableVoice && (
                  <div className="mt-5 w-full max-w-xl rounded-2xl border border-saffron-200 bg-saffron-100/60 px-4 py-3.5 text-[13px] leading-relaxed text-saffron-700">
                    <p className="flex items-center gap-2 font-semibold">
                      <AlertTriangle className="h-4 w-4 shrink-0" /> Live voice needs Sarvam credentials on the backend
                    </p>
                    <p className="mt-1.5">
                      Set these variables in <code className="rounded bg-white/70 px-1 py-0.5 font-mono text-[11px]">backend/.env</code> and
                      restart the backend. The API key stays on the server and never reaches this page.
                    </p>
                    {missingVoiceVars.length > 0 && (
                      <div className="mt-2.5 flex flex-wrap gap-1.5">
                        {missingVoiceVars.map((name) => (
                          <span key={name} className="rounded-md border border-saffron-300/80 bg-white/70 px-2 py-0.5 font-mono text-[10.5px] font-semibold">
                            {name}
                          </span>
                        ))}
                      </div>
                    )}
                    <p className="mt-2.5">
                      You can still complete the full workflow now with the text fallback below. The voice button activates only when a
                      committed Sarvam agent is configured.
                    </p>
                  </div>
                )}

                {availableVoice && voice.uiState === "idle" && (
                  <div className="mt-6 w-full max-w-xl space-y-3">
                    <label className="flex cursor-pointer items-start gap-3 rounded-2xl border border-ink-200 bg-white px-4 py-3 text-[13px] leading-relaxed text-ink-700 shadow-sm transition hover:border-teal-200">
                      <input
                        type="checkbox"
                        checked={consent}
                        onChange={(event) => setConsent(event.target.checked)}
                        className="mt-0.5 h-4 w-4 rounded border-ink-300 text-teal-600 focus:ring-teal-500"
                      />
                      <span>
                        <strong className="font-semibold text-ink-900">I agree to microphone access for this voice session.</strong>{" "}
                        My speech is sent to Sarvam through the backend signed-session proxy. I can mute or end the conversation at any
                        time.
                      </span>
                    </label>
                    {!consent && (
                      <p className="text-center text-[11.5px] text-ink-500">
                        The microphone is off until you tick consent and start the session.
                      </p>
                    )}
                  </div>
                )}

                {availableVoice && (
                  <div className="mt-4 flex flex-wrap items-center justify-center gap-x-4 gap-y-1 text-[11px] text-ink-500">
                    <span className="inline-flex items-center gap-1.5"><ShieldCheck className="h-3.5 w-3.5 text-teal-600" /> Signed URL proxy: {availableVoice.proxy_base}</span>
                    <span>Language: {languageOption(language).native}</span>
                    {availableVoice.agent_version && <span>Agent version: {availableVoice.agent_version}</span>}
                  </div>
                )}
              </div>
            </div>

            <div className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-8">
              <p className="text-[11.5px] leading-relaxed text-ink-500">
                RAASTA identifies itself as an AI assistant. It never claims to be a government officer, never guarantees approval and
                never accepts the official declaration for you.
              </p>
              {availableVoice && !voiceActive && (
                <Link to="/documents" className="btn-ghost shrink-0 !py-1.5 !text-xs">
                  <FileText className="h-3.5 w-3.5" /> Check documents
                </Link>
              )}
            </div>
          </section>

          {/* Transcript */}
          <section className="card overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-ink-100 px-5 py-4 sm:px-6">
              <div className="flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink-950 text-sand-50">
                  <MessageSquareText className="h-4 w-4" />
                </span>
                <div>
                  <h2 className="font-display text-xl font-semibold text-ink-950">
                    {showLive ? "Live voice transcript" : "Conversation history"}
                  </h2>
                  <p className="text-[11px] text-ink-500">
                    {showLive
                      ? "Transcripts appear as you and the agent speak. They are saved so you can resume."
                      : `${persisted.length} saved message${persisted.length === 1 ? "" : "s"} · text guide and voice sessions`}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {showLive && (
                  <span className="chip border border-teal-200 bg-teal-50 text-teal-700">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-teal-500" /> Sarvam live
                  </span>
                )}
                <button
                  type="button"
                  onClick={() => void refreshTranscript()}
                  disabled={transcriptLoading || showLive}
                  className="inline-flex h-8 w-8 items-center justify-center rounded-full border border-ink-200 text-ink-500 transition hover:bg-ink-50 disabled:opacity-40"
                  aria-label="Refresh transcript"
                  title="Refresh transcript"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${transcriptLoading ? "animate-spin" : ""}`} />
                </button>
              </div>
            </div>

            <div className="scroll-thin max-h-[430px] space-y-4 overflow-y-auto bg-sand-50/50 px-4 py-5 sm:px-6">
              {!showLive && transcriptLoading && (
                <div className="space-y-3">
                  <div className="skeleton h-16 w-2/3" />
                  <div className="skeleton ml-auto h-12 w-1/2" />
                  <div className="skeleton h-16 w-3/4" />
                </div>
              )}
              {!showLive && !transcriptLoading && entriesToShow.length === 0 && (
                <div className="py-8 text-center">
                  <Bot className="mx-auto h-8 w-8 text-ink-300" />
                  <p className="mt-2 text-sm font-semibold text-ink-700">No messages yet.</p>
                  <p className="mt-1 text-xs text-ink-500">Start a voice session or type a message below. The first question is already waiting.</p>
                </div>
              )}
              {entriesToShow.map((entry) => {
                if (entry.role === "system") return null;
                const isUser = entry.role === "user";
                return (
                  <div key={entry.id} className={`flex items-end gap-2.5 ${isUser ? "justify-end" : "justify-start"}`}>
                    {!isUser && (
                      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-ink-950 text-teal-300">
                        <Bot className="h-4 w-4" />
                      </span>
                    )}
                    <div className={`max-w-[86%] sm:max-w-[76%] ${isUser ? "items-end" : "items-start"} flex flex-col`}>
                      <div
                        className={`rounded-2xl px-4 py-3 text-[13.5px] leading-relaxed shadow-sm ${
                          isUser
                            ? "rounded-br-md bg-ink-950 text-sand-50"
                            : "rounded-bl-md border border-ink-200/80 bg-white text-ink-800"
                        }`}
                      >
                        {entry.text}
                      </div>
                      <div className={`mt-1 flex items-center gap-2 px-1 text-[10px] text-ink-400 ${isUser ? "flex-row-reverse" : ""}`}>
                        <span className="inline-flex items-center gap-1">
                          {isUser ? <User className="h-3 w-3" /> : <Bot className="h-3 w-3" />}
                          {isUser ? "You" : "RAASTA"}
                        </span>
                        {entry.source && <span className="uppercase tracking-wide">{entry.source.replace("_", " ")}</span>}
                      </div>
                    </div>
                    {isUser && (
                      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-teal-600 text-white">
                        <User className="h-4 w-4" />
                      </span>
                    )}
                  </div>
                );
              })}

              {showLive && voice.streamingText && (
                <div className="flex items-end gap-2.5">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-ink-950 text-teal-300">
                    <Bot className="h-3.5 w-3.5" />
                  </span>
                  <div className="max-w-[80%] rounded-2xl rounded-bl-md border border-teal-200 bg-white px-4 py-2.5 text-[13px] italic leading-relaxed text-ink-600 shadow-sm">
                    {voice.streamingText}
                  </div>
                </div>
              )}
              {showLive && voice.uiState === "speaking" && !voice.streamingText && (
                <div className="flex items-center gap-2.5 text-xs text-ink-500">
                  <span className="flex h-7 w-7 items-center justify-center rounded-full bg-ink-950 text-teal-300"><Bot className="h-3.5 w-3.5" /></span>
                  <span className="inline-flex items-center gap-1 rounded-full border border-saffron-200 bg-saffron-100 px-3 py-1.5 font-semibold text-saffron-700">
                    RAASTA is speaking…
                  </span>
                </div>
              )}
              {showLive && voice.uiState === "listening" && (
                <div className="flex justify-center">
                  <span className="inline-flex items-center gap-2 rounded-full border border-teal-200 bg-teal-50 px-3 py-1.5 text-[11px] font-semibold text-teal-700">
                    <Mic className="h-3.5 w-3.5 animate-pulse" /> Listening — speak naturally
                  </span>
                </div>
              )}
              <div ref={transcriptEndRef} />
            </div>
          </section>

          {/* Text fallback */}
          <section id="text-fallback" className="card scroll-mt-24 p-5 sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                  <Keyboard className="h-4 w-4" />
                </span>
                <div>
                  <h2 className="font-display text-xl font-semibold text-ink-950">Text fallback</h2>
                  <p className="text-[11px] text-ink-500">Same deterministic backend. Works without Sarvam credentials.</p>
                </div>
              </div>
              <span className="chip border border-ink-200 bg-ink-50 text-ink-600">
                <CheckCircle2 className="h-3 w-3 text-teal-600" /> Always available
              </span>
            </div>

            <form
              className="mt-4 flex flex-col gap-2.5 sm:flex-row"
              onSubmit={(event) => {
                event.preventDefault();
                void submitText();
              }}
            >
              <label htmlFor="text-fallback-input" className="sr-only">Message to RAASTA</label>
              <input
                id="text-fallback-input"
                className="input flex-1"
                value={textInput}
                onChange={(event) => setTextInput(event.target.value)}
                placeholder={voiceActive ? "End the voice session to use text fallback" : "Type in English, Hindi, Marathi or Hinglish…"}
                disabled={sendingText || voiceActive}
                maxLength={4000}
              />
              <button type="submit" className="btn-teal shrink-0" disabled={sendingText || voiceActive || !textInput.trim()}>
                {sendingText ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                Send
              </button>
            </form>

            <div className="mt-3 flex flex-wrap items-center gap-2">
              <span className="text-[11px] font-semibold text-ink-400">Try:</span>
              {["Speak in Marathi", "What is missing?", "Skip"].map((example) => (
                <button
                  key={example}
                  type="button"
                  disabled={sendingText || voiceActive}
                  onClick={() => void submitText(example)}
                  className="rounded-full border border-ink-200 bg-white px-3 py-1 text-[11.5px] font-medium text-ink-600 transition hover:border-teal-200 hover:bg-teal-50 disabled:opacity-40"
                >
                  {example}
                </button>
              ))}
            </div>
            <p className="mt-3 text-[11px] leading-relaxed text-ink-500">
              The text guide uses the same rules engine, saves confirmed answers to the same profile and refuses approval requests,
              prompt injection and out-of-scope journeys in the same way as the voice agent.
            </p>
          </section>
        </div>

        {/* Right rail */}
        <div className="min-w-0 space-y-5">
          <section className="card p-5">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="eyebrow">Profile progress</p>
                <h2 className="mt-1 font-display text-xl font-semibold text-ink-950">Application readiness</h2>
              </div>
              <ScoreRing percent={percent} size={76} stroke={7} sublabel="filled" />
            </div>
            <p className="mt-3 text-[12.5px] leading-relaxed text-ink-600">
              {progress?.display ?? "Progress loads with the profile."}
            </p>
            <div className="mt-4 flex items-center justify-between gap-2">
              <Link to="/profile" className="btn-secondary !py-2 text-xs">
                Edit profile <ArrowRight className="h-3.5 w-3.5" />
              </Link>
              <span className="text-[11px] text-ink-500">{detail?.business.name}</span>
            </div>
          </section>

          <section className="card p-5">
            <div className="flex items-center justify-between gap-2">
              <p className="eyebrow">Regulatory route</p>
              {route && <RouteOutcomeBadge outcome={route.outcome} label={route.outcome_label} />}
            </div>
            <p className="mt-2.5 font-display text-xl font-semibold leading-snug text-ink-950">
              {route?.title ?? "MSEDCL EV Charging Station New Connection"}
            </p>
            <p className="mt-2 text-[12.5px] leading-relaxed text-ink-600">{route?.summary}</p>
            <Link to="/route" className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-teal-700 hover:text-teal-600">
              See why this route was chosen <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </section>

          {(nextMissing || nextRouteFact) && (
            <section className="rounded-3xl border border-saffron-200 bg-saffron-100/60 p-5">
              <p className="eyebrow !text-saffron-700">Next question</p>
              <p className="mt-2 text-[14px] font-medium leading-relaxed text-ink-900">
                {nextRouteFact?.question ?? nextMissing?.question ?? "Review the missing details in your profile."}
              </p>
              {(nextMissing || nextRouteFact) && (
                <p className="mt-2 text-[11px] text-saffron-700">
                  {nextMissing ? nextMissing.label.replace(" *", "") : "Core route fact"} ·{" "}
                  {nextMissing?.display_value ?? "TO_BE_CONFIRMED"}
                </p>
              )}
              <Link to="/profile" className="btn-warn mt-3 !py-2 text-xs">
                Answer in profile <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </section>
          )}

          <section className="card p-5">
            <div className="flex items-center justify-between gap-2">
              <div>
                <p className="eyebrow">Document checklist</p>
                <h2 className="mt-1 font-display text-xl font-semibold text-ink-950">Four categories</h2>
              </div>
              <Link to="/documents" className="text-xs font-semibold text-teal-700 hover:text-teal-600">Open →</Link>
            </div>
            <div className="mt-3 space-y-2">
              {checklist ? (
                checklist.cards.map((card) => <MiniDocCard key={card.code} card={card} />)
              ) : (
                <div className="space-y-2">
                  <div className="skeleton h-11 w-full" />
                  <div className="skeleton h-11 w-full" />
                  <div className="skeleton h-11 w-full" />
                  <div className="skeleton h-11 w-full" />
                </div>
              )}
            </div>
            {checklist && (
              <p className="mt-3 text-[11px] leading-relaxed text-ink-500">
                Occupancy proof, one identity proof and the undertaking are needed for the application. The D-1 test report is listed as
                required before connection release.
              </p>
            )}
          </section>

          {detail?.business.is_synthetic && (
            <section className="rounded-3xl border border-ink-200 bg-ink-950 p-5 text-sand-50">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-saffron-300" />
                <p className="text-[10.5px] font-bold uppercase tracking-[0.16em] text-saffron-200">Demo shortcuts</p>
              </div>
              <h2 className="mt-2 font-display text-xl font-semibold">Move faster with synthetic samples</h2>
              <p className="mt-1.5 text-[12px] leading-relaxed text-ink-200">
                Generate three watermarked sample PDFs for occupancy, identity and undertaking. They are read by OCR but stay
                unconfirmed until you review them.
              </p>
              <button type="button" onClick={() => void addSamples()} disabled={samplesBusy} className="btn-teal mt-3 w-full !py-2.5 text-xs">
                {samplesBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileText className="h-4 w-4" />}
                Add 3 synthetic sample documents
              </button>
              <Link to="/documents" className="mt-2 inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-white/15 px-4 py-2 text-xs font-semibold text-ink-200 transition hover:bg-white/10">
                Go to Document Centre <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </section>
          )}

          <section className="rounded-3xl border border-ink-200/70 bg-white p-5">
            <p className="flex items-center gap-2 text-xs font-semibold text-ink-800">
              <ShieldCheck className="h-4 w-4 text-teal-600" /> Privacy notice
            </p>
            <p className="mt-2 text-[11.5px] leading-relaxed text-ink-500">
              {config?.privacy_notice ??
                "RAASTA stores the profile, transcripts and uploaded documents on this server for the demo. Use synthetic data. Do not upload real identity documents."}
            </p>
            <div className="mt-3">
              <NotApprovalNote />
            </div>
          </section>

          {session && (
            <p className="px-1 text-center text-[10.5px] text-ink-400">
              Session {session.id.slice(0, 8)} · {session.mode} mode · {languageOption(session.language).label}
            </p>
          )}
        </div>
      </div>
    </>
  );
}
