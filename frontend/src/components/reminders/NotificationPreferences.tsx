import { useState, useEffect } from 'react';
import { Loader2, Send, CheckCircle2, Mail, AlertCircle, Clock } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Separator } from '@/components/ui/separator';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { updateNotificationEmail, sendTestEmail, sendVerificationEmail } from '@/lib/api';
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
  const [isSendingVerification, setIsSendingVerification] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasChanges, setHasChanges] = useState(false);
  const [canResendVerification, setCanResendVerification] = useState(true);
  const [resendCooldown, setResendCooldown] = useState(0);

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

  const handleResendVerification = async () => {
    setError(null);
    setIsSendingVerification(true);

    try {
      const response = await sendVerificationEmail();

      toast.success('Verification email sent!', {
        description: `Check your inbox at ${response.email}. Link expires in ${response.expires_in_hours} hours.`,
      });

      // Start cooldown (60 seconds)
      setCanResendVerification(false);
      setResendCooldown(60);

      // Refresh user to get updated email_verification_sent_at
      await refreshUser();
    } catch (err: any) {
      if (err.response?.data?.code === 'RATE_LIMIT_EXCEEDED') {
        toast.error('Too many verification emails sent', {
          description: 'Please wait before trying again.',
        });
      } else if (err.response?.data?.code === 'ALREADY_VERIFIED') {
        toast.info('Email already verified!');
        await refreshUser();
      } else {
        toast.error('Failed to send verification email. Please try again.');
      }
    } finally {
      setIsSendingVerification(false);
    }
  };

  // Cooldown timer for resend verification
  useEffect(() => {
    if (resendCooldown > 0) {
      const timer = setTimeout(() => {
        setResendCooldown(resendCooldown - 1);
      }, 1000);
      return () => clearTimeout(timer);
    } else if (resendCooldown === 0 && !canResendVerification) {
      setCanResendVerification(true);
    }
  }, [resendCooldown, canResendVerification]);

  return (
    <div className={className}>
      <div className="space-y-6">
        {/* Email Verification Warning */}
        {user?.notification_email && !user?.email_verified && (
          <Alert className="border-yellow-500/50 bg-yellow-50 dark:bg-yellow-950/20">
            <AlertCircle className="h-4 w-4 text-yellow-600" />
            <AlertDescription className="text-sm text-yellow-800 dark:text-yellow-200">
              <div className="flex flex-col gap-2">
                <p className="font-medium">Email verification required</p>
                <p className="text-xs">
                  You must verify your email to receive reminder notifications.
                  Check your inbox at <strong>{user.notification_email}</strong> for the verification link.
                </p>
                <div className="flex flex-wrap items-center gap-2 mt-2">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={handleResendVerification}
                    disabled={isSendingVerification || !canResendVerification}
                    className="h-8"
                  >
                    {isSendingVerification ? (
                      <>
                        <Loader2 className="mr-2 h-3 w-3 animate-spin" />
                        Sending...
                      </>
                    ) : (
                      <>
                        <Mail className="mr-2 h-3 w-3" />
                        Resend Verification Email
                      </>
                    )}
                  </Button>
                  {!canResendVerification && resendCooldown > 0 && (
                    <span className="text-xs text-muted-foreground flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      Wait {resendCooldown}s
                    </span>
                  )}
                </div>
              </div>
            </AlertDescription>
          </Alert>
        )}

        {/* Enable/Disable Toggle */}
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1 flex-1">
            <Label htmlFor="enable-email" className="text-sm font-medium">
              Email reminder notifications
            </Label>
            <p className="text-xs text-muted-foreground">
              {user?.email_verified
                ? "Send reminder notifications to your verified email"
                : "Verify your email to enable reminder notifications"}
            </p>
          </div>
          <Switch
            id="enable-email"
            checked={enabled}
            onCheckedChange={setEnabled}
            disabled={isSaving || !user?.email_verified}
          />
        </div>

        <Separator />

        {/* Email Input with Verification Status */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <Label htmlFor="notification-email">Email Address</Label>
            {user?.notification_email && (
              <Badge variant={user?.email_verified ? "default" : "secondary"} className="text-xs">
                {user?.email_verified ? (
                  <>
                    <CheckCircle2 className="mr-1 h-3 w-3" />
                    Verified
                  </>
                ) : (
                  <>
                    <AlertCircle className="mr-1 h-3 w-3" />
                    Unverified
                  </>
                )}
              </Badge>
            )}
          </div>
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
            {user?.email_verified
              ? "Your verified email for reminder notifications"
              : "We'll send reminder notifications to this email address after verification"}
          </p>
        </div>

        {/* Test Email Button - Only show if verified */}
        {user?.email_verified && (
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
        )}

        {/* Error Message */}
        {error && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {error}
          </div>
        )}

        {/* Success Indicator */}
        {user?.notification_email && user?.email_verified && !hasChanges && !error && (
          <div className="flex items-center gap-2 text-sm text-green-600">
            <CheckCircle2 className="h-4 w-4" />
            <span>Email notifications are configured and verified</span>
          </div>
        )}

        <Separator />

        {/* Save Button */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <p className="text-xs text-muted-foreground">
            {hasChanges && !user?.email_verified
              ? "A verification email will be sent after saving"
              : "Changes will be saved to your account"}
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
