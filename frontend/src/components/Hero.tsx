import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Github, Zap, Check, ArrowRight, LayoutDashboard, Sparkles, TrendingUp } from "lucide-react";
import DashboardPreview from "./DashboardPreview";
import { useAuth } from "@/contexts/AuthContext";
import { useSearchParams, useNavigate } from "react-router-dom";
import { useEffect } from "react";
import { toast } from "sonner";
import { Card, CardContent } from "@/components/ui/card";

const Hero = () => {
  const { user, login, isLoading } = useAuth();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  useEffect(() => {
    const error = searchParams.get('error');
    if (error) {
      toast.error(`Authentication failed: ${error}`);
    }
  }, [searchParams]);

  // Logged-in user view
  if (user) {
    return (
      <section className="relative min-h-screen flex items-center justify-center overflow-hidden pt-16">
        {/* Gradient Background */}
        <div className="absolute inset-0 bg-gradient-to-br from-primary/10 via-accent/5 to-background -z-10" />

        {/* Content Container */}
        <div className="container mx-auto px-4 py-20 lg:py-32">
          <div className="max-w-5xl mx-auto text-center space-y-8 animate-slide-in-up">

            {/* Welcome Badge */}
            <Badge variant="secondary" className="inline-flex items-center gap-2 px-6 py-3 text-base font-medium">
              <Sparkles className="w-5 h-5" />
              Welcome back, {user.username}!
            </Badge>

            {/* Headline */}
            <div className="space-y-4">
              <h1 className="text-5xl lg:text-7xl font-bold bg-gradient-to-r from-primary via-accent to-primary bg-clip-text text-transparent leading-tight">
                Ready to Dive Back In?
              </h1>
              <p className="text-xl lg:text-2xl text-muted-foreground max-w-3xl mx-auto">
                Your Reddit saves are waiting. Organize, search, and never lose track of what matters.
              </p>
            </div>

            {/* Quick Stats Cards */}
            <div className="grid md:grid-cols-3 gap-6 max-w-3xl mx-auto pt-8">
              <Card className="border-2 hover:border-primary/50 transition-all hover-lift">
                <CardContent className="pt-6">
                  <div className="text-center space-y-2">
                    <div className="text-4xl font-bold text-primary">
                      {user.has_reddit_auth ? "✓" : "○"}
                    </div>
                    <p className="text-sm font-medium">Reddit Connected</p>
                    <p className="text-xs text-muted-foreground">
                      {user.has_reddit_auth ? "All set!" : "Ready to connect"}
                    </p>
                  </div>
                </CardContent>
              </Card>

              <Card className="border-2 hover:border-accent/50 transition-all hover-lift">
                <CardContent className="pt-6">
                  <div className="text-center space-y-2">
                    <div className="text-4xl font-bold text-accent flex items-center justify-center gap-2">
                      <TrendingUp className="w-8 h-8" />
                    </div>
                    <p className="text-sm font-medium">Your Dashboard</p>
                    <p className="text-xs text-muted-foreground">
                      Manage your saves
                    </p>
                  </div>
                </CardContent>
              </Card>

              <Card className="border-2 hover:border-primary/50 transition-all hover-lift">
                <CardContent className="pt-6">
                  <div className="text-center space-y-2">
                    <div className="flex justify-center">
                      <img
                        src="/savvitic-logo.svg"
                        alt="Savvitic"
                        className="h-10 w-auto"
                      />
                    </div>
                    <p className="text-sm font-medium">Powered by You</p>
                    <p className="text-xs text-muted-foreground">
                      Open source & free
                    </p>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Primary CTA */}
            <div className="flex flex-col sm:flex-row gap-4 justify-center items-center pt-8">
              <Button
                size="lg"
                className="bg-gradient-to-r from-primary to-accent hover:opacity-90 text-white text-lg px-10 py-7 shadow-2xl hover-lift"
                onClick={() => navigate('/dashboard')}
              >
                <LayoutDashboard className="w-5 h-5 mr-2" />
                Go to Dashboard
                <ArrowRight className="w-5 h-5 ml-2" />
              </Button>
              <Button
                size="lg"
                variant="outline"
                className="text-lg px-10 py-7 border-2 hover-lift"
                onClick={() => navigate('/settings')}
              >
                Manage Settings
              </Button>
            </div>

            {/* Quick Actions */}
            <div className="flex flex-wrap justify-center gap-4 text-sm text-muted-foreground pt-4">
              <button
                onClick={() => navigate('/reminders')}
                className="flex items-center gap-2 hover:text-primary transition-colors"
              >
                <Check className="w-4 h-4" />
                <span>View Reminders</span>
              </button>
              <button
                onClick={() => window.open('https://github.com/maniishbhusal/Savvitic', '_blank')}
                className="flex items-center gap-2 hover:text-primary transition-colors"
              >
                <Github className="w-4 h-4" />
                <span>Star on GitHub</span>
              </button>
            </div>
          </div>
        </div>
      </section>
    );
  }

  // Non-logged-in user view (original)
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
              100% Open Source • MIT Licensed
            </Badge>
            {/* Headlines */}
            <div className="space-y-4">
              <h1 className="text-5xl lg:text-7xl font-bold text-primary leading-tight">
                Organize Your Reddit Saved Posts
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
                className="bg-gradient-to-r from-primary to-accent hover:opacity-90 text-white text-lg px-8 py-6 shadow-lg hover-lift"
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
                onClick={() => window.open('https://github.com/maniishbhusal/Savvitic', '_blank')}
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
