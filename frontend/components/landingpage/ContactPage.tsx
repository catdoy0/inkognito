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
import LandingFooter from "@/components/landingpage/LandingFooter";
import LandingHeader from "@/components/landingpage/LandingHeader";

export default function ContactPage() {
  const [selectedTopic, setSelectedTopic] = useState<ContactTopic>("");

  return (
    <div className="min-h-screen bg-[#e7fbf8] pb-24 text-[#073f3e] md:pb-0">
      <LandingHeader />
      <main>
        <section className="relative isolate overflow-hidden bg-gradient-to-br from-[#0bbdb6] via-[#078f8e] to-[#087b7c] px-5 py-10 sm:px-8 sm:py-14">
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
      </main>
      <LandingFooter />
    </div>
  );
}
