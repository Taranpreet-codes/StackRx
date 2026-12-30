"use client";

import { formatMoney, Suggestion } from "@/lib/api";

interface SavingsBannerProps {
  suggestions: Suggestion[];
  currency: string;
  selectedQuantity: number;
  onApplySuggestion: (productId: number, quantity: number) => void;
}

export function SavingsBanner({
  suggestions,
  currency,
  selectedQuantity,
  onApplySuggestion,
}: SavingsBannerProps) {
  if (suggestions.length === 0) {
    return null;
  }

  // Generic first, quantity second
  const ordered = [...suggestions].sort((a, b) => {
    if (a.type === b.type) return 0;
    return a.type === "generic" ? -1 : 1;
  });

  return (
    <section
      aria-label="Savings suggestions"
      className="space-y-2 rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-emerald-950"
    >
      {ordered.map((s) => {
        const savingLabel = formatMoney(s.savings_minor, currency);
        const prefix =
          s.type === "generic"
            ? `Save ${savingLabel} for ${selectedQuantity} count:`
            : `Save ${savingLabel} compared with buying 30 three times:`;

        return (
          <div
            key={`${s.type}-${s.product_id}-${s.quantity}`}
            className="flex flex-col gap-1.5 border-b border-emerald-200 pb-2 last:border-b-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between"
          >
            <p className="text-sm leading-snug">
              <span className="font-bold">{prefix}</span> {s.message}
            </p>
            <button
              type="button"
              onClick={() => onApplySuggestion(s.product_id, s.quantity)}
              className="self-start rounded-lg bg-emerald-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-emerald-900 sm:shrink-0"
            >
              {s.type === "generic" ? "View generic" : "View 90 count"}
            </button>
          </div>
        );
      })}
    </section>
  );
}
