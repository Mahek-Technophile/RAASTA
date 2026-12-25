import { useState } from "react";
import { FlaskConical, FolderPlus, Loader2, Sparkles } from "lucide-react";
import { useApp } from "../context/AppContext";
import { Eyebrow, NotApprovalNote } from "./ui";

/** Shown on workspace pages when no session / business profile is loaded yet. */
export function SessionGate() {
  const { bootDemo, bootBlank, busy, language, detail } = useApp();
  const [localBusy, setLocalBusy] = useState<string | null>(null);

  const working = busy === "session" || localBusy !== null;

  if (detail) return null;

  const startDemo = async () => {
    setLocalBusy("demo");
    try {
      await bootDemo(language);
    } catch {
      // Toast already shows the error.
    } finally {
      setLocalBusy(null);
    }
  };

  const startBlank = async () => {
    setLocalBusy("blank");
    try {
      await bootBlank(language, "text");
    } catch {
      // Toast already shows the error.
    } finally {
      setLocalBusy(null);
    }
  };

  return (
    <div className="mx-auto max-w-2xl py-6">
      <div className="card overflow-hidden">
        <div className="dot-road relative bg-ink-950 px-6 py-8 text-sand-50 sm:px-9">
          <Eyebrow light>Workspace not open</Eyebrow>
          <h1 className="mt-2 font-display text-[34px] font-semibold leading-[1.08] sm:text-[42px]">
            Start with the synthetic VoltForge demo, or open a blank profile.
          </h1>
          <p className="mt-3 max-w-xl text-sm leading-relaxed text-ink-200">
            RAASTA works on one official journey: the MSEDCL Electric Vehicle Charging Station New Connection application.
            No credentials are needed for the demo. Unknown values stay marked <span className="font-mono text-saffron-300">TO_BE_CONFIRMED</span>.
          </p>
        </div>
        <div className="space-y-4 px-6 py-7 sm:px-9">
          <button type="button" onClick={() => void startDemo()} disabled={working} className="btn-primary w-full !justify-start !py-4 !text-left">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-teal-500 text-ink-950">
              {localBusy === "demo" ? <Loader2 className="h-5 w-5 animate-spin" /> : <FlaskConical className="h-5 w-5" />}
            </span>
            <span>
              <span className="block text-[15px] font-semibold">Open the VoltForge demo</span>
              <span className="mt-0.5 block text-xs font-medium text-ink-200">
                Synthetic Pune public EV charging station · leased plot · 4 chargers · CCS + Type-2 AC
              </span>
            </span>
          </button>
          <button type="button" onClick={() => void startBlank()} disabled={working} className="btn-secondary w-full !justify-start !py-4 !text-left">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-ink-100 text-ink-700">
              {localBusy === "blank" ? <Loader2 className="h-5 w-5 animate-spin" /> : <FolderPlus className="h-5 w-5" />}
            </span>
            <span>
              <span className="block text-[15px] font-semibold">Start a blank profile</span>
              <span className="mt-0.5 block text-xs font-medium text-ink-500">
                Enter your own details. Use synthetic data only in this demo build.
              </span>
            </span>
          </button>
          <div className="flex items-start gap-2 rounded-2xl border border-saffron-200 bg-saffron-100/60 px-4 py-3 text-xs leading-relaxed text-saffron-700">
            <Sparkles className="mt-0.5 h-4 w-4 shrink-0" />
            <span>
              The demo profile is fictional. It does not invent an exact address, consumer number, load, contract demand, GST, PAN,
              Aadhaar, contact detail or application ID.
            </span>
          </div>
          <NotApprovalNote />
        </div>
      </div>
    </div>
  );
}
