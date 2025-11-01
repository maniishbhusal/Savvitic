import { Button } from "@/components/ui/button";
import { Check, Zap } from "lucide-react";

const FinalCTA = () => {
  return (
    <section className="py-20 lg:py-32 relative overflow-hidden">
      {/* Gradient Background */}
      <div className="absolute inset-0 bg-gradient-to-br from-primary via-accent/40 to-reddit/30 -z-10" />
      <div className="absolute inset-0 bg-gradient-to-t from-background/20 to-transparent -z-10" />
      
      {/* Floating Particles Effect */}
      <div className="absolute inset-0 overflow-hidden -z-10">
        <div className="absolute top-1/4 left-1/4 w-64 h-64 bg-accent/20 rounded-full blur-3xl animate-float" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-reddit/20 rounded-full blur-3xl animate-float" style={{ animationDelay: "1s" }} />
      </div>

      <div className="container mx-auto px-4">
        <div className="max-w-4xl mx-auto text-center space-y-8 animate-fade-in">
          {/* Main Headline */}
          <h2 className="text-5xl lg:text-6xl font-bold text-white leading-tight">
            Stop Searching. Start Finding.
          </h2>

          {/* Subheadline */}
          <p className="text-xl lg:text-2xl text-white/90 max-w-2xl mx-auto leading-relaxed">
            Join hundreds of Reddit power users who have tamed their saved posts.
          </p>

          {/* CTA Button */}
          <div className="pt-4">
            <Button 
              size="lg" 
              className="bg-white text-primary hover:bg-white/90 text-xl px-12 py-8 shadow-2xl hover-lift font-bold"
            >
              <Zap className="w-6 h-6 mr-2" />
              Connect Your Reddit Account Now
            </Button>
          </div>

          {/* Trust Badges */}
          <div className="flex flex-wrap items-center justify-center gap-8 pt-6 text-white/90">
            <div className="flex items-center gap-2">
              <Check className="w-6 h-6 text-success" />
              <span className="text-lg font-medium">Setup in 2 minutes</span>
            </div>
            <div className="flex items-center gap-2">
              <Check className="w-6 h-6 text-success" />
              <span className="text-lg font-medium">Free forever plan</span>
            </div>
            <div className="flex items-center gap-2">
              <Check className="w-6 h-6 text-success" />
              <span className="text-lg font-medium">No commitment</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default FinalCTA;
