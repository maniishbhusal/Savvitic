import { useState, useEffect } from 'react';
import { Check, Loader2, Mail } from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox';
import { updateNotificationEmail } from '@/lib/api';
import { toast } from 'sonner';

const EMAIL_PROMPT_STORAGE_KEY = 'email_prompt_shown';

interface EmailCollectionModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  triggerAfterFirstReminder?: boolean;
}

/**
 * EmailCollectionModal - Progressive profiling modal for collecting email
 * Auto-opens after first reminder is created (if not shown before)
 * Offers optional email notifications for reminders
 */
export const EmailCollectionModal = ({
  open,
  onOpenChange,
  triggerAfterFirstReminder = true,
}: EmailCollectionModalProps) => {
  const [email, setEmail] = useState('');
  const [enableNotifications, setEnableNotifications] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Check if modal should auto-open
  useEffect(() => {
    if (triggerAfterFirstReminder) {
      const hasShown = localStorage.getItem(EMAIL_PROMPT_STORAGE_KEY);
      if (!hasShown && open) {
        // Modal is being opened for the first time
        // Parent component controls the open state
      }
    }
  }, [triggerAfterFirstReminder, open]);

  // Email validation
  const isValidEmail = (email: string): boolean => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Validation
    if (!email.trim()) {
      setError('Please enter your email address');
      return;
    }

    if (!isValidEmail(email.trim())) {
      setError('Please enter a valid email address');
      return;
    }

    setIsSubmitting(true);

    try {
      await updateNotificationEmail(email.trim(), enableNotifications);

      // Mark as shown in localStorage
      localStorage.setItem(EMAIL_PROMPT_STORAGE_KEY, 'true');

      toast.success('Email reminders enabled!', {
        description: 'You\'ll receive email notifications for your reminders.',
      });

      onOpenChange(false);
    } catch (err) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError('Failed to save email preferences. Please try again.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSkip = () => {
    // Mark as shown in localStorage so it doesn't appear again
    localStorage.setItem(EMAIL_PROMPT_STORAGE_KEY, 'true');
    onOpenChange(false);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <div className="flex items-center gap-2 mb-2">
            <div className="h-10 w-10 rounded-full bg-primary/10 flex items-center justify-center">
              <Mail className="h-5 w-5 text-primary" />
            </div>
          </div>
          <DialogTitle>Want Email Reminders Too?</DialogTitle>
          <DialogDescription>
            Get notified even when you're not using Savvitic. We'll send an email
            when your reminder is due.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Benefits List */}
          <div className="space-y-2 py-2">
            <div className="flex items-center gap-2 text-sm">
              <Check className="h-4 w-4 text-primary flex-shrink-0" />
              <span>Never miss a reminder</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <Check className="h-4 w-4 text-primary flex-shrink-0" />
              <span>Works even when offline</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <Check className="h-4 w-4 text-primary flex-shrink-0" />
              <span>Completely optional</span>
            </div>
          </div>

          {/* Email Input */}
          <div className="space-y-2">
            <Label htmlFor="email">Email Address</Label>
            <Input
              id="email"
              type="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                setError(null);
              }}
              disabled={isSubmitting}
              autoFocus
            />
          </div>

          {/* Enable Notifications Checkbox */}
          <div className="flex items-start gap-3">
            <Checkbox
              id="enable-notifications"
              checked={enableNotifications}
              onCheckedChange={(checked) =>
                setEnableNotifications(checked as boolean)
              }
              disabled={isSubmitting}
            />
            <div className="space-y-1">
              <Label
                htmlFor="enable-notifications"
                className="text-sm font-medium cursor-pointer"
              >
                Send me email reminders
              </Label>
              <p className="text-xs text-muted-foreground">
                You can change this anytime in Settings
              </p>
            </div>
          </div>

          {/* Error Message */}
          {error && (
            <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
              {error}
            </div>
          )}

          {/* Footer Actions */}
          <DialogFooter className="gap-2 sm:gap-0">
            <Button
              type="button"
              variant="ghost"
              onClick={handleSkip}
              disabled={isSubmitting}
            >
              Skip
            </Button>
            <Button type="submit" disabled={isSubmitting || !email.trim()}>
              {isSubmitting && (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              )}
              Enable Email Reminders
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};

/**
 * Helper function to check if email prompt should be shown
 */
export const shouldShowEmailPrompt = (): boolean => {
  return !localStorage.getItem(EMAIL_PROMPT_STORAGE_KEY);
};

/**
 * Helper function to reset email prompt (for testing)
 */
export const resetEmailPrompt = (): void => {
  localStorage.removeItem(EMAIL_PROMPT_STORAGE_KEY);
};
