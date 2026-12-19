import { ArrowRight } from "lucide-react";

import DecorativeBand from "@/app/landingpage/_components/decorative/DecorativeBand";
import LandingAuthTrigger from "@/app/landingpage/_components/LandingAuthTrigger";

export default function AboutCallToAction() {
  return (
    <section className="relative isolate overflow-hidden bg-[#087d78] px-5 py-10 text-white sm:px-8 sm:py-12">
      <DecorativeBand className="absolute -left-12 -top-32 h-64 w-[55%] rotate-[18deg] bg-white/10" />
      <div className="relative mx-auto flex max-w-6xl flex-col items-center justify-between gap-5 sm:flex-row">
        <div className="text-center sm:text-left">
          <h2 className="text-3xl font-extrabold">Try <span className="text-[#75fff5]">INKOGNITO</span> Today!</h2>
          <p className="mt-1 font-semibold text-teal-50">Print in a faster way!</p>
        </div>
        <div className="flex gap-3">
          <LandingAuthTrigger mode="signin" className="inline-flex items-center gap-2 rounded-lg bg-[#c8fffb] px-6 py-3 text-xs font-extrabold text-[#063f3e] transition hover:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white">
            SIGN IN <ArrowRight aria-hidden="true" className="size-4" />
          </LandingAuthTrigger>
          <LandingAuthTrigger mode="signup" className="rounded-lg bg-[#002f2e] px-6 py-3 text-xs font-extrabold text-white transition hover:bg-[#064c4b] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white">SIGN UP</LandingAuthTrigger>
        </div>
      </div>
    </section>
  );
}
