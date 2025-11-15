import { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Checkbox } from '@/components/ui/checkbox';
import { Mail, Lock, Bell, CreditCard, Shield, CheckCircle2 } from 'lucide-react';
import { toast } from 'sonner';

export default function EmailCollection() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { refreshUser } = useAuth();

  const [email, setEmail] = useState('');
  const [enableNotifications, setEnableNotifications] = useState(true);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!email) {
      toast.error('Please enter your email address');
      return;
    }

    setIsLoading(true);

    try {
      await api.post('/auth/complete-email-setup/', {
        email,
        email_notifications_enabled: enableNotifications,
      });

      // Refresh user profile to get updated email status
      await refreshUser();

      toast.success('Email added! Please check your inbox to verify your email.');

      // Redirect to dashboard
      navigate('/dashboard');
    } catch (error: any) {
      console.error('Email setup error:', error);

      const errorMessage = error.response?.data?.error || 'Failed to save email';
      const errorCode = error.response?.data?.code;

      if (errorCode === 'EMAIL_IN_USE') {
        toast.error('This email is already registered. Please use a different email.');
      } else if (errorCode === 'INVALID_EMAIL') {
        toast.error('Please enter a valid email address');
      } else {
        toast.error(errorMessage);
      }
    } finally {
      setIsLoading(false);
    }
  };

  // Extract tokens from URL params (passed from OAuth callback)
  const accessToken = searchParams.get('access_token');
  const refreshToken = searchParams.get('refresh_token');
  const expiresAt = searchParams.get('expires_at');

  // If we have tokens in URL, store them (first time after OAuth)
  if (accessToken && refreshToken && expiresAt) {
    localStorage.setItem('access_token', accessToken);
    localStorage.setItem('refresh_token', refreshToken);
    localStorage.setItem('token_expires_at', expiresAt);

    // Clean up URL
    window.history.replaceState({}, '', '/email-collection');
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50 flex items-center justify-center p-4">
      <div className="max-w-2xl w-full">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-blue-100 rounded-full mb-4">
            <Mail className="w-8 h-8 text-blue-600" />
          </div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            One More Step!
          </h1>
          <p className="text-gray-600">
            We need your email address to unlock all features and keep your account secure.
          </p>
        </div>

        {/* Benefits Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-8">
          <div className="bg-white p-4 rounded-lg border border-gray-200 shadow-sm">
            <div className="flex items-start space-x-3">
              <div className="flex-shrink-0 w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
                <Bell className="w-5 h-5 text-purple-600" />
              </div>
              <div>
                <h3 className="font-semibold text-gray-900">Reminder Notifications</h3>
                <p className="text-sm text-gray-600">Get email alerts for your saved post reminders</p>
              </div>
            </div>
          </div>

          <div className="bg-white p-4 rounded-lg border border-gray-200 shadow-sm">
            <div className="flex items-start space-x-3">
              <div className="flex-shrink-0 w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                <Shield className="w-5 h-5 text-green-600" />
              </div>
              <div>
                <h3 className="font-semibold text-gray-900">Account Security</h3>
                <p className="text-sm text-gray-600">Verify your identity and secure your account</p>
              </div>
            </div>
          </div>

          <div className="bg-white p-4 rounded-lg border border-gray-200 shadow-sm">
            <div className="flex items-start space-x-3">
              <div className="flex-shrink-0 w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                <CreditCard className="w-5 h-5 text-blue-600" />
              </div>
              <div>
                <h3 className="font-semibold text-gray-900">Premium Subscriptions</h3>
                <p className="text-sm text-gray-600">Required for billing and subscription management</p>
              </div>
            </div>
          </div>

          <div className="bg-white p-4 rounded-lg border border-gray-200 shadow-sm">
            <div className="flex items-start space-x-3">
              <div className="flex-shrink-0 w-10 h-10 bg-orange-100 rounded-lg flex items-center justify-center">
                <Lock className="w-5 h-5 text-orange-600" />
              </div>
              <div>
                <h3 className="font-semibold text-gray-900">Important Updates</h3>
                <p className="text-sm text-gray-600">Stay informed about account changes and news</p>
              </div>
            </div>
          </div>
        </div>

        {/* Email Form */}
        <div className="bg-white rounded-xl border border-gray-200 shadow-lg p-8">
          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-gray-700 mb-2">
                Email Address *
              </label>
              <Input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="your.email@example.com"
                required
                disabled={isLoading}
                className="w-full"
                autoFocus
              />
              <p className="mt-1 text-xs text-gray-500">
                We'll send you a verification link to confirm your email address.
              </p>
            </div>

            <div className="flex items-start space-x-3 bg-gray-50 p-4 rounded-lg">
              <Checkbox
                id="notifications"
                checked={enableNotifications}
                onCheckedChange={(checked) => setEnableNotifications(checked as boolean)}
                disabled={isLoading}
              />
              <div className="flex-1">
                <label
                  htmlFor="notifications"
                  className="text-sm font-medium text-gray-900 cursor-pointer"
                >
                  Enable email notifications for reminders
                </label>
                <p className="text-xs text-gray-600 mt-1">
                  Get notified when your saved post reminders trigger. You can change this later in settings.
                </p>
              </div>
            </div>

            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <div className="flex items-start space-x-2">
                <CheckCircle2 className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
                <div className="text-sm text-blue-900">
                  <p className="font-medium">Your privacy matters</p>
                  <p className="text-blue-700">
                    We'll only use your email for account-related communications. We never spam or share your information.
                  </p>
                </div>
              </div>
            </div>

            <Button
              type="submit"
              className="w-full"
              disabled={isLoading}
            >
              {isLoading ? (
                <>
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2" />
                  Setting up...
                </>
              ) : (
                'Continue to Dashboard'
              )}
            </Button>
          </form>
        </div>

        <p className="text-center text-sm text-gray-500 mt-6">
          Reddit doesn't provide emails via OAuth, so we need yours to unlock all features.
        </p>
      </div>
    </div>
  );
}
