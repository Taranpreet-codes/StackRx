"use client";

import { useEffect, useState } from "react";
import { apiFetch, Country, DrugSearchItem } from "@/lib/api";

interface SearchBoxProps {
  countries: Country[];
  selectedCountry: string;
  postalCode: string;
  onCountryChange: (code: string) => void;
  onPostalCodeChange: (postal: string) => void;
  onSelectDrug: (item: DrugSearchItem) => void;
}

export function SearchBox({
  countries,
  selectedCountry,
  postalCode,
  onCountryChange,
  onPostalCodeChange,
  onSelectDrug,
}: SearchBoxProps) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<DrugSearchItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState(false);

  useEffect(() => {
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setResults([]);
      setError(null);
      setHasSearched(false);
      return;
    }

    const timer = setTimeout(async () => {
      setLoading(true);
      setError(null);
      try {
        const params = new URLSearchParams({
          country: selectedCountry,
          q: trimmed,
        });
        const data = await apiFetch<{ results: DrugSearchItem[] }>(
          `/drugs?${params.toString()}`
        );
        setResults(data.results);
        setHasSearched(true);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Search failed.");
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 200);

    return () => clearTimeout(timer);
  }, [query, selectedCountry]);

  return (
    <section className="space-y-4">
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label
            htmlFor="country-select"
            className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-700"
          >
            Country
          </label>
          <select
            id="country-select"
            value={selectedCountry}
            onChange={(e) => onCountryChange(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900 focus:border-slate-900 focus:outline-none"
          >
            {countries.map((c) => (
              <option key={c.code} value={c.code}>
                {c.code} ({c.currency})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label
            htmlFor="postal-input"
            className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-700"
          >
            Postal code
          </label>
          <input
            id="postal-input"
            type="text"
            value={postalCode}
            onChange={(e) => onPostalCodeChange(e.target.value)}
            placeholder="Postal code"
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900 focus:border-slate-900 focus:outline-none"
          />
        </div>
      </div>

      <div>
        <label
          htmlFor="drug-search"
          className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-700"
        >
          Medicine name (brand or generic)
        </label>
        <input
          id="drug-search"
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Type at least 2 letters (e.g. Lipitor, metformin)"
          className="w-full rounded-lg border border-slate-300 bg-white px-3.5 py-3 text-base text-slate-900 placeholder:text-slate-400 focus:border-slate-900 focus:outline-none"
        />
      </div>

      {loading && (
        <p className="text-sm text-slate-600" role="status">
          Searching medicines...
        </p>
      )}

      {error && (
        <p
          className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800"
          role="alert"
        >
          {error}
        </p>
      )}

      {!loading && !error && hasSearched && results.length === 0 && (
        <p className="rounded-lg border border-slate-200 bg-white px-3 py-3 text-sm text-slate-600">
          No matching demo medicines found.
        </p>
      )}

      {results.length > 0 && (
        <ul className="divide-y divide-slate-200 overflow-hidden rounded-xl border border-slate-200 bg-white">
          {results.map((item) => (
            <li key={item.ingredient_id}>
              <button
                type="button"
                onClick={() => onSelectDrug(item)}
                className="flex w-full items-center justify-between px-4 py-3 text-left hover:bg-slate-50 focus:bg-slate-50 focus:outline-none"
              >
                <div>
                  <div className="font-semibold text-slate-900">
                    {item.matched_name}
                  </div>
                  <div className="text-xs text-slate-600">
                    Ingredient: {item.ingredient}
                  </div>
                </div>
                <span className="text-sm font-semibold text-slate-700">
                  Select →
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
