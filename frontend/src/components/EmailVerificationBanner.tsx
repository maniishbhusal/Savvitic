import { useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Mail, AlertCircle, X } from 'lucide-react';
import { toast } from 'sonner';

export default function EmailVerificationBanner() {
  const { user } = useAuth();
  const [isVisible, setIsVisible] = useState(true);
  const [isSending, setIsSending] = useState(false);

  // Don't show banner if:
  // 1. Email is already verified
  // 2. Email not collected yet (user on email collection page)
  // 3. User dismissed the banner
  if (!user || user.email_verified || !user.email_collection_completed || !isVisible) {
    return null;
  }

  const handleResendEmail = async () => {
    setIsSending(true);
    try {
      await api.post('/auth/send-verification-email/');
      toast.success('Verification email sent! Please check your inbox.');
    } catch (error: any) {
      console.error('Failed to resend verification email:', error);
      const errorMessage = error.response?.data?.error || 'Failed to send verification email';
      toast.error(errorMessage);
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="bg-yellow-50 border-b border-yellow-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="py-3 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 flex-1">
            <div className="flex-shrink-0">
              <AlertCircle className="w-5 h-5 text-yellow-600" />
            </div>
            <div className="flex-1">
              <p className="text-sm text-yellow-800">
                <span className="font-medium">Verify your email to unlock all features.</span>
                {' '}
                We sent a verification link to <span className="font-semibold">{user.email}</span>.
                Check your inbox and click the link to verify.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={handleResendEmail}
              disabled={isSending}
              className="bg-white hover:bg-yellow-50 border-yellow-300 text-yellow-900"
            >
              {isSending ? (
                <>
                  <div className="animate-spin rounded-full h-3 w-3 border-b-2 border-yellow-900 mr-2" />
                  Sending...
                </>
              ) : (
                <>
                  <Mail className="w-3 h-3 mr-2" />
                  Resend Email
                </>
              )}
            </Button>

            <Button
              variant="ghost"
              size="sm"
              onClick={() => setIsVisible(false)}
              className="text-yellow-900 hover:bg-yellow-100"
            >
              <X className="w-4 h-4" />
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
