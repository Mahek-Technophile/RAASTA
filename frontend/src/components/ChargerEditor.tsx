import { Plus, Trash2 } from "lucide-react";
import type { ChargerRow } from "../types";

export interface ChargerDraftRow {
  charger_type: string;
  quantity: string;
  other_description: string;
}

interface ChargerEditorProps {
  rows: ChargerDraftRow[];
  options: string[];
  onChange: (rows: ChargerDraftRow[]) => void;
  disabled?: boolean;
}

export function ChargerEditor({ rows, options, onChange, disabled = false }: ChargerEditorProps) {
  const update = (index: number, patch: Partial<ChargerDraftRow>) => {
    onChange(rows.map((row, i) => (i === index ? { ...row, ...patch } : row)));
  };

  return (
    <div className="space-y-2.5">
      {rows.length === 0 && (
        <div className="rounded-xl border border-dashed border-ink-200 bg-ink-50/50 px-4 py-3 text-[13px] text-ink-500">
          No charger rows yet. Add each charger type and the number of chargers of that type. The per-type split is not guessed.
        </div>
      )}
      {rows.map((row, index) => (
        <div key={index} className="grid grid-cols-12 gap-2 rounded-2xl border border-ink-200/80 bg-white p-2.5">
          <div className="col-span-12 sm:col-span-5">
            <label className="sr-only" htmlFor={`charger-type-${index}`}>Charger type</label>
            <select
              id={`charger-type-${index}`}
              className="input !py-2"
              value={row.charger_type}
              disabled={disabled}
              onChange={(event) => update(index, { charger_type: event.target.value })}
            >
              <option value="">Select charger type…</option>
              {options.map((option) => (
                <option key={option} value={option}>{option}</option>
              ))}
            </select>
          </div>
          <div className="col-span-5 sm:col-span-3">
            <label className="sr-only" htmlFor={`charger-qty-${index}`}>Quantity</label>
            <input
              id={`charger-qty-${index}`}
              className="input !py-2"
              type="number"
              min={1}
              step={1}
              inputMode="numeric"
              placeholder="Qty"
              value={row.quantity}
              disabled={disabled}
              onChange={(event) => update(index, { quantity: event.target.value })}
            />
          </div>
          <div className="col-span-7 sm:col-span-3">
            <label className="sr-only" htmlFor={`charger-other-${index}`}>Other description</label>
            <input
              id={`charger-other-${index}`}
              className="input !py-2"
              placeholder={row.charger_type === "Other type Charger" ? "Describe other charger *" : "Other description (optional)"}
              value={row.other_description}
              disabled={disabled || row.charger_type !== "Other type Charger"}
              onChange={(event) => update(index, { other_description: event.target.value })}
            />
          </div>
          <div className="col-span-12 flex items-end justify-end sm:col-span-1">
            <button
              type="button"
              onClick={() => onChange(rows.filter((_, i) => i !== index))}
              disabled={disabled}
              className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-ink-200 text-ink-500 transition hover:border-rose-500/30 hover:bg-rose-50 hover:text-rose-600 disabled:opacity-40"
              aria-label={`Remove charger row ${index + 1}`}
            >
              <Trash2 className="h-4 w-4" />
            </button>
          </div>
        </div>
      ))}
      {!disabled && (
        <button
          type="button"
          className="btn-secondary !py-2 text-[13px]"
          onClick={() => onChange([...rows, { charger_type: "", quantity: "", other_description: "" }])}
        >
          <Plus className="h-4 w-4" /> Add charger type
        </button>
      )}
    </div>
  );
}

export function toChargerDraftRows(rows: ChargerRow[] | undefined): ChargerDraftRow[] {
  return (rows ?? []).map((row) => ({
    charger_type: row.charger_type ?? "",
    quantity: row.quantity !== null && row.quantity !== undefined ? String(row.quantity) : "",
    other_description: row.other_description ?? "",
  }));
}

export function fromChargerDraftRows(rows: ChargerDraftRow[]): ChargerRow[] {
  return rows
    .filter((row) => row.charger_type && row.quantity !== "" && Number(row.quantity) > 0)
    .map((row) => ({
      charger_type: row.charger_type,
      quantity: Number(row.quantity),
      other_description: row.other_description.trim() || null,
    }));
}
