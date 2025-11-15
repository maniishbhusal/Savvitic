/**
 * Subscription management hooks for DodoPayments integration.
 *
 * Provides hooks for:
 * - Fetching subscription details and usage stats
 * - Creating checkout sessions for Premium upgrade
 * - Canceling subscriptions
 * - Accessing billing portal
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';

// Types
export interface Subscription {
  id: number;
  tier: 'FREE' | 'PREMIUM';
  posts_limit: number;
  reminders_limit: number;
  posts_count: number;
  reminders_count: number;
  subscription_status: 'ACTIVE' | 'CANCELLED' | 'EXPIRED' | 'PAST_DUE';
  dodo_customer_id: string | null;
  dodo_subscription_id: string | null;
  current_period_start: string | null;
  current_period_end: string | null;
  cancel_at_period_end: boolean;
  created_at: string;
  updated_at: string;
  is_premium: boolean;
  can_import_more: boolean;
  can_create_reminder: boolean;
}

export interface UsageStats {
  tier: 'FREE' | 'PREMIUM';
  posts_count: number;
  posts_limit: number;
  reminders_count: number;
  reminders_limit: number;
  posts_percentage: number;
  reminders_percentage: number;
  is_premium: boolean;
  can_import_more: boolean;
  can_create_reminder: boolean;
}

interface CreateCheckoutRequest {
  success_url?: string;
  cancel_url?: string;
}

interface CreateCheckoutResponse {
  checkout_url: string;
  message: string;
}

interface BillingPortalResponse {
  portal_url: string;
  message: string;
}

interface CancelSubscriptionResponse {
  message: string;
  current_period_end: string | null;
  tier: string;
}

/**
 * Hook to fetch current subscription details.
 *
 * @returns Query object with subscription data
 *
 * @example
 * const { data: subscription, isLoading } = useSubscription();
 * if (subscription?.is_premium) {
 *   // Show premium features
 * }
 */
export const useSubscription = () => {
  const { isAuthenticated } = useAuth();

  return useQuery<Subscription>({
    queryKey: ['subscription'],
    queryFn: async () => {
      const response = await api.get('/subscriptions/me/');
      return response.data;
    },
    enabled: isAuthenticated, // Only fetch if user is authenticated
    staleTime: 5 * 60 * 1000, // 5 minutes
    retry: false, // Don't retry on 401 errors
  });
};

/**
 * Hook to fetch usage statistics and limits.
 *
 * @returns Query object with usage stats
 *
 * @example
 * const { data: usage } = useUsage();
 * console.log(`Posts: ${usage.posts_count}/${usage.posts_limit}`);
 */
export const useUsage = () => {
  const { isAuthenticated } = useAuth();

  return useQuery<UsageStats>({
    queryKey: ['usage'],
    queryFn: async () => {
      const response = await api.get('/subscriptions/usage/');
      return response.data;
    },
    enabled: isAuthenticated, // Only fetch if user is authenticated
    staleTime: 30 * 1000, // 30 seconds (more frequent updates for usage)
    retry: false, // Don't retry on 401 errors
  });
};

/**
 * Hook to create a DodoPayments checkout session.
 *
 * Redirects user to DodoPayments hosted checkout page on success.
 *
 * @returns Mutation object for creating checkout
 *
 * @example
 * const createCheckout = useCreateCheckout();
 *
 * const handleUpgrade = () => {
 *   createCheckout.mutate({
 *     success_url: window.location.origin + '/checkout/success',
 *     cancel_url: window.location.origin + '/dashboard',
 *   });
 * };
 */
export const useCreateCheckout = () => {
  return useMutation<CreateCheckoutResponse, Error, CreateCheckoutRequest>({
    mutationFn: async (data) => {
      const response = await api.post('/subscriptions/create-checkout/', data);
      return response.data;
    },
    onSuccess: (data) => {
      // Redirect to DodoPayments checkout page
      window.location.href = data.checkout_url;
    },
    onError: (error: unknown) => {
      const errorMessage = (error as { response?: { data?: { error?: string } } })?.response?.data?.error || 'Failed to create checkout session';
      const errorCode = (error as { response?: { data?: { code?: string } } })?.response?.data?.code;

      if (errorCode === 'ALREADY_PREMIUM') {
        toast.error('You already have a Premium subscription');
      } else if (errorCode === 'CONFIGURATION_ERROR') {
        toast.error('Payment system configuration error. Please contact support.');
      } else {
        toast.error(errorMessage);
      }
    },
  });
};

/**
 * Hook to cancel an active Premium subscription.
 *
 * Subscription remains active until current billing period ends.
 *
 * @returns Mutation object for canceling subscription
 *
 * @example
 * const cancelSubscription = useCancelSubscription();
 *
 * const handleCancel = () => {
 *   if (confirm('Are you sure you want to cancel?')) {
 *     cancelSubscription.mutate();
 *   }
 * };
 */
export const useCancelSubscription = () => {
  const queryClient = useQueryClient();

  return useMutation<CancelSubscriptionResponse, Error>({
    mutationFn: async () => {
      const response = await api.post('/subscriptions/cancel/');
      return response.data;
    },
    onSuccess: (data) => {
      // Invalidate subscription queries to refetch updated data
      queryClient.invalidateQueries({ queryKey: ['subscription'] });
      queryClient.invalidateQueries({ queryKey: ['usage'] });

      toast.success(data.message, {
        description: data.current_period_end
          ? `Access continues until ${new Date(data.current_period_end).toLocaleDateString()}`
          : undefined,
      });
    },
    onError: (error: unknown) => {
      const errorMessage = (error as { response?: { data?: { error?: string } } })?.response?.data?.error || 'Failed to cancel subscription';
      const errorCode = (error as { response?: { data?: { code?: string } } })?.response?.data?.code;

      if (errorCode === 'NOT_PREMIUM') {
        toast.error('No active Premium subscription to cancel');
      } else if (errorCode === 'NO_SUBSCRIPTION_ID') {
        toast.error('Subscription not found. Please contact support.');
      } else {
        toast.error(errorMessage);
      }
    },
  });
};

/**
 * Hook to get billing portal URL.
 *
 * Opens DodoPayments billing portal in new tab where users can:
 * - View invoices
 * - Update payment methods
 * - Manage subscription
 *
 * @returns Mutation object for getting portal URL
 *
 * @example
 * const getBillingPortal = useBillingPortal();
 *
 * const handleManageBilling = () => {
 *   getBillingPortal.mutate();
 * };
 */
export const useBillingPortal = () => {
  return useMutation<BillingPortalResponse, Error>({
    mutationFn: async () => {
      const response = await api.get('/subscriptions/billing-portal/');
      return response.data;
    },
    onSuccess: (data) => {
      // Open billing portal in new tab
      window.open(data.portal_url, '_blank', 'noopener,noreferrer');
      toast.success('Opening billing portal...');
    },
    onError: (error: unknown) => {
      const errorMessage = (error as { response?: { data?: { error?: string } } })?.response?.data?.error || 'Failed to access billing portal';
      const errorCode = (error as { response?: { data?: { code?: string } } })?.response?.data?.code;

      if (errorCode === 'NO_CUSTOMER_ID') {
        toast.error('No billing account found. Please upgrade to Premium first.');
      } else {
        toast.error(errorMessage);
      }
    },
  });
};
