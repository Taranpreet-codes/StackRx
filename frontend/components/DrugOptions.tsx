"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { DrugSearchItem } from "@/lib/api";

interface DrugOptionsProps {
  item: DrugSearchItem;
  countryCode: string;
  postalCode: string;
  onBack: () => void;
}

export function DrugOptions({
  item,
  countryCode,
  postalCode,
  onBack,
}: DrugOptionsProps) {
  const router = useRouter();
  const defaultOption =
    item.options.find(
      (o) => o.name.toLowerCase() === item.matched_name.toLowerCase()
    ) || item.options[0];

  const [selectedProductId, setSelectedProductId] = useState<number>(
    defaultOption.product_id
  );
  const currentOption =
    item.options.find((o) => o.product_id === selectedProductId) ||
    defaultOption;

  const [quantity, setQuantity] = useState<number>(
    currentOption.quantities.includes(30)
      ? 30
      : currentOption.quantities[0] ?? 30
  );

  function handleOptionChange(productId: number) {
    setSelectedProductId(productId);
    const next = item.options.find((o) => o.product_id === productId);
    if (next && !next.quantities.includes(quantity)) {
      setQuantity(next.quantities.includes(30) ? 30 : next.quantities[0] ?? 30);
    }
  }

  function formatOptionLabel(opt: (typeof item.options)[number]) {
    const base = opt.is_generic
      ? `${opt.name} (generic)`
      : `${opt.name} (${item.ingredient})`;
    return `${base} — ${opt.strength} ${opt.form}`;
  }

  function handleSeePrices() {
    const label = currentOption.is_generic
      ? `${currentOption.name} (generic)`
      : `${currentOption.name} (${item.ingredient})`;
    const params = new URLSearchParams({
      product_id: String(currentOption.product_id),
      quantity: String(quantity),
      postal_code: postalCode.trim(),
      country: countryCode,
      name: `${label} ${currentOption.strength} ${currentOption.form}`,
    });
    router.push(`/results?${params.toString()}`);
  }

  return (
    <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">
            {item.matched_name}
          </h2>
          <p className="text-xs text-slate-600">
            Ingredient: {item.ingredient}
          </p>
        </div>
        <button
          type="button"
          onClick={onBack}
          className="text-sm font-medium text-slate-700 underline"
        >
          Change
        </button>
      </div>

      <div>
        <label
          htmlFor="option-select"
          className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-700"
        >
          Brand / Generic, Strength &amp; Form
        </label>
        <select
          id="option-select"
          value={selectedProductId}
          onChange={(e) => handleOptionChange(Number(e.target.value))}
          className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900 focus:border-slate-900 focus:outline-none"
        >
          {item.options.map((opt) => (
            <option key={opt.product_id} value={opt.product_id}>
              {formatOptionLabel(opt)}
            </option>
          ))}
        </select>
      </div>

      <div>
        <span className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-700">
          Quantity
        </span>
        <div className="grid grid-cols-2 gap-2">
          {currentOption.quantities.map((qty) => (
            <button
              key={qty}
              type="button"
              onClick={() => setQuantity(qty)}
              className={`rounded-lg border px-3 py-2.5 text-sm font-semibold ${
                quantity === qty
                  ? "border-slate-900 bg-slate-900 text-white"
                  : "border-slate-300 bg-white text-slate-900 hover:bg-slate-50"
              }`}
            >
              {qty} {currentOption.form}s
            </button>
          ))}
        </div>
      </div>

      <button
        type="button"
        onClick={handleSeePrices}
        disabled={!postalCode.trim()}
        className="w-full rounded-xl bg-emerald-700 px-4 py-3.5 text-base font-bold text-white hover:bg-emerald-800 disabled:opacity-50"
      >
        See prices
      </button>
    </section>
  );
}
