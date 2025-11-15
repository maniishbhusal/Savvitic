import { Code, Server, Shield, Users, Github, Star } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

const OpenSource = () => {
  const benefits = [
    {
      icon: Code,
      title: "Audit the Code",
      description: "Every line is public on our GitHub. See exactly how your data is handled.",
      cta: "View Repository",
      link: "https://github.com/maniishbhusal/Savvitic",
    },
    {
      icon: Server,
      title: "Self-Host Free",
      description: "Run your own instance with full control. No vendor lock-in.",
      cta: "Read Docs",
      link: "https://github.com/maniishbhusal/Savvitic#readme",
    },
    {
      icon: Shield,
      title: "Privacy First",
      description: "We only store what's necessary. Your data is yours. No tracking, no ads.",
      cta: "Privacy Policy",
      link: "#",
    },
    {
      icon: Users,
      title: "Community Driven",
      description: "Suggest features and contribute to the project. Built by users, for users.",
      cta: "Discuss on GitHub",
      link: "https://github.com/maniishbhusal/Savvitic/issues",
    },
  ];

  return (
    <section className="py-20 lg:py-32">
      <div className="container mx-auto px-4">
        {/* Section Header */}
        <div className="text-center mb-16 space-y-4 animate-fade-in">
          <Badge variant="secondary" className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium mb-4">
            <Github className="w-4 h-4" />
            Open Source
          </Badge>
          <h2 className="text-4xl lg:text-5xl font-bold text-primary">
            Built on Trust. Fully Transparent.
          </h2>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
            Open-source isn't just a feature—it's our foundation. Inspect, modify, and host it yourself.
          </p>
        </div>

        {/* Benefits Grid */}
        <div className="grid md:grid-cols-2 gap-6 max-w-5xl mx-auto mb-12">
          {benefits.map((benefit, index) => (
            <Card
              key={index}
              className="border-2 border-border hover:border-accent/50 transition-all hover-lift"
            >
              <CardContent className="p-8 space-y-4">
                <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-accent/20 to-reddit/20 flex items-center justify-center">
                  <benefit.icon className="w-7 h-7 text-accent" />
                </div>
                <h3 className="text-xl font-bold text-primary">
                  {benefit.title}
                </h3>
                <p className="text-muted-foreground leading-relaxed">
                  {benefit.description}
                </p>
                <Button variant="ghost" className="p-0 h-auto text-accent hover:text-accent-light hover:bg-accent/10 font-semibold transition-all px-2 py-1 rounded-md">
                  {benefit.cta} →
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* GitHub Stats Bar */}
        <div className="max-w-5xl mx-auto">
          <Card className="border-2 border-border bg-gradient-to-r from-primary/5 to-accent/5">
            <CardContent className="p-6">
              <div className="flex flex-wrap items-center justify-center gap-8 text-sm">
                {/* <div className="flex items-center gap-2">
                  <Star className="w-5 h-5 text-alert fill-alert" />
                  <span className="font-semibold text-primary">1.2k</span>
                  <span className="text-muted-foreground">GitHub Stars</span>
                </div> */}
                <span className="text-border">|</span>
                <div className="flex items-center gap-2">
                  <Users className="w-5 h-5 text-success" />
                  <span className="font-semibold text-primary">50+</span>
                  <span className="text-muted-foreground">Contributors</span>
                </div>
                <span className="text-border">|</span>
                <div className="flex items-center gap-2">
                  <Code className="w-5 h-5 text-accent" />
                  <Badge variant="outline" className="font-mono text-xs">MIT License</Badge>
                </div>
                <span className="text-border">|</span>
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-success">●</span>
                  <span className="text-muted-foreground">Active Development</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </section>
  );
};

export default OpenSource;
