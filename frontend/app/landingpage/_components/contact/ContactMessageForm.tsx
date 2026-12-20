"use client";

import type { ContactTopic } from "@/app/landingpage/_components/contact/SupportOptions";
import ContactSubmitButton from "@/app/landingpage/_components/contact/ContactSubmitButton";

interface ContactMessageFormProps {
  selectedTopic: ContactTopic;
  onSelectTopic: (topic: ContactTopic) => void;
}

export default function ContactMessageForm({ selectedTopic, onSelectTopic }: ContactMessageFormProps) {
  return (
    <section aria-labelledby="contact-form-title" className="rounded-2xl bg-white p-5 text-[#073f3e] shadow-xl transition-colors dark:bg-[#003b39] dark:text-white sm:p-6">
      <h2 id="contact-form-title" className="text-lg font-extrabold">Send us a message</h2>
      <p className="mt-1 text-xs text-slate-500 dark:text-teal-100/75">Fill in the form and tell us how we can help.</p>
      <form className="mt-4 space-y-3" onSubmit={(event) => event.preventDefault()}>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="block text-xs font-semibold">Name<input name="name" autoComplete="name" placeholder="Your name" className="mt-1.5 w-full rounded-lg border border-slate-200 bg-[#f8fcfb] px-3 py-2.5 text-sm font-normal outline-none transition placeholder:text-slate-400 focus:border-teal-500 focus:ring-2 focus:ring-teal-500/15 dark:border-teal-800 dark:bg-[#07504d] dark:text-white dark:placeholder:text-teal-100/50 dark:focus:border-teal-400" /></label>
          <label className="block text-xs font-semibold">Email<input name="email" type="email" autoComplete="email" placeholder="you@example.com" className="mt-1.5 w-full rounded-lg border border-slate-200 bg-[#f8fcfb] px-3 py-2.5 text-sm font-normal outline-none transition placeholder:text-slate-400 focus:border-teal-500 focus:ring-2 focus:ring-teal-500/15 dark:border-teal-800 dark:bg-[#07504d] dark:text-white dark:placeholder:text-teal-100/50 dark:focus:border-teal-400" /></label>
        </div>
        <label className="block text-xs font-semibold">Topic<select name="topic" value={selectedTopic} onChange={(event) => onSelectTopic(event.target.value as ContactTopic)} className="mt-1.5 w-full rounded-lg border border-slate-200 bg-[#f8fcfb] px-3 py-2.5 text-sm font-normal text-slate-600 outline-none transition focus:border-teal-500 focus:ring-2 focus:ring-teal-500/15 dark:border-teal-800 dark:bg-[#07504d] dark:text-white dark:focus:border-teal-400"><option value="">Select a topic</option><option>Order support</option><option>Printing question</option><option>Other</option></select></label>
        <label className="block text-xs font-semibold">Message<textarea name="message" rows={4} placeholder="How can we help?" className="mt-1.5 h-28 w-full resize-none overflow-y-auto rounded-lg border border-slate-200 bg-[#f8fcfb] px-3 py-2.5 text-sm font-normal outline-none transition placeholder:text-slate-400 focus:border-teal-500 focus:ring-2 focus:ring-teal-500/15 dark:border-teal-800 dark:bg-[#07504d] dark:text-white dark:placeholder:text-teal-100/50 dark:focus:border-teal-400" /></label>
        <div className="flex justify-end"><ContactSubmitButton /></div>
      </form>
    </section>
  );
}
