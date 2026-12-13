import { Check, Clock3 } from "lucide-react";

export default function AvailabilityCard() {
  return (
    <section aria-labelledby="availability-title" className="rounded-2xl bg-white p-5 text-[#073f3e] shadow-lg sm:p-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 id="availability-title" className="text-lg font-extrabold">Availability</h2>
          <p className="mt-1 text-xs text-slate-500">Self-service printing, when you need it.</p>
        </div>
        <span className="grid size-9 place-items-center rounded-xl bg-[#e5faf5] text-[#078f8e]"><Clock3 aria-hidden="true" className="size-4" /></span>
      </div>
      <div className="mt-4 grid gap-2 sm:grid-cols-2">
        <div className="rounded-xl bg-[#f2faf8] p-3"><p className="text-xs font-bold">Print station</p><p className="mt-1 text-xs text-slate-500">Check the hours at your selected location.</p></div>
        <div className="rounded-xl bg-[#f2faf8] p-3"><p className="text-xs font-bold">Order updates</p><p className="mt-1 flex items-center gap-1 text-xs text-slate-500"><Check aria-hidden="true" className="size-3 text-emerald-600" /> Available in your account</p></div>
      </div>
    </section>
  );
}
