import Link from "next/link";
import { Printer } from "lucide-react";

import DecorativeBand from "@/app/landingpage/_components/decorative/DecorativeBand";

const projectMembers = [
  "Angeles, Aljean Mark",
  "Bodonia, Ella Joy",
  "Casenillo, Dwayne Ruper",
  "Estrella, Joseph Gabriel",
  "Montiman, Ruzel",
  "Naelgas, Sherwin Lloyd",
  "Navea, Romelle",
  "Taeza, Rex",
];

export default function LandingFooter() {
  return (
    <footer className="relative isolate overflow-hidden bg-[#003b39] px-5 py-12 text-white sm:px-8 sm:py-14">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
        <DecorativeBand className="absolute -left-[8%] -top-[65%] h-[190%] w-[34%] rotate-[-32deg] bg-white/[0.055]" />
        <DecorativeBand className="absolute left-[28%] -top-[58%] h-[195%] w-[37%] rotate-[29deg] bg-white/[0.06]" />
        <DecorativeBand className="absolute right-[8%] -top-[68%] h-[190%] w-[34%] rotate-[-29deg] bg-white/[0.045]" />
      </div>
      <div className="relative mx-auto grid max-w-screen-2xl gap-10 sm:grid-cols-[minmax(210px,0.8fr)_2fr] sm:items-center sm:gap-12">
        <div>
          <Link href="/landingpage/homepage" className="inline-flex items-center gap-2">
            <Printer aria-hidden="true" className="size-9 text-cyan-100" />
            <span>
              <span className="block text-2xl font-bold leading-none">InKognito</span>
              <span className="mt-1 block text-[0.5rem] tracking-wider text-teal-100/75">SELF-SERVICE AUTOMATED PRINTING</span>
            </span>
          </Link>
          <div role="img" aria-label="X, Facebook, Instagram" className="mt-5 flex items-center gap-5 text-white">
            <span aria-hidden="true" className="text-3xl font-semibold leading-none">X</span>
            <span aria-hidden="true" className="grid size-7 place-items-center rounded-full bg-white text-xl font-bold leading-none text-[#003b39]">f</span>
            <span aria-hidden="true" className="relative size-7 rounded-[8px] border-[3px] border-white">
              <span className="absolute left-1/2 top-1/2 size-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white" />
              <span className="absolute right-0.5 top-0.5 size-1 rounded-full bg-white" />
            </span>
          </div>
          <Link href="/landingpage/contact" className="mt-5 inline-block text-base font-bold text-cyan-300 transition hover:text-white">CONTACT US+</Link>
        </div>
        <div id="team">
          <h2 className="mb-2 text-base font-bold text-white">Project Members</h2>
          <div className="grid gap-x-8 text-sm leading-6 text-white/90 sm:grid-cols-2 sm:text-base">
            <ul>{projectMembers.slice(0, 4).map((member) => <li key={member}>{member}</li>)}</ul>
            <ul>{projectMembers.slice(4).map((member) => <li key={member}>{member}</li>)}</ul>
          </div>
        </div>
      </div>
    </footer>
  );
}
