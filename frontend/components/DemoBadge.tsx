import Link from "next/link";

export function DemoBanner() {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-xl items-center justify-between px-4 py-3">
        <Link
          href="/"
          className="text-xl font-bold tracking-tight text-slate-900"
        >
          StackRx
        </Link>
        <span className="rounded-full bg-amber-300 px-3 py-1 text-xs font-extrabold tracking-wider text-slate-950">
          DEMO
        </span>
      </div>
    </header>
  );
}
