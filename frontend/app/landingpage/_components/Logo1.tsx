import Link from "next/link";
import { Printer } from "lucide-react";

interface Logo1Props {
  /** Hide the tagline on tablet widths so the centered desktop nav has room. */
  compactOnTablet?: boolean;
}

export default function Logo1({ compactOnTablet = false }: Logo1Props) {
  return (
    <Link
      href="/landingpage/homepage"
      className="flex items-center gap-2 rounded-lg focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-cyan-300 sm:gap-3"
      aria-label="Inkognito home"
    >
      <span className="grid size-9 place-items-center rounded-lg border border-white/40 bg-white/10 sm:size-11">
        <Printer aria-hidden="true" className="size-6 text-cyan-100 sm:size-7" />
      </span>
      <span>
        <span className="block text-xl font-bold leading-none tracking-tight sm:text-2xl">InKognito</span>
        <span
          className={`mt-1 hidden text-[0.55rem] font-semibold tracking-[0.12em] text-teal-100/80 sm:block ${compactOnTablet ? "md:hidden lg:block" : ""}`}
        >
          SELF-SERVICE AUTOMATED PRINTING
        </span>
      </span>
    </Link>
  );
}
