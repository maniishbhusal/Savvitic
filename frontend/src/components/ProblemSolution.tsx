import { Search, Filter, Bell, LayoutDashboard, X, Check } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

const ProblemSolution = () => {
  const comparisons = [
    {
      problem: {
        icon: X,
        title: "Lost in the void",
        description: "\"I know I saved that amazing tutorial...\"",
      },
      solution: {
        icon: Search,
        title: "Instant search",
        description: "Lightning-fast search across all your saves in milliseconds",
      },
    },
    {
      problem: {
        icon: X,
        title: "Endless scrolling",
        description: "Digging through hundreds of posts manually",
      },
      solution: {
        icon: Filter,
        title: "Smart filters",
        description: "Filter by subreddit, date, keywords, or your own tags",
      },
    },
    {
      problem: {
        icon: X,
        title: "\"I'll read it later\"",
        description: "Saving posts you never actually read",
      },
      solution: {
        icon: Bell,
        title: "Scheduled reminders",
        description: "Get notified when it's time to revisit saved content",
      },
    },
    {
      problem: {
        icon: X,
        title: "Trapped in Reddit",
        description: "No way to organize or annotate your saves",
      },
      solution: {
        icon: LayoutDashboard,
        title: "Your own dashboard",
        description: "Clean interface with notes, tags, and organization tools",
      },
    },
  ];

  return (
    <section className="py-20 lg:py-32 bg-secondary/30">
      <div className="container mx-auto px-4">
        {/* Section Header */}
        <div className="text-center mb-16 space-y-4 animate-fade-in">
          <h2 className="text-4xl lg:text-5xl font-bold text-primary">
            Your Reddit Saves are a Black Hole
          </h2>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
            But they don't have to be. Here's how Savvitic transforms chaos into control.
          </p>
        </div>

        {/* Comparison Grid */}
        <div className="grid md:grid-cols-2 gap-8 max-w-6xl mx-auto">
          {comparisons.map((item, index) => (
            <div
              key={index}
              className="grid grid-cols-1 sm:grid-cols-2 gap-4 items-stretch animate-slide-in-up"
              style={{ animationDelay: `${index * 100}ms` }}
            >
              {/* Problem Card */}
              <Card className="border-2 border-destructive/20 bg-destructive/5 hover-lift">
                <CardContent className="p-6 space-y-4 flex flex-col h-full">
                  <div className="bg-destructive/10 w-12 h-12 rounded-xl flex items-center justify-center">
                    <item.problem.icon className="w-6 h-6 text-destructive" />
                  </div>
                  <div className="space-y-2 flex-1">
                    <h3 className="font-bold text-lg text-destructive">
                      {item.problem.title}
                    </h3>
                    <p className="text-sm text-muted-foreground leading-relaxed">
                      {item.problem.description}
                    </p>
                  </div>
                </CardContent>
              </Card>

              {/* Arrow Connector (Hidden on mobile) */}
              <div className="hidden sm:flex items-center justify-center absolute left-1/2 -translate-x-1/2 pointer-events-none">
                <div className="w-8 h-8 rounded-full bg-accent flex items-center justify-center shadow-lg">
                  <span className="text-accent-foreground font-bold">→</span>
                </div>
              </div>

              {/* Solution Card */}
              <Card className="border-2 border-success/30 bg-success/5 hover-lift">
                <CardContent className="p-6 space-y-4 flex flex-col h-full">
                  <div className="bg-success/10 w-12 h-12 rounded-xl flex items-center justify-center">
                    <item.solution.icon className="w-6 h-6 text-success" />
                  </div>
                  <div className="space-y-2 flex-1">
                    <div className="flex items-center gap-2">
                      <Check className="w-5 h-5 text-success" />
                      <h3 className="font-bold text-lg text-success">
                        {item.solution.title}
                      </h3>
                    </div>
                    <p className="text-sm text-muted-foreground leading-relaxed">
                      {item.solution.description}
                    </p>
                  </div>
                </CardContent>
              </Card>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};

export default ProblemSolution;
