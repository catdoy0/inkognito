import Link from "next/link";
import { Printer } from "lucide-react";

export default function Logo1() {
  return (
    <Link
      href="/landingpage/homepage"
      className="flex items-center gap-3 rounded-lg focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-cyan-300"
      aria-label="Inkognito home"
    >
      <span className="grid size-11 place-items-center rounded-lg border border-white/40 bg-white/10">
        <Printer aria-hidden="true" className="size-7 text-cyan-100" />
      </span>
      <span>
        <span className="block text-2xl font-bold leading-none tracking-tight">InKognito</span>
        <span className="mt-1 block text-[0.55rem] font-semibold tracking-[0.12em] text-teal-100/80">
          SELF-SERVICE AUTOMATED PRINTING
        </span>
      </span>
    </Link>
  );
}
