const differences = [
  {
    title: "Smart File & ID Detection",
    description: "Automatically distinguishes between documents and photos. Upload a photo, and our AI detects a single face and crops it into a perfect 1x1 ID photo (1x1 or 2x2 inches).",
  },
  {
    title: "Instant Transparent Pricing",
    description: "Upload your files, choose black-and-white or color preferences, and get an immediate, itemized cost estimate before printing.",
  },
  {
    title: "Credit-Based Convenience",
    description: "Top up credits over the counter and print anytime. Charges are automatically deducted upon order confirmation.",
  },
  {
    title: "Fast In-Store Pickup",
    description: "Submit print jobs remotely or in-store, receive a unique Order ID, and collect your finished prints directly at the counter.",
  },
];

export default function AboutDifferencesSection() {
  return (
    <section className="bg-[#e7fbf8] px-5 py-14 text-[#073f3e] transition-colors dark:bg-[#003b39] dark:text-white sm:px-8 sm:py-16">
      <div className="mx-auto max-w-6xl">
        <h2 className="text-center text-3xl font-extrabold sm:text-4xl">What Makes Inkognito Different?</h2>
        <ul className="mt-8 grid gap-x-10 gap-y-6 sm:grid-cols-2">
          {differences.map((item) => (
            <li key={item.title} className="text-sm leading-6 text-slate-700 dark:text-teal-50/90">
              <strong className="text-[#073f3e] dark:text-[#75fff5]">{item.title}: </strong>{item.description}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
