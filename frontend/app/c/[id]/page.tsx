"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { DemoBanner } from "@/components/DemoBadge";
import { FeedbackForm } from "@/components/FeedbackForm";
import { PharmacyCard } from "@/components/PharmacyCard";
import { apiFetch, CardData } from "@/lib/api";

export default function CardPage() {
  const params = useParams<{ id: string }>();
  const cardId = params.id;

  const [card, setCard] = useState<CardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!cardId) return;
    let active = true;

    async function load() {
      setLoading(true);
      setError(null);
      try {
        const data = await apiFetch<CardData>(`/cards/${cardId}`);
        if (!active) return;
        setCard(data);
        // Fire card_view once per session and card (backend deduplicates)
        apiFetch("/events", {
          method: "POST",
          body: JSON.stringify({ name: "card_view", card_id: cardId }),
        }).catch(() => {
          // Non-blocking analytics call
        });
      } catch (err) {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load card.");
      } finally {
        if (active) setLoading(false);
      }
    }

    load();
    return () => {
      active = false;
    };
  }, [cardId]);

  return (
    <div className="min-h-screen bg-slate-50">
      <DemoBanner />
      <main className="mx-auto max-w-xl space-y-4 px-4 py-5">
        <div className="flex justify-end">
          <Link
            href="/"
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
          >
            New search
          </Link>
        </div>

        {loading && (
          <p className="text-sm text-slate-600" role="status">
            Loading demo card...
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

        {!loading && !error && card && (
          <>
            <PharmacyCard cardId={cardId} card={card} />
            <FeedbackForm cardId={cardId} currency={card.currency} />
          </>
        )}
      </main>
    </div>
  );
}
