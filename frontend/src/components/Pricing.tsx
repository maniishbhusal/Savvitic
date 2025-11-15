import { Check, Zap, Crown, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/contexts/AuthContext";
import { useSubscription } from "@/hooks/useSubscription";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { setPostLoginAction } from "@/utils/postLoginActions";

const Pricing = () => {
  const { user, login, isLoading: authLoading } = useAuth();
  const { data: subscription, isLoading: subscriptionLoading } = useSubscription();
  const navigate = useNavigate();

  const features = {
    free: [
      "Up to 100 saved posts",
      "Power search & filters",
      "Add personal notes",
      "Subreddit organization",
      "1 scheduled reminder",
      "Mobile-friendly interface",
    ],
    pro: [
      "Unlimited saved posts",
      "Unlimited reminders",
      "Advanced search operators",
      "CSV export",
      "Priority support",
      "Early access to features",
    ],
  };

  const sharedFeatures = [
    "Reddit OAuth security",
    "Lightning-fast search",
    "Mobile-friendly",
    "Your data, your control",
  ];

  const handleTryPro = () => {
    if (!user) {
      // Non-logged-in user: Store intention to upgrade and redirect to OAuth
      setPostLoginAction('upgrade', { tier: 'PREMIUM' });
      login();
    } else if (subscription?.tier === 'PREMIUM') {
      // Already Premium: Show friendly message
      toast.info("You're already on the Premium plan! 🎉", {
        description: "Manage your subscription in Settings",
        action: {
          label: 'Go to Settings',
          onClick: () => navigate('/settings'),
        },
      });
    } else {
      // FREE user: Navigate to settings with upgrade parameter
      navigate('/settings?upgrade=true');
    }
  };

  const handleStartFree = () => {
    if (!user) {
      // Non-logged-in user: Just login (FREE is default tier)
      login();
    } else if (subscription?.tier === 'PREMIUM') {
      // Premium user clicking FREE: Show message
      toast.info("You're currently on the Premium plan", {
        description: "You can manage your subscription in Settings",
        action: {
          label: 'Settings',
          onClick: () => navigate('/settings'),
        },
      });
    } else {
      // Already FREE: Navigate to dashboard
      navigate('/dashboard');
    }
  };

  const isLoading = authLoading || subscriptionLoading;
  const isPremium = subscription?.tier === 'PREMIUM';
  const isFree = subscription?.tier === 'FREE';

  return (
    <section className="py-20 lg:py-32 bg-secondary/30">
      <div className="container mx-auto px-4">
        {/* Section Header */}
        <div className="text-center mb-16 space-y-4 animate-fade-in">
          <h2 className="text-4xl lg:text-5xl font-bold text-primary">
            Simple, Transparent Pricing
          </h2>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
            We're open-source because we believe you should own and control your data.
          </p>
        </div>

        {/* Pricing Cards */}
        <div className="grid md:grid-cols-2 gap-8 max-w-4xl mx-auto mb-12">
          {/* Free Plan */}
          <Card className="border-2 border-border hover-lift relative">
            {isFree && (
              <Badge className="absolute -top-3 left-1/2 -translate-x-1/2 bg-gradient-to-r from-primary to-accent text-white px-4 py-1">
                <Crown className="w-3 h-3 mr-1" />
                Current Plan
              </Badge>
            )}
            <CardHeader className="text-center pb-8 space-y-4">
              <CardTitle className="text-2xl font-bold text-primary">Free</CardTitle>
              <div>
                <span className="text-5xl font-bold text-primary">$0</span>
                <span className="text-muted-foreground text-lg">/forever</span>
              </div>
              <p className="text-sm text-muted-foreground">Perfect for getting started</p>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-3">
                <p className="font-semibold text-sm text-muted-foreground uppercase tracking-wide">
                  Core Features
                </p>
                {features.free.map((feature, index) => (
                  <div key={index} className="flex items-start gap-3">
                    <Check className="w-5 h-5 text-success shrink-0 mt-0.5" />
                    <span className="text-foreground">{feature}</span>
                  </div>
                ))}
              </div>
              <Button
                className="w-full"
                size="lg"
                variant="outline"
                onClick={handleStartFree}
                disabled={isLoading}
              >
                {isLoading ? (
                  <>
                    <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                    Loading...
                  </>
                ) : isFree ? (
                  'Current Plan'
                ) : (
                  'Start Free'
                )}
              </Button>
            </CardContent>
          </Card>

          {/* Pro Plan */}
          <Card className="border-2 border-accent shadow-glow relative hover-lift">
            {isPremium ? (
              <Badge className="absolute -top-3 left-1/2 -translate-x-1/2 bg-gradient-to-r from-accent to-reddit text-white px-4 py-1">
                <Crown className="w-3 h-3 mr-1" />
                Current Plan
              </Badge>
            ) : (
              <Badge className="absolute -top-3 left-1/2 -translate-x-1/2 bg-gradient-to-r from-accent to-reddit text-white px-4 py-1">
                Popular
              </Badge>
            )}
            <CardHeader className="text-center pb-8 space-y-4 bg-gradient-to-br from-accent/5 to-reddit/5 rounded-t-xl">
              <CardTitle className="text-2xl font-bold text-primary">Pro</CardTitle>
              <div>
                <span className="text-5xl font-bold bg-gradient-to-r from-accent to-reddit bg-clip-text text-transparent">
                  $5
                </span>
                <span className="text-muted-foreground text-lg">/month</span>
              </div>
              <p className="text-sm text-muted-foreground">For Reddit power users</p>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-3">
                <p className="font-semibold text-sm text-muted-foreground uppercase tracking-wide">
                  Everything in Free, plus:
                </p>
                {features.pro.map((feature, index) => (
                  <div key={index} className="flex items-start gap-3">
                    <Check className="w-5 h-5 text-success shrink-0 mt-0.5" />
                    <span className="text-foreground font-medium">{feature}</span>
                  </div>
                ))}
              </div>
              <Button
                className="w-full bg-gradient-to-r from-accent to-reddit hover:opacity-90 text-white"
                size="lg"
                onClick={handleTryPro}
                disabled={isLoading}
              >
                {isLoading ? (
                  <>
                    <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                    Loading...
                  </>
                ) : isPremium ? (
                  <>
                    <Crown className="w-5 h-5 mr-2" />
                    Current Plan
                  </>
                ) : (
                  <>
                    <Zap className="w-5 h-5 mr-2" />
                    Try Pro
                  </>
                )}
              </Button>
            </CardContent>
          </Card>
        </div>

        {/* Shared Features */}
        <div className="max-w-4xl mx-auto">
          <Card className="border-2 border-border/50 bg-card/50">
            <CardContent className="p-8">
              <p className="text-center font-semibold text-primary mb-6">Both plans include:</p>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
                {sharedFeatures.map((feature, index) => (
                  <div key={index} className="flex flex-col items-center text-center gap-2">
                    <div className="w-10 h-10 rounded-full bg-success/10 flex items-center justify-center">
                      <Check className="w-5 h-5 text-success" />
                    </div>
                    <span className="text-sm text-muted-foreground">{feature}</span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Fine Print */}
        <p className="text-center text-sm text-muted-foreground mt-8">
          No hidden fees • Cancel anytime • 14-day money-back guarantee
        </p>
      </div>
    </section>
  );
};

export default Pricing;
