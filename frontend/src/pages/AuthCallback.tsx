import { useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { Loader2 } from 'lucide-react';
import { getPostLoginAction, clearPostLoginAction } from '@/utils/postLoginActions';

const AuthCallback = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { setTokens } = useAuth();

  useEffect(() => {
    const handleCallback = async () => {
      const accessToken = searchParams.get('access_token');
      const refreshToken = searchParams.get('refresh_token');
      const expiresAtParam = searchParams.get('expires_at');
      const error = searchParams.get('error');

      if (error) {
        console.error('OAuth error:', error);
        navigate('/?error=' + error);
        return;
      }

      if (accessToken && refreshToken) {
        // Parse expiration time from URL param (timestamp in seconds)
        const expiresAt = expiresAtParam ? parseInt(expiresAtParam, 10) : undefined;
        await setTokens(accessToken, refreshToken, expiresAt);

        // Check for post-login action (e.g., upgrade to Premium)
        const postLoginAction = getPostLoginAction();
        if (postLoginAction) {
          clearPostLoginAction();

          // Redirect based on stored action
          if (postLoginAction.action === 'upgrade') {
            navigate('/settings?upgrade=true');
            return;
          }
        }

        // Default redirect to dashboard
        navigate('/dashboard');
      } else {
        navigate('/?error=missing_tokens');
      }
    };

    handleCallback();
  }, [searchParams, navigate, setTokens]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <div className="text-center space-y-4">
        <Loader2 className="w-12 h-12 animate-spin mx-auto text-primary" />
        <h2 className="text-2xl font-semibold text-foreground">
          Authenticating with Reddit...
        </h2>
        <p className="text-muted-foreground">
          Please wait while we complete your login
        </p>
      </div>
    </div>
  );
};

export default AuthCallback;