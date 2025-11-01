import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";

const FAQ = () => {
  const faqs = [
    {
      question: "Is my Reddit password safe?",
      answer: "Absolutely. We use Reddit's official OAuth system, which means we never see or store your password. You authenticate directly with Reddit, and they provide us with a secure token that only allows us to read your saved posts. You can revoke access at any time from your Reddit settings.",
    },
    {
      question: "How does the free plan work?",
      answer: "The free plan is completely free forever and includes all core features you need to manage up to 1,000 saved posts. There's no credit card required, no trial period, and no catch. We believe everyone should have access to their Reddit saves. Upgrade to Pro only if you need unlimited saves and advanced features.",
    },
    {
      question: "Can I export my data?",
      answer: "Yes! Pro users can export all their saved posts, notes, and tags to CSV format anytime. Your data is yours, and you're never locked in. Free users can also request a data export by contacting support.",
    },
    {
      question: "What happens if I cancel Pro?",
      answer: "If you cancel Pro, you'll still have access to all Pro features until the end of your billing period. After that, your account will automatically downgrade to the Free plan. You won't lose any data—you just won't be able to add more than 1,000 saves or use Pro-only features.",
    },
    {
      question: "How do reminders work?",
      answer: "You can set reminders on any saved post to resurface it at a specific date and time. We'll send you an email notification and show it in your dashboard. It's perfect for articles you want to read later, tutorials you want to revisit, or discussions you want to follow up on.",
    },
    {
      question: "Can I self-host Savvitic?",
      answer: "Yes! Savvitic is fully open-source under the MIT license. You can clone the repository, run it on your own server, and have complete control over your data. We provide Docker images and comprehensive documentation to make self-hosting easy. Check out our GitHub for setup instructions.",
    },
  ];

  return (
    <section className="py-20 lg:py-32">
      <div className="container mx-auto px-4">
        {/* Section Header */}
        <div className="text-center mb-16 space-y-4 animate-fade-in">
          <h2 className="text-4xl lg:text-5xl font-bold text-primary">
            Common Questions
          </h2>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
            Everything you need to know about Savvitic. Can't find your answer? Reach out to us on Discord.
          </p>
        </div>

        {/* FAQ Accordion */}
        <div className="max-w-3xl mx-auto">
          <Accordion type="single" collapsible className="space-y-4">
            {faqs.map((faq, index) => (
              <AccordionItem
                key={index}
                value={`item-${index}`}
                className="border-2 border-border rounded-xl px-6 hover:border-accent/50 transition-colors"
              >
                <AccordionTrigger className="text-left text-lg font-semibold text-primary hover:text-accent py-6">
                  {faq.question}
                </AccordionTrigger>
                <AccordionContent className="text-muted-foreground leading-relaxed pb-6">
                  {faq.answer}
                </AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </div>
      </div>
    </section>
  );
};

export default FAQ;
