import { Search, Clock, FileText, ExternalLink } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

const DashboardPreview = () => {
  const samplePosts = [
    {
      title: "How I built my SaaS to $10k MRR",
      subreddit: "r/Entrepreneur",
      time: "4 months ago",
      note: "Check their tech stack",
      thumbnail: "💼",
    },
    {
      title: "Advanced Python debugging techniques",
      subreddit: "r/learnprogramming",
      time: "2 weeks ago",
      note: "Try the breakpoint() method",
      thumbnail: "🐍",
    },
    {
      title: "Best productivity apps for 2025",
      subreddit: "r/productivity",
      time: "1 day ago",
      note: "",
      thumbnail: "⚡",
    },
  ];

  return (
    <div className="relative">
      {/* Glass Card */}
      <div className="glass rounded-2xl shadow-2xl p-6 space-y-4 border-2 border-white/30">
        
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-border/50">
          <h3 className="text-xl font-bold text-primary">Savvitic</h3>
          <Badge variant="secondary" className="bg-success/10 text-success border-success/20">
            348 Saved Posts
          </Badge>
        </div>

        {/* Search Bar */}
        <div className="relative">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-muted-foreground" />
          <input
            type="text"
            placeholder="Search your saves..."
            className="w-full pl-12 pr-4 py-3 rounded-xl bg-background border-2 border-border focus:border-accent focus:outline-none transition-colors"
            defaultValue="python debugging"
          />
        </div>

        {/* Filter Pills */}
        <div className="flex flex-wrap gap-2">
          <Badge variant="secondary" className="px-3 py-1 cursor-pointer hover:bg-accent hover:text-accent-foreground transition-colors">
            All
          </Badge>
          <Badge variant="outline" className="px-3 py-1 cursor-pointer hover:bg-accent hover:text-accent-foreground transition-colors">
            r/programming
          </Badge>
          <Badge variant="outline" className="px-3 py-1 cursor-pointer hover:bg-accent hover:text-accent-foreground transition-colors">
            This Week
          </Badge>
        </div>

        {/* Post List */}
        <div className="space-y-3 max-h-[400px] overflow-hidden">
          {samplePosts.map((post, index) => (
            <div
              key={index}
              className="bg-card rounded-xl p-4 border border-border/50 hover:border-accent/50 hover:shadow-md transition-all hover-lift cursor-pointer"
            >
              <div className="flex items-start gap-3">
                <div className="text-3xl">{post.thumbnail}</div>
                <div className="flex-1 space-y-2">
                  <h4 className="font-semibold text-foreground leading-snug">
                    {post.title}
                  </h4>
                  <div className="flex items-center gap-3 text-sm text-muted-foreground">
                    <Badge variant="outline" className="text-xs border-reddit/30 text-reddit">
                      {post.subreddit}
                    </Badge>
                    <span>•</span>
                    <span>{post.time}</span>
                  </div>
                  {post.note && (
                    <div className="flex items-center gap-2 text-sm text-muted-foreground bg-alert/10 px-3 py-1 rounded-lg">
                      <FileText className="w-3 h-3" />
                      <span>"{post.note}"</span>
                    </div>
                  )}
                  <div className="flex gap-2 pt-2">
                    <Button size="sm" variant="ghost" className="h-8 text-xs">
                      <ExternalLink className="w-3 h-3 mr-1" />
                      Open
                    </Button>
                    <Button size="sm" variant="ghost" className="h-8 text-xs">
                      <Clock className="w-3 h-3 mr-1" />
                      Remind Me
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Gradient Fade at Bottom */}
        <div className="absolute bottom-0 left-0 right-0 h-24 bg-gradient-to-t from-white via-white/80 to-transparent pointer-events-none rounded-b-2xl" />
      </div>

      {/* Glow Effect */}
      <div className="absolute -inset-1 bg-gradient-to-r from-accent to-reddit opacity-20 blur-2xl -z-10 rounded-2xl" />
    </div>
  );
};

export default DashboardPreview;
