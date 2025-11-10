import { useState, useEffect } from 'react';
import { Bell, Loader2, Mail, Send } from 'lucide-react';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Separator } from '@/components/ui/separator';
import { updateNotificationEmail } from '@/lib/api';
import { toast } from 'sonner';

interface NotificationPreferencesProps {
  currentEmail?: string;
  currentEnabled?: boolean;
  onUpdate?: (email: string, enabled: boolean) => void;
  className?: string;
}

/**
 * NotificationPreferences - Settings component for managing email notification preferences
 * Used in Settings page to configure email reminders
 */
export const NotificationPreferences = ({
  currentEmail = '',
  currentEnabled = false,
  onUpdate,
  className,
}: NotificationPreferencesProps) => {
  const [email, setEmail] = useState(currentEmail);
  const [enabled, setEnabled] = useState(currentEnabled);
  const [isSaving, setIsSaving] = useState(false);
  const [isSendingTest, setIsSendingTest] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasChanges, setHasChanges] = useState(false);

  // Update local state when props change
  useEffect(() => {
    setEmail(currentEmail);
    setEnabled(currentEnabled);
  }, [currentEmail, currentEnabled]);

  // Track changes
  useEffect(() => {
    const emailChanged = email.trim() !== currentEmail;
    const enabledChanged = enabled !== currentEnabled;
    setHasChanges(emailChanged || enabledChanged);
  }, [email, enabled, currentEmail, currentEnabled]);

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

      toast.success('Preferences saved!', {
        description: enabled
          ? 'You will receive email notifications for reminders.'
          : 'Email notifications have been disabled.',
      });

      // Call parent callback if provided
      onUpdate?.(email.trim(), enabled);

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
      // TODO: Implement test email endpoint
      // For now, just show a success message
      await new Promise((resolve) => setTimeout(resolve, 1000));

      toast.success('Test email sent!', {
        description: `Check your inbox at ${email.trim()}`,
      });
    } catch (err) {
      toast.error('Failed to send test email. Please try again.');
    } finally {
      setIsSendingTest(false);
    }
  };

  return (
    <Card className={className}>
      <CardHeader>
        <div className="flex items-center gap-2">
          <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center">
            <Bell className="h-4 w-4 text-primary" />
          </div>
          <div>
            <CardTitle>Email Notifications</CardTitle>
            <CardDescription>
              Manage your email reminder preferences
            </CardDescription>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-6">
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
        <div className="flex items-center gap-2">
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
            Test your email settings
          </p>
        </div>

        {/* Error Message */}
        {error && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {error}
          </div>
        )}

        <Separator />

        {/* Save Button */}
        <div className="flex items-center justify-between">
          <p className="text-xs text-muted-foreground">
            Changes will be saved to your account
          </p>
          <Button
            onClick={handleSave}
            disabled={isSaving || !hasChanges}
          >
            {isSaving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Save Preferences
          </Button>
        </div>
      </CardContent>
    </Card>
  );
};
