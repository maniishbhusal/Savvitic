import { Github, Twitter, Linkedin } from "lucide-react";
import { Badge } from "@/components/ui/badge";

const Footer = () => {
  const currentYear = new Date().getFullYear();

  const footerLinks = {
    product: [
      { label: "Features", href: "#features" },
      { label: "Pricing", href: "#pricing" },
    ],
    resources: [
      { label: "GitHub", href: "https://github.com/maniishbhusal/Savvitic" },
    ],
    legal: [
      { label: "Privacy Policy", href: "#privacy" },
      { label: "Terms of Service", href: "#terms" },
    ],
  };

  const socialLinks = [
    { icon: Twitter, href: "https://x.com/maniishbhusal", label: "Twitter/X" },
    { icon: Github, href: "https://github.com/maniishbhusal/Savvitic", label: "GitHub" },
    { icon: Linkedin, href: "https://www.linkedin.com/in/maniishbhusal/", label: "LinkedIn" },
  ];

  return (
    <footer className="bg-primary text-primary-foreground">
      <div className="container mx-auto px-4 py-16">
        {/* Top Section */}
        <div className="grid md:grid-cols-5 gap-12 mb-12">
          {/* Brand */}
          <div className="md:col-span-1 space-y-4">
            <div className="flex items-center gap-2">
              <img
                src="/savvitic-logo.svg"
                alt="Savvitic Logo"
                className="h-8 w-auto"
              />
              <span className="text-xl font-bold">Savvitic</span>
            </div>
            <p className="text-sm text-primary-foreground/70 leading-relaxed">
              Open-source search engine for your Reddit saved posts
            </p>
            <Badge variant="secondary" className="bg-white/10 text-white border-white/20">
              MIT Licensed
            </Badge>
          </div>

          {/* Links Columns */}
          <div className="md:col-span-3 grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="space-y-3">
              <h3 className="font-semibold text-sm uppercase tracking-wider">Product</h3>
              <ul className="space-y-2">
                {footerLinks.product.map((link) => (
                  <li key={link.label}>
                    <a
                      href={link.href}
                      className="text-sm text-primary-foreground/70 hover:text-primary-foreground transition-colors"
                    >
                      {link.label}
                    </a>
                  </li>
                ))}
              </ul>
            </div>

            <div className="space-y-3">
              <h3 className="font-semibold text-sm uppercase tracking-wider">Resources</h3>
              <ul className="space-y-2">
                {footerLinks.resources.map((link) => (
                  <li key={link.label}>
                    <a
                      href={link.href}
                      className="text-sm text-primary-foreground/70 hover:text-primary-foreground transition-colors"
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      {link.label}
                    </a>
                  </li>
                ))}
              </ul>
            </div>

            <div className="space-y-3">
              <h3 className="font-semibold text-sm uppercase tracking-wider">Legal</h3>
              <ul className="space-y-2">
                {footerLinks.legal.map((link) => (
                  <li key={link.label}>
                    <a
                      href={link.href}
                      className="text-sm text-primary-foreground/70 hover:text-primary-foreground transition-colors"
                    >
                      {link.label}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Social Links */}
          <div className="space-y-3">
            <h3 className="font-semibold text-sm uppercase tracking-wider">Connect</h3>
            <div className="flex gap-3">
              {socialLinks.map((social) => (
                <a
                  key={social.label}
                  href={social.href}
                  aria-label={social.label}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="w-10 h-10 rounded-lg bg-white/10 hover:bg-white/20 flex items-center justify-center transition-colors"
                >
                  <social.icon className="w-5 h-5" />
                </a>
              ))}
            </div>
          </div>
        </div>

        {/* Bottom Section */}
        <div className="pt-8 border-t border-white/10 flex flex-col md:flex-row justify-between items-center gap-4 text-sm text-primary-foreground/60">
          <div className="flex items-center gap-2">
            <span>© {currentYear} Savvitic</span>
            <span>•</span>
            <Badge variant="outline" className="border-white/20 text-primary-foreground/60 font-mono text-xs">
              MIT License
            </Badge>
          </div>
          <p className="text-center md:text-right">
            Built with ❤️ by the community
          </p>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
