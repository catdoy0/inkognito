import Link from "next/link";
import { Printer } from "lucide-react";

import DarkModeButton from "@/components/common/widgets/DarkModeButton";

export default function LandingHeader() {
  return (
    <header className="bg-[#003b39] text-white shadow-lg shadow-teal-950/20">
      <div className="mx-auto flex max-w-screen-2xl flex-wrap items-center justify-between gap-x-8 gap-y-3 px-5 py-4 sm:px-8 lg:px-12">
        <Link href="/landingpage/homepage" className="flex items-center gap-3 rounded-lg focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-cyan-300" aria-label="Inkognito home">
          <span className="grid size-11 place-items-center rounded-lg border border-white/40 bg-white/10">
            <Printer aria-hidden="true" className="size-7 text-cyan-100" />
          </span>
          <span>
            <span className="block text-2xl font-bold leading-none tracking-tight">InKognito</span>
            <span className="mt-1 block text-[0.55rem] font-semibold tracking-[0.12em] text-teal-100/80">SELF-SERVICE AUTOMATED PRINTING</span>
          </span>
        </Link>
        <nav aria-label="Main navigation" className="order-3 flex w-full items-center justify-center gap-6 text-sm font-semibold sm:gap-9 md:order-none md:w-auto">
          <Link className="transition-colors hover:text-cyan-300" href="/landingpage/homepage">Home</Link>
          <Link className="transition-colors hover:text-cyan-300" href="/dashboard/home">Print</Link>
          <Link className="transition-colors hover:text-cyan-300" href="/landingpage/contact">Contact</Link>
          <Link className="transition-colors hover:text-cyan-300" href="/landingpage/about">About Us</Link>
        </nav>
        <div className="ml-auto flex items-center gap-2 md:ml-0">
          <DarkModeButton className="text-teal-100 hover:bg-white/10 hover:text-white" />
          <Link href="/auth/signin" className="rounded-full bg-[#c8fffb] px-7 py-2 text-xs font-extrabold text-[#003b39] shadow-sm transition hover:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cyan-300">LOG IN</Link>
        </div>
      </div>
    </header>
  );
}
