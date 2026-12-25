import { useEffect, useRef, useState } from "react";
import { Check, ChevronDown, Languages } from "lucide-react";
import { LANGUAGES, languageOption, type LanguageCode } from "../types";

interface LanguageSelectorProps {
  value: LanguageCode;
  onChange: (language: LanguageCode) => void;
  variant?: "light" | "dark";
  align?: "left" | "right";
  compact?: boolean;
}

export function LanguageSelector({ value, onChange, variant = "light", align = "right", compact = false }: LanguageSelectorProps) {
  const [open, setOpen] = useState(false);
  const wrapRef = useRef<HTMLDivElement>(null);
  const current = languageOption(value);

  useEffect(() => {
    function handleClick(event: MouseEvent) {
      if (wrapRef.current && !wrapRef.current.contains(event.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  const buttonClass =
    variant === "dark"
      ? "border-white/15 bg-white/5 text-sand-50 hover:bg-white/10"
      : "border-ink-200 bg-white text-ink-800 hover:border-ink-300 hover:bg-ink-50";

  return (
    <div className="relative" ref={wrapRef}>
      <button
        type="button"
        onClick={() => setOpen((previous) => !previous)}
        className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold shadow-sm transition ${buttonClass}`}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label="Change language"
      >
        <Languages className="h-3.5 w-3.5 opacity-70" />
        <span>{compact ? current.short : current.native}</span>
        {!compact && (
          <span className="rounded-full bg-teal-500/15 px-1.5 py-0.5 text-[9px] font-bold tracking-wider text-teal-600">
            {current.short}
          </span>
        )}
        <ChevronDown className={`h-3.5 w-3.5 opacity-60 transition ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <div
          className={`absolute z-50 mt-2 w-64 overflow-hidden rounded-2xl border border-ink-200 bg-white p-1.5 shadow-lift ${
            align === "right" ? "right-0" : "left-0"
          }`}
          role="listbox"
        >
          <p className="px-2.5 pb-1.5 pt-1 text-[10px] font-bold uppercase tracking-[0.16em] text-ink-400">
            Reply language
          </p>
          {LANGUAGES.map((item) => (
            <button
              key={item.code}
              type="button"
              role="option"
              aria-selected={item.code === value}
              onClick={() => {
                onChange(item.code);
                setOpen(false);
              }}
              className={`flex w-full items-center justify-between rounded-xl px-2.5 py-2 text-left transition ${
                item.code === value ? "bg-teal-50 text-teal-700" : "text-ink-800 hover:bg-ink-50"
              }`}
            >
              <span>
                <span className="block text-sm font-semibold">{item.native}</span>
                <span className="block text-[11px] text-ink-500">{item.label}</span>
              </span>
              {item.code === value && <Check className="h-4 w-4" />}
            </button>
          ))}
          <p className="border-t border-ink-100 px-2.5 pb-1 pt-2 text-[10.5px] leading-snug text-ink-500">
            You can switch mid-conversation. The voice agent follows your language naturally.
          </p>
        </div>
      )}
    </div>
  );
}
