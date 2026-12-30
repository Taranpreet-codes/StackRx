"use client";

import { QRCodeSVG } from "qrcode.react";
import { CardData, formatMoney } from "@/lib/api";

interface PharmacyCardProps {
  cardId: string;
  card: CardData;
}

export function PharmacyCard({ cardId, card }: PharmacyCardProps) {
  const baseUrl =
    process.env.NEXT_PUBLIC_APP_URL ||
    (typeof window !== "undefined" ? window.location.origin : "");
  const shareUrl = `${baseUrl.replace(/\/$/, "")}/c/${cardId}`;

  return (
    <section className="rounded-2xl border-2 border-slate-950 bg-white p-5 text-slate-950 shadow-sm">
      <div className="flex items-center justify-between border-b border-slate-200 pb-3">
        <span className="text-xs font-extrabold uppercase tracking-wider text-slate-700">
          {card.type === "discount_card"
            ? "Demo Discount Card"
            : "Demo Price Slip"}
        </span>
        <span className="rounded-full bg-amber-300 px-3 py-1 text-xs font-extrabold tracking-wider text-slate-950">
          DEMO
        </span>
      </div>

      <div className="mt-4 flex items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold leading-tight text-slate-950">
            {card.medicine}
          </h1>
          <p className="mt-1 text-base font-semibold text-slate-700">
            Qty {card.quantity} · {card.pharmacy}
          </p>
        </div>
        <div className="text-right">
          <div className="text-xs font-semibold uppercase text-slate-600">
            {card.type === "discount_card" ? "Demo price" : "Listed price"}
          </div>
          <div className="text-3xl font-black text-slate-950">
            {formatMoney(card.amount_minor, card.currency)}
          </div>
        </div>
      </div>

      {card.type === "discount_card" ? (
        <div className="mt-5 grid grid-cols-2 gap-3 rounded-xl bg-slate-100 p-4">
          <div>
            <div className="text-xs font-bold uppercase text-slate-600">BIN</div>
            <div className="font-mono text-xl font-extrabold text-slate-950">
              {card.bin}
            </div>
          </div>
          <div>
            <div className="text-xs font-bold uppercase text-slate-600">PCN</div>
            <div className="font-mono text-xl font-extrabold text-slate-950">
              {card.pcn}
            </div>
          </div>
          <div>
            <div className="text-xs font-bold uppercase text-slate-600">
              Group
            </div>
            <div className="font-mono text-xl font-extrabold text-slate-950">
              {card.group}
            </div>
          </div>
          <div>
            <div className="text-xs font-bold uppercase text-slate-600">
              Member ID
            </div>
            <div className="font-mono text-lg font-extrabold text-slate-950">
              {card.member_id}
            </div>
          </div>
          <div className="col-span-2 pt-1 text-xs font-bold text-red-800">
            Not valid at pharmacies (DEMO only)
          </div>
        </div>
      ) : (
        <div className="mt-5 rounded-xl bg-slate-100 p-4">
          <div className="text-xs font-bold uppercase text-slate-600">
            Reference Code
          </div>
          <div className="mt-1 font-mono text-2xl font-extrabold text-slate-950">
            {card.reference_code}
          </div>
          <div className="mt-2 text-xs font-bold text-amber-900">
            DEMO price slip — sample data only
          </div>
        </div>
      )}

      <div className="mt-4 rounded-xl border border-slate-300 bg-slate-50 p-3.5">
        <div className="text-xs font-bold uppercase tracking-wide text-slate-600">
          What to say at the counter
        </div>
        <p className="mt-1 text-base font-bold text-slate-950">
          &ldquo;{card.script}&rdquo;
        </p>
      </div>

      <div className="mt-5 flex flex-col items-center border-t border-slate-200 pt-5">
        <QRCodeSVG value={shareUrl} size={176} level="M" />
        <p className="mt-2 break-all text-center text-xs text-slate-600">
          {shareUrl}
        </p>
      </div>
    </section>
  );
}
