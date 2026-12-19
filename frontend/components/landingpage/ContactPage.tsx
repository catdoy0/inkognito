"use client";

import { useState } from "react";

import AvailabilityCard from "@/components/landingpage/contact/AvailabilityCard";
import ContactBackdrop from "@/components/landingpage/contact/ContactBackdrop";
import ContactCallToAction from "@/components/landingpage/contact/ContactCallToAction";
import ContactDetailsPanel from "@/components/landingpage/contact/ContactDetailsPanel";
import ContactMapIllustration from "@/components/landingpage/contact/ContactMapIllustration";
import ContactMessageForm from "@/components/landingpage/contact/ContactMessageForm";
import ContactPageIntro from "@/components/landingpage/contact/ContactPageIntro";
import SupportOptions, { type ContactTopic } from "@/components/landingpage/contact/SupportOptions";
import LandingPageShell from "@/components/landingpage/LandingPageShell";

export default function ContactPage() {
  const [selectedTopic, setSelectedTopic] = useState<ContactTopic>("");

  return (
    <LandingPageShell>
      <section className="relative isolate overflow-hidden bg-gradient-to-br from-[#0bbdb6] via-[#078f8e] to-[#087b7c] px-5 py-10 transition-colors dark:from-[#075b5a] dark:via-[#064c4c] dark:to-[#033b3d] sm:px-8 sm:py-14">
        <ContactBackdrop />
        <div className="relative mx-auto max-w-6xl">
          <ContactPageIntro />
          <div className="mt-7 grid items-start gap-4 lg:grid-cols-2 lg:gap-5">
            <div className="space-y-4">
              <ContactDetailsPanel />
              <AvailabilityCard />
              <SupportOptions selectedTopic={selectedTopic} onSelectTopic={setSelectedTopic} />
            </div>
            <div className="space-y-4">
              <ContactMapIllustration />
              <ContactMessageForm selectedTopic={selectedTopic} onSelectTopic={setSelectedTopic} />
            </div>
          </div>
        </div>
      </section>
      <ContactCallToAction />
    </LandingPageShell>
  );
}
