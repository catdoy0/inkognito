import DecorativeBand from "@/app/landingpage/_components/decorative/DecorativeBand";
import DecorativeOrb from "@/app/landingpage/_components/decorative/DecorativeOrb";

export default function AboutHero() {
  return (
    <section className="relative isolate overflow-hidden bg-gradient-to-br from-[#0bbdb6] via-[#078f8e] to-[#087b7c] px-5 pb-28 pt-12 text-[#003b39] transition-colors dark:from-[#075b5a] dark:via-[#064c4c] dark:to-[#033b3d] dark:text-white sm:px-8 sm:pb-32 sm:pt-16">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
        <DecorativeOrb className="absolute -right-10 top-4 size-72 bg-[#006e6d]/25 sm:right-0 sm:size-96" />
        <DecorativeOrb className="absolute right-[22%] top-0 size-44 bg-cyan-200/20 sm:size-56" />
        <DecorativeBand className="absolute -bottom-44 left-[48%] h-72 w-[48rem] rotate-[-12deg] bg-cyan-300/20" />
      </div>
      <div className="relative mx-auto max-w-screen-2xl lg:px-4">
        <p className="text-xs font-bold tracking-[0.24em] text-white/80">PRINTING MADE PERSONAL</p>
        <h1 className="mt-3 max-w-3xl text-4xl font-extrabold uppercase leading-[1.05] tracking-tight sm:text-5xl">
          About <span className="text-[#b9fffb]">Inkognito</span> &amp; PolTech
        </h1>
        <p className="mt-3 max-w-xl text-base font-semibold leading-snug sm:text-lg">Revolutionizing local printing, one click at a time.</p>
        <p className="mt-4 max-w-2xl text-sm leading-6 text-white/90">
          Welcome to Inkognito, a self-service automated printing system engineered by PolTech to make document and ID photo printing fast, seamless, and hassle-free.
        </p>
      </div>
    </section>
  );
}
