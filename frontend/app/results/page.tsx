"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { DemoBanner } from "@/components/DemoBadge";
import { OfferList } from "@/components/OfferList";
import { SavingsBanner } from "@/components/SavingsBanner";
import { apiFetch, QuotesResponse } from "@/lib/api";

function ResultsContent() {
  const searchParams = useSearchParams();
  const router = useRouter();

  const productId = Number(searchParams.get("product_id") || "0");
  const quantity = Number(searchParams.get("quantity") || "30");
  const postalCode = searchParams.get("postal_code") || "";
  const country = searchParams.get("country") || "US";
  const fallbackName = searchParams.get("name") || "Selected medicine";
  const [data, setData] = useState<QuotesResponse | null>(null);
  const medicineName = data?.medicine || fallbackName;
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [creatingCard, setCreatingCard] = useState(false);

  useEffect(() => {
    if (!productId || !postalCode) {
      setError("Missing medicine or postal code.");
      setLoading(false);
      return;
    }

    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const params = new URLSearchParams({
          product_id: String(productId),
          quantity: String(quantity),
          postal_code: postalCode,
        });
        const res = await apiFetch<QuotesResponse>(
          `/quotes?${params.toString()}`
        );
        if (active) setData(res);
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load prices.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [productId, quantity, postalCode]);

  function navigateTo(nextProductId: number, nextQuantity: number) {
    const params = new URLSearchParams({
      product_id: String(nextProductId),
      quantity: String(nextQuantity),
      postal_code: postalCode,
      country,
    });
    if (nextProductId === productId && data?.medicine) {
      params.set("name", data.medicine);
    }
    router.push(`/results?${params.toString()}`);
  }

  async function handleGetCard(priceId: number) {
    if (creatingCard) return;
    setCreatingCard(true);
    setError(null);
    try {
      const res = await apiFetch<{ card_id: string }>("/cards", {
        method: "POST",
        body: JSON.stringify({ price_id: priceId }),
      });
      router.push(`/c/${res.card_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create card.");
      setCreatingCard(false);
    }
  }

  return (
    <main className="mx-auto max-w-xl space-y-4 px-4 py-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-extrabold text-slate-900">
            {medicineName}
          </h1>
          <p className="text-xs text-slate-600">
            {country} · Postal code {postalCode} · Qty {quantity}
          </p>
        </div>
        <Link
          href="/"
          className="shrink-0 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
        >
          New search
        </Link>
      </div>

      <div className="flex gap-2">
        {[30, 90].map((q) => (
          <button
            key={q}
            type="button"
            onClick={() => navigateTo(productId, q)}
            className={`rounded-lg border px-3 py-1.5 text-xs font-bold ${
              quantity === q
                ? "border-slate-900 bg-slate-900 text-white"
                : "border-slate-300 bg-white text-slate-800 hover:bg-slate-100"
            }`}
          >
            Qty {q}
          </button>
        ))}
      </div>

      {loading && (
        <p className="text-sm text-slate-600" role="status">
          Loading demo prices...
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

      {!loading && !error && data && (
        <>
          <SavingsBanner
            suggestions={data.suggestions}
            currency={data.currency}
            selectedQuantity={quantity}
            onApplySuggestion={(pid, qty) => navigateTo(pid, qty)}
          />
          <OfferList
            offers={data.offers}
            currency={data.currency}
            cardActionReady={!creatingCard}
            onGetCard={handleGetCard}
          />
        </>
      )}
    </main>
  );
}

export default function ResultsPage() {
  return (
    <div className="min-h-screen bg-slate-50">
      <DemoBanner />
      <Suspense
        fallback={
          <main className="mx-auto max-w-xl px-4 py-5 text-sm text-slate-600">
            Loading results...
          </main>
        }
      >
        <ResultsContent />
      </Suspense>
    </div>
  );
}
