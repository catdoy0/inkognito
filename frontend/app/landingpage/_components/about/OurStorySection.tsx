import DecorativeOrb from "@/app/landingpage/_components/decorative/DecorativeOrb";

export default function OurStorySection() {
  return (
    <section className="relative overflow-hidden bg-[#079d98] px-5 py-14 transition-colors dark:bg-[#075b58] sm:px-8 sm:py-20">
      <DecorativeOrb className="absolute -right-20 top-8 size-72 bg-cyan-300/15 sm:size-96" />
      <DecorativeOrb className="absolute bottom-4 right-[18%] size-16 bg-cyan-200/15" />
      <div className="relative mx-auto max-w-6xl">
        <article className="max-w-3xl bg-white px-6 py-8 text-[#073f3e] shadow-xl transition-colors dark:bg-[#003b39] dark:text-white sm:px-10 sm:py-10 md:w-[72%]">
          <h2 className="text-3xl font-extrabold">Our Story</h2>
          <p className="mt-4 text-sm leading-6 text-slate-700 dark:text-teal-50/90">
            For years, students, workers, and local customers have relied on print shops for crucial school, legal, and workplace documents. Yet traditional printing shops remain bogged down by manual operations. Customers wait in line to send files over messaging apps, wait for shop owners to manually complete page counts and ink coverage, and then wait again for final outputs.
          </p>
          <p className="mt-4 text-sm font-bold leading-6 text-[#073f3e] dark:text-[#75fff5]">We created INKOGNITO to solve this bottleneck.</p>
          <p className="mt-3 text-sm leading-6 text-slate-700 dark:text-teal-50/90">
            By combining modern web, mobile, and kiosk interfaces with custom print server infrastructure (CUPS) and AI image processing, Inkognito delivers effortless file-to-print control, eliminating delays and manual work.
          </p>
        </article>
      </div>
    </section>
  );
}
