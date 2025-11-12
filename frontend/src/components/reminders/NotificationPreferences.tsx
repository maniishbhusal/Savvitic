import { useState, useEffect } from 'react';
import { Loader2, Send, CheckCircle2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Separator } from '@/components/ui/separator';
import { updateNotificationEmail, sendTestEmail } from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import { toast } from 'sonner';

interface NotificationPreferencesProps {
  className?: string;
}

/**
 * NotificationPreferences - Component for managing email notification preferences
 * Fetches current settings from AuthContext and updates via API
 */
export const NotificationPreferences = ({
  className,
}: NotificationPreferencesProps) => {
  const { user, refreshUser } = useAuth();
  const [email, setEmail] = useState('');
  const [enabled, setEnabled] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isSendingTest, setIsSendingTest] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasChanges, setHasChanges] = useState(false);

  // Initialize from user data
  useEffect(() => {
    if (user) {
      setEmail(user.notification_email || '');
      setEnabled(user.email_notifications_enabled || false);
    }
  }, [user]);

  // Track changes
  useEffect(() => {
    if (user) {
      const emailChanged = email.trim() !== (user.notification_email || '');
      const enabledChanged = enabled !== (user.email_notifications_enabled || false);
      setHasChanges(emailChanged || enabledChanged);
    }
  }, [email, enabled, user]);

  // Email validation
  const isValidEmail = (email: string): boolean => {
    if (!email.trim()) return true; // Allow empty email (disable notifications)
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  };

  const handleSave = async () => {
    setError(null);

    // Validation
    if (enabled && !email.trim()) {
      setError('Email address is required when notifications are enabled');
      return;
    }

    if (email.trim() && !isValidEmail(email.trim())) {
      setError('Please enter a valid email address');
      return;
    }

    setIsSaving(true);

    try {
      await updateNotificationEmail(email.trim(), enabled);

      // Refresh user data to reflect changes
      await refreshUser();

      toast.success('Preferences saved!', {
        description: enabled
          ? 'You will receive email notifications for reminders.'
          : 'Email notifications have been disabled.',
      });

      setHasChanges(false);
    } catch (err) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError('Failed to save preferences. Please try again.');
      }
    } finally {
      setIsSaving(false);
    }
  };

  const handleSendTest = async () => {
    setError(null);

    if (!email.trim()) {
      setError('Please enter an email address first');
      return;
    }

    if (!isValidEmail(email.trim())) {
      setError('Please enter a valid email address');
      return;
    }

    setIsSendingTest(true);

    try {
      await sendTestEmail(email.trim());

      toast.success('Test email sent!', {
        description: `Check your inbox at ${email.trim()}`,
      });
    } catch (err) {
      if (err instanceof Error) {
        toast.error('Failed to send test email. Please try again.');
      } else {
        toast.error('Failed to send test email. Please try again.');
      }
    } finally {
      setIsSendingTest(false);
    }
  };

  return (
    <div className={className}>
      <div className="space-y-6">
        {/* Enable/Disable Toggle */}
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1 flex-1">
            <Label htmlFor="enable-email" className="text-sm font-medium">
              Enable email reminders
            </Label>
            <p className="text-xs text-muted-foreground">
              Receive email notifications in addition to in-app notifications
            </p>
          </div>
          <Switch
            id="enable-email"
            checked={enabled}
            onCheckedChange={setEnabled}
            disabled={isSaving}
          />
        </div>

        <Separator />

        {/* Email Input */}
        <div className="space-y-2">
          <Label htmlFor="notification-email">Email Address</Label>
          <Input
            id="notification-email"
            type="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => {
              setEmail(e.target.value);
              setError(null);
            }}
            disabled={isSaving}
          />
          <p className="text-xs text-muted-foreground">
            We'll send reminder notifications to this email address
          </p>
        </div>

        {/* Test Email Button */}
        <div className="flex flex-col sm:flex-row sm:items-center gap-3">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleSendTest}
            disabled={
              isSendingTest ||
              isSaving ||
              !email.trim() ||
              !isValidEmail(email.trim())
            }
          >
            {isSendingTest ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Sending...
              </>
            ) : (
              <>
                <Send className="mr-2 h-4 w-4" />
                Send Test Email
              </>
            )}
          </Button>
          <p className="text-xs text-muted-foreground">
            Send a test reminder to verify your email
          </p>
        </div>

        {/* Error Message */}
        {error && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {error}
          </div>
        )}

        {/* Success Indicator */}
        {user?.notification_email && !hasChanges && !error && (
          <div className="flex items-center gap-2 text-sm text-green-600">
            <CheckCircle2 className="h-4 w-4" />
            <span>Email notifications are configured</span>
          </div>
        )}

        <Separator />

        {/* Save Button */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <p className="text-xs text-muted-foreground">
            Changes will be saved to your account
          </p>
          <Button
            onClick={handleSave}
            disabled={isSaving || !hasChanges}
          >
            {isSaving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            {hasChanges ? 'Save Changes' : 'No Changes'}
          </Button>
        </div>
      </div>
    </div>
  );
};
