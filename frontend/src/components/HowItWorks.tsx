import { Shield, Download, Search } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

const HowItWorks = () => {
  const steps = [
    {
      number: "1",
      icon: Shield,
      title: "Connect with Reddit",
      description: "Securely log in with your Reddit account using official OAuth",
      visual: "🔐",
      note: "Your password is never stored",
    },
    {
      number: "2",
      icon: Download,
      title: "Import Your Saves",
      description: "We automatically pull in all your saved posts and comments",
      visual: "📥",
      note: "Watch your knowledge base build",
    },
    {
      number: "3",
      icon: Search,
      title: "Search & Organize",
      description: "Instantly find anything. Add notes, tags, and set reminders",
      visual: "✨",
      note: "Your saves, finally usable",
    },
  ];

  return (
    <section className="py-12 md:py-20 lg:py-32">
      <div className="container mx-auto px-4">
        {/* Section Header */}
        <div className="text-center mb-12 md:mb-16 space-y-3 md:space-y-4 animate-fade-in">
          <h2 className="text-3xl md:text-4xl lg:text-5xl font-bold text-primary px-2">
            From Chaos to Control in 3 Steps
          </h2>
          <p className="text-base md:text-xl text-muted-foreground max-w-2xl mx-auto px-4">
            Get started in under a minute. No complex setup required.
          </p>
        </div>

        {/* Steps Timeline */}
        <div className="max-w-5xl mx-auto">
          <div className="grid md:grid-cols-3 gap-6 md:gap-8 relative">
            {/* Connecting Line (Desktop) */}
            <div className="hidden md:block absolute top-24 left-1/4 right-1/4 h-0.5 bg-gradient-to-r from-accent via-accent to-accent opacity-30" />

            {steps.map((step, index) => (
              <div
                key={index}
                className="relative animate-slide-in-up"
                style={{ animationDelay: `${index * 150}ms` }}
              >
                <Card className="border-2 border-border hover:border-accent/50 transition-all hover-lift h-full">
                  <CardContent className="p-6 md:p-8 space-y-4 md:space-y-6 text-center">
                    {/* Number Badge */}
                    <div className="relative inline-block">
                      <div className="w-12 h-12 md:w-16 md:h-16 rounded-full bg-gradient-to-br from-accent to-reddit flex items-center justify-center text-white text-xl md:text-2xl font-bold shadow-lg relative z-10">
                        {step.number}
                      </div>
                      <div className="absolute inset-0 rounded-full bg-gradient-to-br from-accent to-reddit blur-xl opacity-40" />
                    </div>

                    {/* Visual Emoji */}
                    <div className="text-4xl md:text-5xl">{step.visual}</div>

                    {/* Icon */}
                    <div className="inline-flex items-center justify-center w-10 h-10 md:w-12 md:h-12 rounded-xl bg-accent/10">
                      <step.icon className="w-5 h-5 md:w-6 md:h-6 text-accent" />
                    </div>

                    {/* Title */}
                    <h3 className="text-lg md:text-xl font-bold text-primary">
                      {step.title}
                    </h3>

                    {/* Description */}
                    <p className="text-sm md:text-base text-muted-foreground leading-relaxed">
                      {step.description}
                    </p>

                    {/* Note Badge */}
                    <Badge variant="secondary" className="text-xs font-normal">
                      {step.note}
                    </Badge>
                  </CardContent>
                </Card>
              </div>
            ))}
          </div>
        </div>

        {/* User Testimonial */}
        <div className="mt-12 md:mt-16 max-w-3xl mx-auto animate-fade-in">
          <Card className="glass border-2 border-white/30">
            <CardContent className="p-6 md:p-8">
              <div className="flex flex-col md:flex-row gap-4 md:gap-6 items-center">
                <div className="w-12 h-12 md:w-16 md:h-16 rounded-full bg-gradient-to-br from-reddit to-accent flex items-center justify-center text-white text-xl md:text-2xl font-bold shrink-0">
                  u
                </div>
                <div className="text-center md:text-left space-y-2">
                  <p className="text-base md:text-lg text-foreground leading-relaxed italic">
                    "I have over 2,000 saved posts. I finally found that obscure programming solution from 3 years ago in seconds. This is a game-changer."
                  </p>
                  <div className="flex flex-wrap items-center justify-center md:justify-start gap-2">
                    <p className="font-semibold text-reddit">u/DevGuy42</p>
                    <span className="text-muted-foreground">•</span>
                    <Badge variant="outline" className="text-xs">r/programming</Badge>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </section>
  );
};

export default HowItWorks;
