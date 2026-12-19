import Link from "next/link";
import { House, Info, Mail, Printer } from "lucide-react";

import DarkModeButton from "@/components/common/widgets/DarkModeButton";
import Logo1 from "@/app/landingpage/_components/Logo1";
import LandingAuthTrigger from "@/app/landingpage/_components/LandingAuthTrigger";

const mobileNavLinks = [
  { label: "Home", href: "/landingpage/homepage", icon: House },
  { label: "Print", href: "/dashboard/home", icon: Printer },
  { label: "About", href: "/landingpage/about", icon: Info },
  { label: "Contact", href: "/landingpage/contact", icon: Mail },
];

export default function LandingHeader() {
  return (
    <>
      <header className="bg-[#003b39] text-white shadow-lg shadow-teal-950/20">
        <div className="mx-auto flex max-w-screen-2xl flex-wrap items-center justify-between gap-x-3 gap-y-3 px-4 py-4 sm:gap-x-4 sm:px-8 md:grid md:grid-cols-[1fr_auto_1fr] lg:px-12">
          <Logo1 compactOnTablet />

          <nav
            aria-label="Main navigation"
            className="hidden items-center gap-6 text-sm font-semibold md:flex md:gap-9"
          >
            <Link className="transition-colors hover:text-cyan-300" href="/landingpage/homepage">
              Home
            </Link>
            <Link className="transition-colors hover:text-cyan-300" href="/dashboard/home">
              Print
            </Link>
            <Link className="transition-colors hover:text-cyan-300" href="/landingpage/contact">
              Contact
            </Link>
            <Link className="transition-colors hover:text-cyan-300" href="/landingpage/about">
              About Us
            </Link>
          </nav>

          <div className="ml-auto flex shrink-0 items-center gap-1.5 sm:gap-2 md:justify-self-end">
            <DarkModeButton className="text-teal-100 hover:bg-white/10 hover:text-white" />
            <LandingAuthTrigger
              mode="signin"
              className="shrink-0 whitespace-nowrap rounded-full bg-[#c8fffb] px-4 py-2 text-xs font-extrabold text-[#003b39] shadow-sm transition hover:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cyan-300 sm:px-7"
            >
              LOGIN
            </LandingAuthTrigger>
          </div>
        </div>
      </header>

      {/* Floating bottom navigation for phones; the desktop nav stays in the header. */}
      <nav
        aria-label="Mobile navigation"
        className="fixed bottom-4 left-1/2 z-50 flex w-[calc(100%-2rem)] max-w-md -translate-x-1/2 items-center justify-around rounded-2xl border border-white/10 bg-[#003b39]/95 px-2 py-2 text-[0.65rem] font-semibold text-white shadow-2xl shadow-teal-950/40 backdrop-blur md:hidden"
      >
        {mobileNavLinks.map(({ label, href, icon: Icon }) => (
          <Link
            key={href}
            href={href}
            className="flex flex-1 flex-col items-center gap-1 rounded-xl px-1 py-2 transition-colors hover:bg-white/10 hover:text-cyan-300 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cyan-300"
          >
            <Icon aria-hidden="true" className="size-5" />
            <span>{label}</span>
          </Link>
        ))}
      </nav>
    </>
  );
}
