import Navbar from "@/components/Navbar";
import Hero from "@/components/Hero";
import ProblemSolution from "@/components/ProblemSolution";
import HowItWorks from "@/components/HowItWorks";
import Pricing from "@/components/Pricing";
import OpenSource from "@/components/OpenSource";
import Testimonials from "@/components/Testimonials";
import FAQ from "@/components/FAQ";
import FinalCTA from "@/components/FinalCTA";
import Footer from "@/components/Footer";
import { useScrollAnimation } from "@/hooks/useScrollAnimation";

const Index = () => {
  const problemSection = useScrollAnimation();
  const howItWorksSection = useScrollAnimation();
  const pricingSection = useScrollAnimation();
  const openSourceSection = useScrollAnimation();
  const testimonialsSection = useScrollAnimation();
  const faqSection = useScrollAnimation();

  return (
    <div className="min-h-screen">
      <Navbar />
      <Hero />
      <div
        ref={problemSection.ref}
        className={`transition-all duration-700 ${
          problemSection.isVisible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-10"
        }`}
        id="features"
      >
        <ProblemSolution />
      </div>
      <div
        ref={howItWorksSection.ref}
        className={`transition-all duration-700 ${
          howItWorksSection.isVisible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-10"
        }`}
        id="how-it-works"
      >
        <HowItWorks />
      </div>
      <div
        ref={pricingSection.ref}
        className={`transition-all duration-700 ${
          pricingSection.isVisible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-10"
        }`}
        id="pricing"
      >
        <Pricing />
      </div>
      <div
        ref={openSourceSection.ref}
        className={`transition-all duration-700 ${
          openSourceSection.isVisible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-10"
        }`}
      >
        <OpenSource />
      </div>
      <div
        ref={testimonialsSection.ref}
        className={`transition-all duration-700 ${
          testimonialsSection.isVisible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-10"
        }`}
      >
        <Testimonials />
      </div>
      <div
        ref={faqSection.ref}
        className={`transition-all duration-700 ${
          faqSection.isVisible ? "opacity-100 translate-y-0" : "opacity-0 translate-y-10"
        }`}
        id="faq"
      >
        <FAQ />
      </div>
      <FinalCTA />
      <Footer />
    </div>
  );
};

export default Index;
