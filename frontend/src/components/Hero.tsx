import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Github, Zap, Check } from "lucide-react";
import DashboardPreview from "./DashboardPreview";
import { useAuth } from "@/contexts/AuthContext";
import { useSearchParams } from "react-router-dom";
import { useEffect } from "react";
import { toast } from "sonner";

const Hero = () => {
  const { login, isLoading } = useAuth();
  const [searchParams] = useSearchParams();

  useEffect(() => {
    const error = searchParams.get('error');
    if (error) {
      toast.error(`Authentication failed: ${error}`);
    }
  }, [searchParams]);

  return (
    <section className="relative min-h-screen flex items-center justify-center overflow-hidden pt-16">
      {/* Gradient Background */}
      <div className="absolute inset-0 bg-gradient-to-br from-primary via-accent/20 to-background -z-10" 
           style={{ backgroundImage: 'var(--gradient-mesh)' }} />
      
      {/* Content Container */}
      <div className="container mx-auto px-4 py-20 lg:py-32">
        <div className="grid lg:grid-cols-2 gap-12 lg:gap-16 items-center">
          
          {/* Left: Text Content */}
          <div className="animate-slide-in-up space-y-8">
            {/* Badge */}
            <Badge variant="secondary" className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium">
              <Github className="w-4 h-4" />
              100% Open Source • 1.2k GitHub Stars
            </Badge>
            {/* Headlines */}
            <div className="space-y-4">
              <h1 className="text-5xl lg:text-7xl font-bold text-primary leading-tight">
                Tame Your Reddit Saved Posts
              </h1>
              <h2 className="text-2xl lg:text-3xl text-muted-foreground font-medium">
                The search engine for your Reddit saved posts
              </h2>
            </div>
            {/* Description */}
            <p className="text-lg text-muted-foreground leading-relaxed max-w-xl">
              Savvitic is the open-source tool that gives you a powerful search engine and reminder system for your Reddit saves. Organize, search, and resurface your saved posts in one clean dashboard.
            </p>
            {/* CTA Buttons */}
            <div className="flex flex-col sm:flex-row gap-4">
              <Button 
                size="lg" 
                className="bg-accent hover:bg-accent-light text-accent-foreground text-lg px-8 py-6 shadow-lg hover-lift"
                onClick={login}
                disabled={isLoading}
              >
                <Zap className="w-5 h-5 mr-2" />
                {isLoading ? 'Connecting...' : 'Get Started - It\'s Free'}
              </Button>
              <Button 
                size="lg" 
                variant="outline" 
                className="text-lg px-8 py-6 border-2 hover-lift"
                onClick={() => window.open('https://github.com/yourusername/savvitic', '_blank')}
              >
                <Github className="w-5 h-5 mr-2" />
                View on GitHub
              </Button>
            </div>
            {/* Trust Badges */}
            <div className="flex flex-wrap gap-6 text-sm text-muted-foreground">
              <div className="flex items-center gap-2">
                <Check className="w-5 h-5 text-success" />
                <span>No credit card required</span>
              </div>
              <div className="flex items-center gap-2">
                <Check className="w-5 h-5 text-success" />
                <span>Connect in 60 seconds</span>
              </div>
              <div className="flex items-center gap-2">
                <Check className="w-5 h-5 text-success" />
                <span>MIT License</span>
              </div>
            </div>
          </div>
          {/* Right: Dashboard Preview */}
          <div className="animate-fade-in animate-float">
            <DashboardPreview />
          </div>
        </div>
      </div>
    </section>
  );
};

export default Hero;