import AboutCallToAction from "@/components/landingpage/about/AboutCallToAction";
import AboutDifferencesSection from "@/components/landingpage/about/AboutDifferencesSection";
import AboutHero from "@/components/landingpage/about/AboutHero";
import LandingPageShell from "@/components/landingpage/LandingPageShell";
import MissionVisionSection from "@/components/landingpage/about/MissionVisionSection";
import OurStorySection from "@/components/landingpage/about/OurStorySection";

export default function AboutPage() {
  return (
    <LandingPageShell>
      <AboutHero />
      <MissionVisionSection />
      <OurStorySection />
      <AboutDifferencesSection />
      <AboutCallToAction />
    </LandingPageShell>
  );
}
