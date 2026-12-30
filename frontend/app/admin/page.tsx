"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { DemoBanner } from "@/components/DemoBadge";
import { apiFetch, FunnelResponse, FunnelStep } from "@/lib/api";

const DEFAULT_STEPS: FunnelStep[] = [
  { name: "search", unique_sessions: 0 },
  { name: "price_found", unique_sessions: 0 },
  { name: "card_view", unique_sessions: 0 },
  { name: "pickup_confirm", unique_sessions: 0 },
];

export default function AdminPage() {
  const [steps, setSteps] = useState<FunnelStep[]>(DEFAULT_STEPS);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadFunnel = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<FunnelResponse>("/analytics/funnel");
      setSteps(res.steps.length > 0 ? res.steps : DEFAULT_STEPS);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load funnel.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadFunnel();
  }, [loadFunnel]);

  return (
    <div className="min-h-screen bg-slate-50">
      <DemoBanner />
      <main className="mx-auto max-w-xl space-y-4 px-4 py-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900">
              Demo Funnel
            </h1>
            <p className="text-xs font-semibold text-amber-900">
              DEMO, local use only
            </p>
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={loadFunnel}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
            >
              Refresh
            </button>
            <Link
              href="/"
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
            >
              Home
            </Link>
          </div>
        </div>

        {loading && (
          <p className="text-sm text-slate-600" role="status">
            Loading funnel counts...
          </p>
        )}

        {error && (
          <div
            className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800"
            role="alert"
          >
            {error}
          </div>
        )}

        {!loading && !error && (
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-100 text-xs font-bold uppercase tracking-wide text-slate-700">
                <tr>
                  <th className="px-4 py-3">Step</th>
                  <th className="px-4 py-3 text-right">Unique sessions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {steps.map((step) => (
                  <tr key={step.name}>
                    <td className="px-4 py-3 font-mono font-semibold text-slate-900">
                      {step.name}
                    </td>
                    <td className="px-4 py-3 text-right text-base font-bold text-slate-900">
                      {step.unique_sessions}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
