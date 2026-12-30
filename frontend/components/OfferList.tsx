"use client";

import { useMemo, useState } from "react";
import { formatMoney, Offer } from "@/lib/api";

interface OfferListProps {
  offers: Offer[];
  currency: string;
  onGetCard?: (priceId: number) => void;
  cardActionReady?: boolean;
}

function ConfidenceBadge({ offer }: { offer: Offer }) {
  const { reports, success_rate, is_sample } = offer.confidence;

  return (
    <div className="mt-1 flex flex-wrap items-center gap-1.5 text-xs">
      {reports < 5 || success_rate === null ? (
        <span className="rounded bg-slate-100 px-2 py-0.5 font-medium text-slate-700">
          Not enough reports
        </span>
      ) : (
        <span className="rounded bg-emerald-100 px-2 py-0.5 font-semibold text-emerald-900">
          {Math.round(success_rate * 100)}% worked ({reports} reports)
        </span>
      )}
      {is_sample && (
        <span className="rounded bg-amber-100 px-2 py-0.5 font-medium text-amber-900">
          Sample data
        </span>
      )}
    </div>
  );
}

export function OfferList({
  offers,
  currency,
  onGetCard,
  cardActionReady = false,
}: OfferListProps) {
  const [pharmacyFilter, setPharmacyFilter] = useState("ALL");
  const [programFilter, setProgramFilter] = useState("ALL");

  const pharmacies = useMemo(
    () => Array.from(new Set(offers.map((o) => o.pharmacy))).sort(),
    [offers]
  );
  const programs = useMemo(
    () => Array.from(new Set(offers.map((o) => o.program))).sort(),
    [offers]
  );

  const filtered = useMemo(
    () =>
      offers.filter(
        (o) =>
          (pharmacyFilter === "ALL" || o.pharmacy === pharmacyFilter) &&
          (programFilter === "ALL" || o.program === programFilter)
      ),
    [offers, pharmacyFilter, programFilter]
  );

  if (offers.length === 0) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-700">
        No demo data for this area yet.
      </div>
    );
  }

  const bestOffer = filtered[0] ?? null;
  const otherOffers = filtered.slice(1);

  return (
    <section className="space-y-4">
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label
            htmlFor="pharmacy-filter"
            className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-700"
          >
            Pharmacy
          </label>
          <select
            id="pharmacy-filter"
            value={pharmacyFilter}
            onChange={(e) => setPharmacyFilter(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm text-slate-900"
          >
            <option value="ALL">All pharmacies</option>
            {pharmacies.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label
            htmlFor="program-filter"
            className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-700"
          >
            Program
          </label>
          <select
            id="program-filter"
            value={programFilter}
            onChange={(e) => setProgramFilter(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm text-slate-900"
          >
            <option value="ALL">All programs</option>
            {programs.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>
      </div>

      {bestOffer === null ? (
        <div className="rounded-xl border border-slate-200 bg-white p-4 text-center text-sm text-slate-600">
          No offers match these filters.
        </div>
      ) : (
        <>
          <div className="rounded-xl border-2 border-slate-900 bg-white p-4 shadow-sm">
            <div className="mb-1 text-xs font-bold uppercase tracking-wide text-emerald-800">
              Lowest demo price
            </div>
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="text-lg font-bold text-slate-900">
                  {bestOffer.pharmacy}
                </div>
                <div className="text-sm text-slate-600">
                  {bestOffer.program}
                </div>
                <ConfidenceBadge offer={bestOffer} />
              </div>
              <div className="text-right text-2xl font-extrabold text-slate-900">
                {formatMoney(bestOffer.amount_minor, currency)}
              </div>
            </div>

            <button
              type="button"
              disabled={!cardActionReady}
              onClick={() => onGetCard?.(bestOffer.price_id)}
              className="mt-4 w-full rounded-xl bg-slate-900 px-4 py-3.5 text-base font-bold text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-400"
            >
              {cardActionReady ? "Get card" : "Get card (coming in Phase 6)"}
            </button>
          </div>

          {otherOffers.length > 0 && (
            <ul className="divide-y divide-slate-200 overflow-hidden rounded-xl border border-slate-200 bg-white">
              {otherOffers.map((offer) => (
                <li
                  key={offer.price_id}
                  className="flex items-center justify-between gap-3 p-4"
                >
                  <div>
                    <div className="font-semibold text-slate-900">
                      {offer.pharmacy}
                    </div>
                    <div className="text-xs text-slate-600">
                      {offer.program}
                    </div>
                    <ConfidenceBadge offer={offer} />
                  </div>
                  <div className="flex flex-col items-end gap-2">
                    <span className="text-lg font-bold text-slate-900">
                      {formatMoney(offer.amount_minor, currency)}
                    </span>
                    <button
                      type="button"
                      disabled={!cardActionReady}
                      onClick={() => onGetCard?.(offer.price_id)}
                      className="rounded-lg border border-slate-900 px-3 py-1.5 text-xs font-bold text-slate-900 hover:bg-slate-100 disabled:cursor-not-allowed disabled:border-slate-300 disabled:text-slate-400"
                    >
                      Get card
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </section>
  );
}
