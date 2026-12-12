import Link from "next/link";
import {
  ArrowRight,
  Printer,
  Upload,
  Wallet,
  Crop,
} from "lucide-react";

import DarkModeButton from "@/components/common/widgets/DarkModeButton";
import LandingFeatureCard from "@/components/landingpage/LandingFeatureCard";

const features = [
  {
    icon: Upload,
    title: "Cloud & Mobile Upload",
    description:
      "Scan a QR code at the web or upload directly from Google Drive, PDF, Word, or image files prior to arrival.",
  },
  {
    icon: Crop,
    title: "Auto-Crop Picture",
    description:
      "Enable auto-crop to let our AI detect and frame your face perfectly for quick printing. Make sure only one person is in the photo to avoid processing errors.",
  },
  {
    icon: Wallet,
    title: "Inkognito Credit Wallet",
    description:
      "Your account uses a simple credit wallet. You can easily add more credits anytime by topping up over the counter.",
  },
];

const projectMembers = [
  "Angeles, Aljean Mark",
  "Bodonia, Ella Joy",
  "Casenillo, Dwayne Rupert",
  "Estrella, Joseph Gabrielle",
  "Montiman, Ruzel",
  "Naelgas, Sherwin Lloyd",
  "Navea, Romelle",
  "Taeza, Rex",
];

function LandingHeader() {
  return (
    <header className="bg-[#003b39] text-white shadow-lg shadow-teal-950/20">
      <div className="mx-auto flex max-w-screen-2xl flex-wrap items-center justify-between gap-x-8 gap-y-3 px-5 py-4 sm:px-8 lg:px-12">
        <Link
          href="/landingpage/homepage"
          className="flex items-center gap-3 rounded-lg focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-cyan-300"
          aria-label="Inkognito home"
        >
          <span className="grid size-11 place-items-center rounded-lg border border-white/40 bg-white/10">
            <Printer aria-hidden="true" className="size-7 text-cyan-100" />
          </span>
          <span>
            <span className="block text-2xl font-bold leading-none tracking-tight">
              InKognito
            </span>
            <span className="mt-1 block text-[0.55rem] font-semibold tracking-[0.12em] text-teal-100/80">
              SELF-SERVICE AUTOMATED PRINTING
            </span>
          </span>
        </Link>

        <nav
          aria-label="Main navigation"
          className="order-3 flex w-full items-center justify-center gap-6 text-sm font-semibold sm:gap-9 md:order-none md:w-auto"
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
          <Link className="transition-colors hover:text-cyan-300" href="#about">
            About Us
          </Link>
        </nav>

        <div className="ml-auto flex items-center gap-2 md:ml-0">
          <DarkModeButton className="text-teal-100 hover:bg-white/10 hover:text-white" />
          <Link
            href="/auth/signin"
            className="rounded-full bg-[#c8fffb] px-7 py-2 text-xs font-extrabold text-[#003b39] shadow-sm transition hover:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cyan-300"
          >
            LOG IN
          </Link>
        </div>
      </div>
    </header>
  );
}

function HeroSection() {
  return (
    <section className="relative isolate overflow-hidden bg-gradient-to-br from-[#0bbdb6] via-[#078f8e] to-[#087b7c] text-white dark:from-[#075b5a] dark:via-[#064c4c] dark:to-[#033b3d]">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute -right-20 top-5 size-80 rounded-full bg-cyan-300/10" />
        <div className="absolute right-[20%] top-4 size-48 rounded-full bg-cyan-200/10" />
        <div className="absolute -bottom-40 left-[42%] h-72 w-[46rem] rotate-[-12deg] bg-cyan-300/15" />
      </div>

      <div className="relative mx-auto grid max-w-screen-2xl items-center gap-10 px-5 py-16 sm:px-8 md:py-24 lg:grid-cols-[0.9fr_1.1fr] lg:gap-16 lg:px-12">
        <div className="relative mx-auto flex aspect-square w-full max-w-[22rem] items-center justify-center sm:max-w-[26rem] lg:max-w-[30rem]">
          <div aria-hidden="true" className="absolute inset-3 rounded-3xl bg-[#006e6d]/40 shadow-2xl shadow-teal-950/25" />
          <div className="relative grid size-56 place-items-center rounded-[2rem] border border-white/25 bg-[#b8f5f2] text-[#064c4c] shadow-xl sm:size-64 lg:size-72">
            <Printer aria-hidden="true" className="size-40 sm:size-48 lg:size-56" strokeWidth={1.6} />
            <span className="absolute right-8 top-12 flex gap-2 lg:right-10 lg:top-14">
              <span className="size-3 rounded-full bg-[#ff645f]" />
              <span className="size-3 rounded-full bg-white" />
            </span>
            <span className="absolute bottom-8 left-8 right-8 h-4 rounded-sm bg-[#078f8e]" />
          </div>
        </div>

        <div className="text-center lg:text-left">
          <p className="mb-3 text-xs font-bold tracking-[0.28em] text-cyan-100">
            FAST · SIMPLE · SECURE
          </p>
          <h1 className="text-4xl font-extrabold uppercase leading-[1.08] tracking-tight sm:text-5xl xl:text-6xl">
            Smart printing
            <span className="mt-2 block text-[#c5fffb]">that&apos;s all fast &amp; secure</span>
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-sm leading-6 text-white/90 sm:text-base lg:mx-0">
            Inkognito automated self-service printing is great for printing
            multi-page research documents, assignments, or generating instant ID
            photos. Upload files directly from your phone or click your
            documents from your local terminal.
          </p>
          <Link
            href="/auth/signin"
            className="mt-7 inline-flex min-h-12 items-center justify-center gap-3 rounded-xl bg-[#c8fffb] px-7 py-3 text-sm font-extrabold text-[#063f3e] shadow-lg shadow-teal-950/20 transition hover:-translate-y-0.5 hover:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
          >
            START PRINTING NOW <ArrowRight aria-hidden="true" className="size-4" />
          </Link>
        </div>
      </div>
    </section>
  );
}

function BenefitsSection() {
  return (
    <section
      id="about"
      className="bg-[#e7fbf8] px-5 py-14 text-[#073f3e] transition-colors dark:bg-[#003b39] dark:text-white sm:px-8 sm:py-16"
    >
      <div className="mx-auto max-w-screen-2xl lg:px-4">
        <div className="mb-16 text-center">
          <h2 className="text-3xl font-extrabold sm:text-4xl">
            Why Use <span className="text-[#079d98] dark:text-[#35e4dc]">Inkognito?</span>
          </h2>
          <p className="mx-auto mt-2 max-w-xl text-sm text-slate-600 dark:text-teal-100/90 sm:text-base">
            Lightning-fast cloud printing with zero friction and absolute
            document security.
          </p>
        </div>

        <div className="grid gap-14 sm:grid-cols-2 sm:gap-x-6 lg:grid-cols-3">
          {features.map((feature) => (
            <LandingFeatureCard key={feature.title} {...feature} />
          ))}
        </div>
      </div>
    </section>
  );
}

function SignupBanner() {
  return (
    <section className="relative overflow-hidden bg-[#69e8df] px-5 py-12 text-[#063f3e] dark:bg-[#087d78] dark:text-white sm:px-8">
      <div aria-hidden="true" className="pointer-events-none absolute -left-20 -top-28 size-72 rounded-full bg-white/20" />
      <div className="relative mx-auto flex max-w-screen-2xl flex-col items-center justify-between gap-6 sm:flex-row lg:px-4">
        <div className="text-center sm:text-left">
          <h2 className="text-3xl font-extrabold tracking-tight">
            Try <span className="text-[#008f8b] dark:text-[#75fff5]">INKOGNITO</span> Today!
          </h2>
          <p className="mt-1 font-semibold text-[#087d78] dark:text-teal-50">
            Print in a faster way!
          </p>
        </div>
        <div className="flex flex-wrap justify-center gap-3">
          <Link
            href="/auth/signin"
            className="min-w-28 rounded-lg bg-[#c8fffb] px-6 py-3 text-center text-xs font-extrabold text-[#063f3e] shadow-sm transition hover:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#063f3e]"
          >
            SIGN IN
          </Link>
          <Link
            href="/auth/signup"
            className="min-w-28 rounded-lg bg-[#002f2e] px-6 py-3 text-center text-xs font-extrabold text-white shadow-sm transition hover:bg-[#064c4b] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#063f3e]"
          >
            SIGN UP
          </Link>
        </div>
      </div>
    </section>
  );
}

function LandingFooter() {
  return (
    <footer className="relative isolate overflow-hidden bg-[#003b39] px-5 py-12 text-white sm:px-8 sm:py-14">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute -left-[8%] -top-[65%] h-[190%] w-[34%] rotate-[-32deg] bg-white/[0.055]" />
        <div className="absolute left-[28%] -top-[58%] h-[195%] w-[37%] rotate-[29deg] bg-white/[0.06]" />
        <div className="absolute right-[8%] -top-[68%] h-[190%] w-[34%] rotate-[-29deg] bg-white/[0.045]" />
      </div>
      <div className="relative mx-auto grid max-w-screen-2xl gap-10 sm:grid-cols-[minmax(210px,0.8fr)_2fr] sm:items-center sm:gap-12">
        <div>
          <Link href="/landingpage/homepage" className="inline-flex items-center gap-2">
            <Printer aria-hidden="true" className="size-9 text-cyan-100" />
            <span>
              <span className="block text-2xl font-bold leading-none">InKognito</span>
              <span className="mt-1 block text-[0.5rem] tracking-wider text-teal-100/75">
                SELF-SERVICE AUTOMATED PRINTING
              </span>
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
          <Link
            href="/landingpage/contact"
            className="mt-5 inline-block text-base font-bold text-cyan-300 transition hover:text-white"
          >
            CONTACT US+
          </Link>
        </div>

        <div id="team">
          <h2 className="mb-2 text-base font-bold text-white">
            Project Members
          </h2>
          <div className="grid gap-x-8 text-sm leading-6 text-white/90 sm:grid-cols-2 sm:text-base">
            <ul>
              {projectMembers.slice(0, 4).map((member) => (
                <li key={member}>{member}</li>
              ))}
            </ul>
            <ul>
              {projectMembers.slice(4).map((member) => (
                <li key={member}>{member}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </footer>
  );
}

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#e7fbf8] text-[#073f3e] transition-colors dark:bg-[#002f2e] dark:text-white">
      <LandingHeader />
      <main>
        <HeroSection />
        <BenefitsSection />
        <SignupBanner />
      </main>
      <LandingFooter />
    </div>
  );
}
