import { useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

const EmailVerificationHandler = () => {
  const { token } = useParams<{ token: string }>();

  useEffect(() => {
    if (!token) {
      window.location.href = '/verify-email-error?reason=invalid';
      return;
    }

    // Redirect to backend API - backend will handle verification and redirect back
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';
    window.location.href = `${apiUrl}/auth/verify-email/${token}/`;
  }, [token]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary/10 via-accent/5 to-background p-4">
      <Card className="max-w-md w-full shadow-2xl">
        <CardHeader className="text-center space-y-4 pb-6">
          <div className="mx-auto w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center">
            <Loader2 className="w-10 h-10 text-primary animate-spin" />
          </div>
          <CardTitle className="text-2xl font-bold">Verifying Email...</CardTitle>
        </CardHeader>
        <CardContent className="text-center">
          <p className="text-muted-foreground">
            Please wait while we verify your email address.
          </p>
        </CardContent>
      </Card>
    </div>
  );
};

export default EmailVerificationHandler;
