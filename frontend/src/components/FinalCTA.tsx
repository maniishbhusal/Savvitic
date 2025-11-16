import { Button } from "@/components/ui/button";
import { Check, Zap, LayoutDashboard, ArrowRight } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { useNavigate } from "react-router-dom";

const FinalCTA = () => {
  const { user, login, isLoading } = useAuth();
  const navigate = useNavigate();

  return (
    <section className="py-20 lg:py-32 relative overflow-hidden bg-gradient-to-br from-primary via-primary-light to-primary-lighter">
      {/* Animated Grid Background */}
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#ffffff0a_1px,transparent_1px),linear-gradient(to_bottom,#ffffff0a_1px,transparent_1px)] bg-[size:4rem_4rem] -z-10" />

      {/* Glowing Orbs */}
      <div className="absolute inset-0 overflow-hidden -z-10">
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-accent/30 rounded-full blur-3xl animate-float" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-reddit/20 rounded-full blur-3xl animate-float" style={{ animationDelay: "1.5s" }} />
        <div className="absolute top-1/2 left-1/2 w-64 h-64 bg-accent-light/20 rounded-full blur-3xl animate-float" style={{ animationDelay: "0.5s" }} />
      </div>

      {/* Spotlight Effect */}
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,transparent_0%,rgba(0,0,0,0.4)_100%)] -z-10" />

      <div className="container mx-auto px-4">
        <div className="max-w-4xl mx-auto text-center space-y-8 animate-fade-in">
          {user ? (
            /* Logged-in User CTA */
            <>
              {/* Main Headline */}
              <h2 className="text-5xl lg:text-6xl font-bold text-white leading-tight">
                Your Dashboard Awaits
              </h2>

              {/* Subheadline */}
              <p className="text-xl lg:text-2xl text-white/90 max-w-2xl mx-auto leading-relaxed">
                Organize your saved posts, set reminders, and never lose track of important content again.
              </p>

              {/* CTA Button */}
              <div className="pt-4">
                <Button
                  size="lg"
                  className="bg-white text-primary hover:bg-white/90 text-xl px-12 py-8 shadow-2xl hover-lift font-bold"
                  onClick={() => navigate('/dashboard')}
                >
                  <LayoutDashboard className="w-6 h-6 mr-2" />
                  Go to Dashboard
                  <ArrowRight className="w-6 h-6 ml-2" />
                </Button>
              </div>

              {/* Quick Stats */}
              <div className="flex flex-wrap items-center justify-center gap-8 pt-6 text-white/90">
                <div className="flex items-center gap-2">
                  <Check className="w-6 h-6 text-success" />
                  <span className="text-lg font-medium">Powerful search</span>
                </div>
                <div className="flex items-center gap-2">
                  <Check className="w-6 h-6 text-success" />
                  <span className="text-lg font-medium">Smart reminders</span>
                </div>
                <div className="flex items-center gap-2">
                  <Check className="w-6 h-6 text-success" />
                  <span className="text-lg font-medium">Tag & organize</span>
                </div>
              </div>
            </>
          ) : (
            /* Non-logged-in User CTA */
            <>
              {/* Main Headline */}
              <h2 className="text-5xl lg:text-6xl font-bold text-white leading-tight">
                Stop Searching. Start Finding.
              </h2>

              {/* Subheadline */}
              <p className="text-xl lg:text-2xl text-white/90 max-w-2xl mx-auto leading-relaxed">
                Join hundreds of Reddit power users who have Organized their saved posts.
              </p>

              {/* CTA Button */}
              <div className="pt-4">
                <Button
                  size="lg"
                  className="bg-white text-primary hover:bg-white/90 text-xl px-12 py-8 shadow-2xl hover-lift font-bold"
                  onClick={login}
                  disabled={isLoading}
                >
                  <Zap className="w-6 h-6 mr-2" />
                  {isLoading ? "Connecting..." : "Connect Your Reddit Account Now"}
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
            </>
          )}
        </div>
      </div>
    </section>
  );
};

export default FinalCTA;
