import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Quote } from "lucide-react";

const Testimonials = () => {
  const testimonials = [
    {
      quote: "I've been a Reddit user for 8 years and have 5,000+ saved posts. Savvitic is the first tool that makes them actually searchable.",
      username: "u/tech_hoarder",
      role: "Developer",
      subreddit: "r/programming",
      avatar: "👨‍💻",
    },
    {
      quote: "The reminder feature is genius. I finally remember to read those long articles I saved months ago.",
      username: "u/curious_reader",
      role: "Researcher",
      subreddit: "r/science",
      avatar: "👩‍🔬",
    },
    {
      quote: "Open source + privacy-focused + actually works well? Rare combo. Worth every penny of Pro.",
      username: "u/privacy_advocate",
      role: "SysAdmin",
      subreddit: "r/selfhosted",
      avatar: "🔐",
    },
  ];

  return (
    <section className="py-20 lg:py-32 bg-secondary/30">
      <div className="container mx-auto px-4">
        {/* Section Header */}
        <div className="text-center mb-16 space-y-4 animate-fade-in">
          <h2 className="text-4xl lg:text-5xl font-bold text-primary">
            Loved by Reddit Power Users
          </h2>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
            Join hundreds of users who have finally Organized their Reddit saves.
          </p>
        </div>

        {/* Testimonials Grid */}
        <div className="grid md:grid-cols-3 gap-8 max-w-6xl mx-auto">
          {testimonials.map((testimonial, index) => (
            <Card
              key={index}
              className="border-2 border-border hover:border-accent/50 transition-all hover-lift"
            >
              <CardContent className="p-8 space-y-6">
                {/* Quote Icon */}
                <div className="w-12 h-12 rounded-full bg-accent/10 flex items-center justify-center">
                  <Quote className="w-6 h-6 text-accent" />
                </div>

                {/* Quote Text */}
                <p className="text-foreground leading-relaxed text-lg">
                  "{testimonial.quote}"
                </p>

                {/* Author Info */}
                <div className="flex items-center gap-4 pt-4 border-t border-border">
                  <div className="w-12 h-12 rounded-full bg-gradient-to-br from-reddit to-accent flex items-center justify-center text-2xl">
                    {testimonial.avatar}
                  </div>
                  <div className="space-y-1">
                    <p className="font-bold text-reddit">{testimonial.username}</p>
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <span>{testimonial.role}</span>
                      <span>•</span>
                      <Badge variant="outline" className="text-xs border-reddit/30 text-reddit">
                        {testimonial.subreddit}
                      </Badge>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  );
};

export default Testimonials;
