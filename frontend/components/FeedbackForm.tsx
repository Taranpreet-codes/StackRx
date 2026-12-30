"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api";

interface FeedbackFormProps {
  cardId: string;
  currency: string;
}

export function FeedbackForm({ cardId, currency }: FeedbackFormProps) {
  const [paidInput, setPaidInput] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(worked: boolean) {
    if (submitting || submitted) return;
    setError(null);

    let paidMinor: number | null = null;
    const trimmed = paidInput.trim();
    if (trimmed !== "") {
      const num = Number(trimmed);
      if (Number.isNaN(num) || num < 0) {
        setError("Amount paid must be 0 or greater.");
        return;
      }
      paidMinor = Math.round(num * 100);
    }

    setSubmitting(true);
    try {
      await apiFetch(`/cards/${cardId}/feedback`, {
        method: "POST",
        body: JSON.stringify({ worked, paid_minor: paidMinor }),
      });
      setSubmitted(true);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to submit feedback."
      );
    } finally {
      setSubmitting(false);
    }
  }

  if (submitted) {
    return (
      <section className="rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-sm font-semibold text-emerald-950">
        Thanks! Your demo feedback was recorded.
      </section>
    );
  }

  return (
    <section className="space-y-3 rounded-xl border border-slate-200 bg-white p-4">
      <h2 className="text-base font-bold text-slate-900">Did it work?</h2>

      <div>
        <label
          htmlFor="paid-input"
          className="mb-1 block text-xs font-semibold text-slate-700"
        >
          Amount paid in {currency} (optional)
        </label>
        <input
          id="paid-input"
          type="number"
          min="0"
          step="0.01"
          inputMode="decimal"
          value={paidInput}
          onChange={(e) => setPaidInput(e.target.value)}
          placeholder="e.g. 12.40"
          className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-slate-900 focus:outline-none"
        />
      </div>

      {error && (
        <p
          className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800"
          role="alert"
        >
          {error}
        </p>
      )}

      <div className="grid grid-cols-2 gap-3">
        <button
          type="button"
          disabled={submitting}
          onClick={() => handleSubmit(true)}
          className="rounded-xl bg-emerald-700 px-4 py-3 text-sm font-bold text-white hover:bg-emerald-800 disabled:opacity-50"
        >
          Yes
        </button>
        <button
          type="button"
          disabled={submitting}
          onClick={() => handleSubmit(false)}
          className="rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm font-bold text-slate-900 hover:bg-slate-100 disabled:opacity-50"
        >
          No
        </button>
      </div>
    </section>
  );
}
