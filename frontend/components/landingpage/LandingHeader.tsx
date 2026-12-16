import Link from "next/link";

import DarkModeButton from "@/components/common/widgets/DarkModeButton";
import Logo1 from "@/components/landingpage/Logo1";

export default function LandingHeader() {
  return (
    <header className="bg-[#003b39] text-white shadow-lg shadow-teal-950/20">
      <div className="mx-auto flex max-w-screen-2xl flex-wrap items-center justify-between gap-x-8 gap-y-3 px-5 py-4 sm:px-8 lg:px-12">
        <Logo1 />
        <nav aria-label="Main navigation" className="order-3 flex w-full items-center justify-center gap-6 text-sm font-semibold sm:gap-9 max-md:hidden md:order-none md:w-auto">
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
