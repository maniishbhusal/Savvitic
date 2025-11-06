import axios from 'axios';
import {
  setTokens,
  clearTokens,
  getAccessToken,
  getRefreshToken,
  needsTokenRefresh
} from './auth';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true, // Important for session cookies
  headers: {
    'Content-Type': 'application/json',
  },
});

// Token refresh state management (prevents race conditions)
let isRefreshing = false;
let refreshSubscribers: ((token: string) => void)[] = [];

// Notify all subscribers when token is refreshed
const onTokenRefreshed = (token: string) => {
  refreshSubscribers.forEach((callback) => callback(token));
  refreshSubscribers = [];
};

// Add request to queue while refresh is in progress
const addRefreshSubscriber = (callback: (token: string) => void) => {
  refreshSubscribers.push(callback);
};

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = getAccessToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle token refresh with race condition prevention
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // If error is 401 and we haven't tried to refresh yet
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      // If a refresh is already in progress, queue this request
      if (isRefreshing) {
        return new Promise((resolve) => {
          addRefreshSubscriber((token: string) => {
            originalRequest.headers.Authorization = `Bearer ${token}`;
            resolve(api(originalRequest));
          });
        });
      }

      // Start token refresh process
      isRefreshing = true;

      try {
        const refreshToken = getRefreshToken();
        if (!refreshToken) {
          throw new Error('No refresh token available');
        }

        const response = await axios.post(
          `${API_BASE_URL}/token/refresh/`,
          { refresh: refreshToken }
        );

        const { access, refresh, expires_at } = response.data;

        // Store new tokens with expiration time
        if (expires_at) {
          setTokens(access, refresh || refreshToken, expires_at);
        } else {
          // Fallback if backend doesn't provide expires_at (calculate it)
          const expiresAt = Math.floor(Date.now() / 1000) + (60 * 60); // 60 minutes
          setTokens(access, refresh || refreshToken, expiresAt);
        }

        // Update authorization header for original request
        originalRequest.headers.Authorization = `Bearer ${access}`;

        // Notify all queued requests with new token
        onTokenRefreshed(access);

        // Reset refresh state
        isRefreshing = false;

        // Retry original request
        return api(originalRequest);
      } catch (refreshError) {
        // Reset refresh state
        isRefreshing = false;

        // Clear queued subscribers
        refreshSubscribers = [];

        // Refresh failed, logout user
        clearTokens();
        window.location.href = '/';

        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

/**
 * Proactively refresh access token if it's expired or expiring soon
 * This should be called on app mount or before making important requests
 * @returns Promise that resolves to true if token was refreshed, false otherwise
 */
export const refreshTokenIfNeeded = async (): Promise<boolean> => {
  // Check if token needs refresh (expired or within 5-min buffer)
  if (!needsTokenRefresh()) {
    return false;
  }

  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    clearTokens();
    return false;
  }

  // If already refreshing, wait for it to complete
  if (isRefreshing) {
    return new Promise((resolve) => {
      addRefreshSubscriber(() => resolve(true));
    });
  }

  isRefreshing = true;

  try {
    const response = await axios.post(
      `${API_BASE_URL}/token/refresh/`,
      { refresh: refreshToken }
    );

    const { access, refresh, expires_at } = response.data;

    // Store new tokens with expiration time
    if (expires_at) {
      setTokens(access, refresh || refreshToken, expires_at);
    } else {
      // Fallback if backend doesn't provide expires_at
      const expiresAt = Math.floor(Date.now() / 1000) + (60 * 60); // 60 minutes
      setTokens(access, refresh || refreshToken, expiresAt);
    }

    // Notify subscribers
    onTokenRefreshed(access);

    isRefreshing = false;
    return true;
  } catch (error) {
    isRefreshing = false;
    refreshSubscribers = [];
    clearTokens();
    return false;
  }
};

// =====================
// Subscription API
// =====================

export interface UsageStats {
  tier: 'FREE' | 'PREMIUM';
  posts_used: number;
  posts_limit: number;
  reminders_used: number;
  reminders_limit: number;
  posts_percentage: number;
  reminders_percentage: number;
  is_premium: boolean;
  can_import_more: boolean;
  can_create_reminder: boolean;
}

export interface SubscriptionDetails {
  id: number;
  tier: 'FREE' | 'PREMIUM';
  posts_limit: number;
  posts_count: number;
  reminders_limit: number;
  reminders_count: number;
  subscription_status: string;
  usage_stats: UsageStats;
  dodo_customer_id: string | null;
  dodo_subscription_id: string | null;
  created_at: string;
  updated_at: string;
}

/**
 * Get current usage statistics for the authenticated user
 */
export const getUsageStats = async (): Promise<UsageStats> => {
  const response = await api.get('/subscriptions/usage/');
  return response.data;
};

/**
 * Get full subscription details for the authenticated user
 */
export const getSubscriptionDetails = async (): Promise<SubscriptionDetails> => {
  const response = await api.get('/subscriptions/me/');
  return response.data;
};

export default api;