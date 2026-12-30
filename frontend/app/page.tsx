"use client";

import { useEffect, useState } from "react";
import { DemoBanner } from "@/components/DemoBadge";
import { DrugOptions } from "@/components/DrugOptions";
import { SearchBox } from "@/components/SearchBox";
import { apiFetch, Country, DrugSearchItem } from "@/lib/api";

export default function HomePage() {
  const [countries, setCountries] = useState<Country[]>([]);
  const [selectedCountry, setSelectedCountry] = useState("US");
  const [postalCode, setPostalCode] = useState("10001");
  const [selectedDrug, setSelectedDrug] = useState<DrugSearchItem | null>(null);
  const [loadingCountries, setLoadingCountries] = useState(true);
  const [countryError, setCountryError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const data = await apiFetch<{ countries: Country[] }>("/countries");
        if (!active) return;
        setCountries(data.countries);
        const us =
          data.countries.find((c) => c.code === "US") || data.countries[0];
        if (us) {
          setSelectedCountry(us.code);
          setPostalCode(us.demo_postal_code);
        }
      } catch (err) {
        if (!active) return;
        setCountryError(
          err instanceof Error ? err.message : "Failed to load countries."
        );
      } finally {
        if (active) setLoadingCountries(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  function handleCountryChange(code: string) {
    setSelectedCountry(code);
    setSelectedDrug(null);
    const match = countries.find((c) => c.code === code);
    if (match) {
      setPostalCode(match.demo_postal_code);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <DemoBanner />
      <main className="mx-auto max-w-xl space-y-5 px-4 py-5">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">
            Compare demo medicine prices
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Sample data only. Not real pharmacy prices or discount cards.
          </p>
        </div>

        {loadingCountries && (
          <p className="text-sm text-slate-600" role="status">
            Loading countries...
          </p>
        )}

        {countryError && (
          <p
            className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800"
            role="alert"
          >
            {countryError}
          </p>
        )}

        {!loadingCountries && !countryError && (
          <>
            {!selectedDrug ? (
              <SearchBox
                countries={countries}
                selectedCountry={selectedCountry}
                postalCode={postalCode}
                onCountryChange={handleCountryChange}
                onPostalCodeChange={setPostalCode}
                onSelectDrug={setSelectedDrug}
              />
            ) : (
              <DrugOptions
                item={selectedDrug}
                countryCode={selectedCountry}
                postalCode={postalCode}
                onBack={() => setSelectedDrug(null)}
              />
            )}
          </>
        )}
      </main>
    </div>
  );
}
