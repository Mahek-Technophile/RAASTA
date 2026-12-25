import { AudioLines, Mic, MicOff, PhoneOff, Radio, RefreshCw } from "lucide-react";
import type { VoiceUiState } from "../hooks/useSarvamVoice";

interface VoiceOrbProps {
  state: VoiceUiState;
  muted: boolean;
  canStart: boolean;
  connected: boolean;
  onStart: () => void;
  onStop: () => void;
  onToggleMute: () => void;
}

const STATE_COPY: Record<VoiceUiState, { title: string; detail: string }> = {
  idle: { title: "Voice is not connected", detail: "Press the circle to start a live Sarvam voice session." },
  connecting: { title: "Connecting to Sarvam…", detail: "Requesting a secure signed session through the RAASTA backend." },
  connected: { title: "Connected", detail: "Sarvam is preparing the agent. The microphone starts shortly." },
  listening: { title: "Listening to you", detail: "Speak naturally in English, Hindi, Marathi or a mix." },
  speaking: { title: "RAASTA is speaking", detail: "You can interrupt at any time by speaking." },
  error: { title: "Voice session could not start", detail: "Read the message below, or use the text guide." },
};

export function VoiceOrb({ state, muted, canStart, connected, onStart, onStop, onToggleMute }: VoiceOrbProps) {
  const copy = STATE_COPY[state];
  const active = state !== "idle" && state !== "error";
  const isListening = state === "listening" && !muted;
  const isSpeaking = state === "speaking";
  const isConnecting = state === "connecting" || state === "connected";

  const coreClasses = [
    "relative z-10 flex h-36 w-36 items-center justify-center rounded-full text-white shadow-2xl transition-all duration-500 sm:h-44 sm:w-44",
    state === "idle" || state === "error"
      ? "bg-gradient-to-br from-ink-900 via-ink-800 to-teal-700 shadow-ink-950/30 hover:scale-[1.03]"
      : isSpeaking
        ? "bg-gradient-to-br from-saffron-500 via-saffron-600 to-saffron-700 shadow-saffron-500/35"
        : "bg-gradient-to-br from-teal-500 via-teal-600 to-ink-800 shadow-teal-600/35",
    muted && active ? "grayscale-[0.25]" : "",
  ].join(" ");

  return (
    <div className="flex flex-col items-center">
      <div className="relative flex h-64 w-64 items-center justify-center sm:h-72 sm:w-72">
        <div className="absolute inset-0 rounded-full border border-ink-200/70" />
        <div className="absolute inset-5 rounded-full border border-dashed border-ink-200/80" />
        <div className="absolute inset-10 rounded-full bg-white shadow-inner" />

        {(isListening || isSpeaking) && (
          <>
            <span
              className={`absolute inset-1 rounded-full border-2 ${
                isSpeaking ? "border-saffron-400/60" : "border-teal-400/60"
              } animate-pulse-ring`}
            />
            <span
              className={`absolute inset-1 rounded-full border ${
                isSpeaking ? "border-saffron-400/40" : "border-teal-400/40"
              } animate-pulse-ring [animation-delay:0.8s]`}
            />
          </>
        )}

        {isSpeaking ? (
          <div className="pointer-events-none absolute inset-0 z-20 flex items-center justify-center gap-1.5" aria-hidden="true">
            {[0.2, 0.45, 0.7, 0.95, 0.65, 0.85, 0.4, 0.75, 0.3].map((delay, index) => (
              <span
                key={index}
                className="h-9 w-1.5 origin-center animate-bar-dance rounded-full bg-white/90"
                style={{ animationDelay: `${delay}s` }}
              />
            ))}
          </div>
        ) : (
          <div className="pointer-events-none absolute inset-0 z-20 flex items-center justify-center">
            {isConnecting ? (
              <RefreshCw className="h-12 w-12 animate-spin text-white/90" strokeWidth={1.6} />
            ) : muted && active ? (
              <MicOff className="h-12 w-12 text-white/90" strokeWidth={1.6} />
            ) : (
              <Mic className="h-12 w-12 text-white/95" strokeWidth={1.5} />
            )}
          </div>
        )}

        {!active ? (
          <button
            type="button"
            onClick={onStart}
            disabled={!canStart}
            className={`${coreClasses} disabled:cursor-not-allowed disabled:opacity-50`}
            aria-label="Start voice session"
          >
            <span className="sr-only">Start voice session</span>
          </button>
        ) : (
          <button
            type="button"
            onClick={onStop}
            className="absolute inset-0 z-30 rounded-full"
            aria-label={connected ? "End voice session" : "Cancel voice connection"}
          >
            <span className="sr-only">{connected ? "End voice session" : "Cancel voice connection"}</span>
          </button>
        )}
      </div>

      <div className="mt-5 flex items-center gap-2">
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-bold uppercase tracking-[0.12em] ${
            state === "error"
              ? "border-rose-500/25 bg-rose-50 text-rose-600"
              : state === "listening"
                ? "border-teal-200 bg-teal-50 text-teal-700"
                : state === "speaking"
                  ? "border-saffron-200 bg-saffron-100 text-saffron-700"
                  : state === "connecting" || state === "connected"
                    ? "border-sky-200 bg-sky-50 text-sky-700"
                    : "border-ink-200 bg-ink-50 text-ink-600"
          }`}
        >
          {state === "speaking" ? (
            <AudioLines className="h-3 w-3" />
          ) : (
            <Radio className={`h-3 w-3 ${isListening ? "animate-pulse" : ""}`} />
          )}
          {state === "idle"
            ? "Offline"
            : state === "connecting"
              ? "Connecting"
              : state === "connected"
                ? "Connected"
                : state === "listening"
                  ? "Listening"
                  : state === "speaking"
                    ? "Speaking"
                    : "Error"}
        </span>
        {muted && active && (
          <span className="inline-flex items-center gap-1 rounded-full border border-saffron-200 bg-saffron-100 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.12em] text-saffron-700">
            <MicOff className="h-3 w-3" /> Muted
          </span>
        )}
      </div>

      <h3 className="mt-3 font-display text-[26px] font-semibold text-ink-950">{copy.title}</h3>
      <p className="mt-1 max-w-sm text-sm leading-relaxed text-ink-500">{copy.detail}</p>

      {active && (
        <div className="mt-5 flex flex-wrap items-center justify-center gap-2.5 no-print">
          <button type="button" onClick={onToggleMute} className="btn-secondary" disabled={!connected}>
            {muted ? <Mic className="h-4 w-4" /> : <MicOff className="h-4 w-4" />}
            {muted ? "Unmute" : "Mute"}
          </button>
          <button type="button" onClick={onStop} className="btn-danger">
            <PhoneOff className="h-4 w-4" />
            End conversation
          </button>
        </div>
      )}
    </div>
  );
}
