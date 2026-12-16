import AboutCallToAction from "@/components/landingpage/about/AboutCallToAction";
import AboutDifferencesSection from "@/components/landingpage/about/AboutDifferencesSection";
import AboutHero from "@/components/landingpage/about/AboutHero";
import LandingHeader from "@/components/landingpage/LandingHeader";
import LandingFooter from "@/components/landingpage/LandingFooter";
import MissionVisionSection from "@/components/landingpage/about/MissionVisionSection";
import OurStorySection from "@/components/landingpage/about/OurStorySection";

export default function AboutPage() {
  return (
    <div className="min-h-screen bg-[#e7fbf8] pb-24 text-[#073f3e] md:pb-0">
      <LandingHeader />
      <main>
        <AboutHero />
        <MissionVisionSection />
        <OurStorySection />
        <AboutDifferencesSection />
        <AboutCallToAction />
      </main>
      <LandingFooter />
    </div>
  );
}
