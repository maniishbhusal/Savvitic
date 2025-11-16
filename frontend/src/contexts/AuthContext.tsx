import React, { createContext, useContext, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api, { refreshTokenIfNeeded } from '@/lib/api';
import { setTokens as storeTokens, clearTokens, hasValidTokens, getRefreshToken } from '@/lib/auth';

interface User {
  username: string;
  reddit_id: string;
  email: string;
  email_collection_completed?: boolean;
  email_notifications_enabled?: boolean;
  email_verified?: boolean;
  email_verification_sent_at?: string | null;
  is_onboarding_complete?: boolean;
  has_reddit_auth?: boolean;
  last_import_completed_at?: string | null;
  last_synced_reddit_post_id?: string | null;
}

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: () => void;
  logout: () => void;
  setTokens: (accessToken: string, refreshToken: string, expiresAt?: number) => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const navigate = useNavigate();

  const isAuthenticated = !!user;

  // Fetch user profile on mount if tokens exist
  // Proactively refresh token if it's expired or expiring soon
  useEffect(() => {
    const initAuth = async () => {
      // Check if user has tokens
      if (!hasValidTokens()) {
        setIsLoading(false);
        return;
      }

      try {
        // Proactively refresh token if needed (expired or < 5 min remaining)
        await refreshTokenIfNeeded();

        // Fetch user profile
        const response = await api.get('/auth/profile/');
        setUser(response.data);
      } catch (error) {
        console.error('Failed to initialize auth:', error);
        clearTokens();
      }

      setIsLoading(false);
    };

    initAuth();
  }, []);

  const login = async () => {
    try {
      setIsLoading(true);
      const response = await api.get('/auth/reddit/login/');
      const { auth_url } = response.data;
      
      // Redirect to Reddit OAuth
      window.location.href = auth_url;
    } catch (error) {
      console.error('Login failed:', error);
      setIsLoading(false);
    }
  };

  const setTokens = async (accessToken: string, refreshToken: string, expiresAt?: number) => {
    // Calculate expiration if not provided (default: 60 minutes from now)
    const tokenExpiresAt = expiresAt || Math.floor(Date.now() / 1000) + (60 * 60);

    // Store tokens with expiration time
    storeTokens(accessToken, refreshToken, tokenExpiresAt);

    try {
      const response = await api.get('/auth/profile/');
      setUser(response.data);
    } catch (error) {
      console.error('Failed to fetch user profile:', error);
    }
  };

  const refreshUser = async () => {
    try {
      const response = await api.get('/auth/profile/');
      setUser(response.data);
    } catch (error) {
      console.error('Failed to refresh user profile:', error);
    }
  };

  const logout = async () => {
    try {
      const refreshToken = getRefreshToken();
      if (refreshToken) {
        // Call backend to blacklist the refresh token
        await api.post('/auth/logout/', { refresh_token: refreshToken });
      }
    } catch (error) {
      console.error('Logout failed:', error);
      // Continue with logout even if backend call fails
    } finally {
      // Always clear local tokens and redirect
      clearTokens();
      setUser(null);
      navigate('/');
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated,
        login,
        logout,
        setTokens,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};