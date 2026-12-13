import { MapPin } from "lucide-react";

export default function ContactMapIllustration() {
  return (
    <section aria-label="Illustration of a local print center map" className="relative isolate min-h-56 overflow-hidden rounded-2xl border border-white/60 bg-[#e6f6f2] shadow-xl sm:min-h-64">
      <div aria-hidden="true" className="absolute inset-0 opacity-70" style={{ backgroundImage: "linear-gradient(90deg, #b8dcd5 1px, transparent 1px), linear-gradient(#b8dcd5 1px, transparent 1px)", backgroundSize: "34px 34px" }} />
      <div aria-hidden="true" className="absolute -left-10 top-20 h-8 w-[120%] rotate-[-13deg] rounded-full border-y-[10px] border-white bg-[#d0e8e2]" />
      <div aria-hidden="true" className="absolute -left-8 top-36 h-6 w-[115%] rotate-[12deg] rounded-full border-y-[7px] border-white bg-[#d0e8e2]" />
      <div aria-hidden="true" className="absolute left-[12%] top-[12%] h-10 w-12 rounded-md bg-[#b5e5d8]" />
      <div aria-hidden="true" className="absolute right-[20%] top-[12%] h-8 w-10 rounded-md bg-[#b5e5d8]" />
      <div aria-hidden="true" className="absolute bottom-[14%] left-[20%] h-8 w-14 rounded-md bg-[#b5e5d8]" />
      <span className="absolute left-[58%] top-[28%] grid size-12 -translate-x-1/2 place-items-center rounded-full bg-[#e64c44] text-white shadow-lg shadow-red-900/20">
        <MapPin aria-hidden="true" className="size-6" fill="currentColor" />
      </span>
      <div className="absolute bottom-4 left-4 rounded-xl bg-white/95 px-4 py-3 shadow-md">
        <p className="text-[0.6rem] font-bold uppercase tracking-wider text-[#078f8e]">Find us nearby</p>
        <p className="mt-1 text-sm font-extrabold text-[#073f3e]">Your local print center</p>
      </div>
      <span className="absolute bottom-4 right-4 rounded-lg bg-[#003b39] px-3 py-2 text-[0.65rem] font-bold text-white">INKOGNITO</span>
    </section>
  );
}
