import { useSearchParams, useNavigate } from 'react-router-dom';
import { XCircle, AlertCircle, ArrowRight, Mail } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';

const EmailVerificationError = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const reason = searchParams.get('reason') || 'invalid';

  const errorInfo = {
    invalid: {
      title: 'Invalid Verification Link',
      description: 'This verification link is invalid or has already been used.',
      icon: XCircle,
      color: 'text-red-600 dark:text-red-400',
      bgColor: 'bg-red-100 dark:bg-red-900/30',
    },
    expired: {
      title: 'Link Expired',
      description: 'This verification link has expired. Verification links are valid for 24 hours.',
      icon: AlertCircle,
      color: 'text-yellow-600 dark:text-yellow-400',
      bgColor: 'bg-yellow-100 dark:bg-yellow-900/30',
    },
    error: {
      title: 'Verification Failed',
      description: 'An error occurred while verifying your email. Please try again.',
      icon: XCircle,
      color: 'text-red-600 dark:text-red-400',
      bgColor: 'bg-red-100 dark:bg-red-900/30',
    },
  };

  const info = errorInfo[reason as keyof typeof errorInfo] || errorInfo.invalid;
  const Icon = info.icon;

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary/10 via-accent/5 to-background p-4">
      <Card className="max-w-md w-full shadow-2xl">
        <CardHeader className="text-center space-y-4 pb-6">
          <div className={`mx-auto w-16 h-16 rounded-full ${info.bgColor} flex items-center justify-center`}>
            <Icon className={`w-10 h-10 ${info.color}`} />
          </div>
          <CardTitle className="text-2xl font-bold">{info.title}</CardTitle>
          <CardDescription className="text-base">
            {info.description}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <Alert>
            <Mail className="h-4 w-4" />
            <AlertDescription className="text-sm">
              You can request a new verification email from your Settings page. The new link will be valid for 24 hours.
            </AlertDescription>
          </Alert>

          <div className="bg-muted/50 rounded-lg p-4 space-y-2">
            <h4 className="font-semibold text-sm">Common Issues:</h4>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li className="flex items-start gap-2">
                <span className="text-muted-foreground">•</span>
                <span>Link was already used to verify your email</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-muted-foreground">•</span>
                <span>Link expired (24 hour limit)</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-muted-foreground">•</span>
                <span>Link was copied incorrectly</span>
              </li>
            </ul>
          </div>

          <div className="flex flex-col gap-3 pt-2">
            <Button
              onClick={() => navigate('/settings')}
              className="w-full"
              size="lg"
            >
              Go to Settings
              <ArrowRight className="w-4 h-4 ml-2" />
            </Button>
            <Button
              onClick={() => navigate('/dashboard')}
              variant="outline"
              className="w-full"
              size="lg"
            >
              Go to Dashboard
            </Button>
          </div>

          <p className="text-xs text-center text-muted-foreground pt-2">
            Need help? Contact support or check your Settings page to resend the verification email.
          </p>
        </CardContent>
      </Card>
    </div>
  );
};

export default EmailVerificationError;
