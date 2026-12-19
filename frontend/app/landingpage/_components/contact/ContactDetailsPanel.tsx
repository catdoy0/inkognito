import { Clock3, Headphones, MapPin, Printer } from "lucide-react";

const contactDetails = [
  { icon: MapPin, title: "Find a print center", description: "Visit your local Inkognito self-service print station." },
  { icon: Headphones, title: "Order support", description: "Have your order details ready so our team can help." },
  { icon: Clock3, title: "Service hours", description: "Availability depends on the print center you visit." },
];

export default function ContactDetailsPanel() {
  return (
    <section aria-labelledby="contact-details-title" className="rounded-2xl bg-white p-5 text-[#073f3e] shadow-xl transition-colors dark:bg-[#003b39] dark:text-white sm:p-6">
      <div className="flex items-center gap-3 border-b border-teal-100 pb-4 dark:border-teal-800">
        <span className="grid size-10 place-items-center rounded-xl bg-[#d9fbf4] text-[#078f8e] dark:bg-[#075b58] dark:text-[#75fff5]"><Printer aria-hidden="true" className="size-5" /></span>
        <div>
          <h2 id="contact-details-title" className="font-extrabold">Inkognito Support</h2>
          <p className="text-xs text-slate-500 dark:text-teal-100/75">How can we help you today?</p>
        </div>
        <span className="ml-auto rounded-full bg-[#e6fbf1] px-3 py-1 text-[0.65rem] font-bold text-emerald-700">Here to help</span>
      </div>
      <ul className="mt-2 divide-y divide-slate-100 dark:divide-teal-900">
        {contactDetails.map(({ icon: Icon, title, description }) => (
          <li key={title} className="flex gap-3 py-3">
            <span className="mt-0.5 grid size-8 shrink-0 place-items-center rounded-lg bg-[#eefbf8] text-[#078f8e] dark:bg-[#075b58] dark:text-[#75fff5]"><Icon aria-hidden="true" className="size-4" /></span>
            <div><h3 className="text-sm font-bold">{title}</h3><p className="mt-0.5 text-xs leading-5 text-slate-500 dark:text-teal-100/75">{description}</p></div>
          </li>
        ))}
      </ul>
    </section>
  );
}
