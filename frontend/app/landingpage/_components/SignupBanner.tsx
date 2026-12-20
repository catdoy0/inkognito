import LandingAuthTrigger from "@/app/landingpage/_components/LandingAuthTrigger";

export default function SignupBanner() {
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
          <LandingAuthTrigger
            mode="signin"
            className="min-w-28 rounded-lg bg-[#c8fffb] text-center text-xs font-extrabold text-[#063f3e] shadow-sm transition hover:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#063f3e]"
          >
            SIGN IN
          </LandingAuthTrigger>
          <LandingAuthTrigger
            mode="signup"
            className="min-w-28 rounded-lg bg-[#002f2e] text-center text-xs font-extrabold text-white shadow-sm transition hover:bg-[#064c4b] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#063f3e]"
          >
            SIGN UP
          </LandingAuthTrigger>
        </div>
      </div>
    </section>
  );
}
