"use client";

import { FileText, MessageCircle, Printer } from "lucide-react";

import ContactTopicButton from "@/app/landingpage/_components/contact/ContactTopicButton";

export type ContactTopic = "" | "Order support" | "Printing question" | "Other";

interface SupportOptionsProps {
  selectedTopic: ContactTopic;
  onSelectTopic: (topic: ContactTopic) => void;
}

const options: Array<{ icon: typeof FileText; label: ContactTopic }> = [
  { icon: FileText, label: "Order support" },
  { icon: Printer, label: "Printing question" },
  { icon: MessageCircle, label: "Other" },
];

export default function SupportOptions({ selectedTopic, onSelectTopic }: SupportOptionsProps) {
  return (
    <section aria-labelledby="support-options-title" className="rounded-2xl bg-white p-5 text-[#073f3e] shadow-lg transition-colors dark:bg-[#003b39] dark:text-white sm:p-6">
      <h2 id="support-options-title" className="text-lg font-extrabold">Get help</h2>
      <p className="mt-1 text-xs text-slate-500 dark:text-teal-100/75">Choose a topic to help us direct your question.</p>
      <ul className="mt-4 grid gap-2 sm:grid-cols-3">
        {options.map(({ icon: Icon, label }) => (
          <li key={label}>
            <ContactTopicButton
              icon={Icon}
              label={label}
              selected={selectedTopic === label}
              onClick={() => onSelectTopic(label)}
            />
          </li>
        ))}
      </ul>
    </section>
  );
}
