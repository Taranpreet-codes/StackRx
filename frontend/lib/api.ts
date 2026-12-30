import { getSessionId } from "./session";

export interface Country {
  code: string;
  currency: string;
  redemption_type: "discount_card" | "price_slip";
  demo_postal_code: string;
}

export interface DrugOption {
  product_id: number;
  name: string;
  is_generic: boolean;
  strength: string;
  form: string;
  quantities: number[];
}

export interface DrugSearchItem {
  ingredient_id: number;
  ingredient: string;
  matched_name: string;
  options: DrugOption[];
}

export interface Confidence {
  reports: number;
  success_rate: number | null;
  is_sample: boolean;
}

export interface Offer {
  price_id: number;
  pharmacy: string;
  program: string;
  amount_minor: number;
  confidence: Confidence;
}

export interface Suggestion {
  type: "generic" | "quantity";
  product_id: number;
  quantity: number;
  savings_minor: number;
  message: string;
}

export interface QuotesResponse {
  currency: string;
  medicine: string;
  offers: Offer[];
  suggestions: Suggestion[];
}

export interface DiscountCard {
  type: "discount_card";
  medicine: string;
  quantity: number;
  pharmacy: string;
  amount_minor: number;
  currency: string;
  bin: string;
  pcn: string;
  group: string;
  member_id: string;
  script: string;
  demo: boolean;
}

export interface PriceSlip {
  type: "price_slip";
  medicine: string;
  quantity: number;
  pharmacy: string;
  amount_minor: number;
  currency: string;
  reference_code: string;
  script: string;
  demo: boolean;
}

export type CardData = DiscountCard | PriceSlip;

export interface FunnelStep {
  name: string;
  unique_sessions: number;
}

export interface FunnelResponse {
  steps: FunnelStep[];
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const sessionId = getSessionId();
  const headers = new Headers(init?.headers);
  if (sessionId) {
    headers.set("X-Session-Id", sessionId);
  }
  if (init?.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`/api/v1${path}`, {
    ...init,
    headers,
    cache: "no-store",
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.error?.message) {
        message = body.error.message;
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(message);
  }

  return (await res.json()) as T;
}

export function formatMoney(amountMinor: number, currency: string): string {
  const major = (amountMinor / 100).toFixed(2);
  if (currency === "USD") {
    return `$${major}`;
  }
  if (currency === "INR") {
    return `₹${major}`;
  }
  return `${currency} ${major}`;
}
