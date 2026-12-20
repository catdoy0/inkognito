import AboutCallToAction from "@/app/landingpage/_components/about/AboutCallToAction";
import AboutDifferencesSection from "@/app/landingpage/_components/about/AboutDifferencesSection";
import AboutHero from "@/app/landingpage/_components/about/AboutHero";
import MissionVisionSection from "@/app/landingpage/_components/about/MissionVisionSection";
import OurStorySection from "@/app/landingpage/_components/about/OurStorySection";

export default function AboutPage() {
  return (
    <>
      <AboutHero />
      <MissionVisionSection />
      <OurStorySection />
      <AboutDifferencesSection />
      <AboutCallToAction />
    </>
  );
}
