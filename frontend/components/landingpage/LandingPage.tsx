import Link from "next/link";
import {
  ArrowRight,
  Printer,
  Upload,
  Wallet,
  Crop,
} from "lucide-react";

import LandingHeader from "@/components/landingpage/LandingHeader";
import LandingFeatureCard from "@/components/landingpage/LandingFeatureCard";
import LandingFooter from "@/components/landingpage/LandingFooter";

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

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#e7fbf8] pb-24 text-[#073f3e] transition-colors dark:bg-[#002f2e] dark:text-white md:pb-0">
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
