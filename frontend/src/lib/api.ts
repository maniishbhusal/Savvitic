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

export interface ExcessDataResponse {
  posts: {
    total: number;
    limit: number;
    excess: number;
    can_import: boolean;
    visible: number;
  };
  reminders: {
    total: number;
    active: number;
    inactive: number;
    limit: number;
    excess: number;
    can_create: boolean;
  };
}

/**
 * Get excess data information after subscription downgrade
 */
export const getExcessData = async (): Promise<ExcessDataResponse> => {
  const response = await api.get('/subscriptions/excess-data/');
  return response.data;
};

// =====================
// Posts API
// =====================

export type PostType = 'text' | 'link' | 'image' | 'video' | 'gallery';
export type ImportStatus = 'PENDING' | 'IN_PROGRESS' | 'COMPLETED' | 'FAILED';

export interface SavedPost {
  id: number;
  reddit_post_id: string;
  title: string;
  content: string;
  author: string;
  subreddit: string;
  post_type: PostType;
  url: string;
  thumbnail: string | null;
  score: number;
  num_comments: number;
  reddit_created_at: string;
  saved_at: string;
  notes: string;
  is_deleted: boolean;
  deleted_at: string | null;
}

// Forward declaration of Tag interface (defined later in file)
export interface TagInPost {
  id: number;
  name: string;
  color: string;
  created_at: string;
}

// Detail view includes tags
export interface SavedPostDetail extends SavedPost {
  tags: TagInPost[];
}

export interface ImportJob {
  id: number;
  user: number;
  status: ImportStatus;
  total_items: number;
  processed_items: number;
  failed_items: number;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
  estimated_time_remaining: number | null;
  progress_percentage: number;
  is_complete: boolean;
  created_at: string;
}

export interface PostsListResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: SavedPost[];
}

export interface ImportPostsResponse {
  job_id: number;
  task_id: string;
  message: string;
}

export interface PostsFilters {
  subreddit?: string;
  post_type?: PostType;
  search?: string;
  tag?: number;
  page?: number;
}

/**
 * Get paginated list of saved posts with optional filters
 */
export const getPosts = async (filters?: PostsFilters): Promise<PostsListResponse> => {
  const params = new URLSearchParams();

  if (filters?.subreddit) params.append('subreddit', filters.subreddit);
  if (filters?.post_type) params.append('post_type', filters.post_type);
  if (filters?.search) params.append('search', filters.search);
  if (filters?.tag) params.append('tag', filters.tag.toString());
  if (filters?.page) params.append('page', filters.page.toString());

  const response = await api.get(`/posts/?${params.toString()}`);
  return response.data;
};

/**
 * Get single post details
 */
export const getPostById = async (postId: number): Promise<SavedPostDetail> => {
  const response = await api.get(`/posts/${postId}/`);
  return response.data;
};

/**
 * Update post notes
 */
export const updatePostNotes = async (
  postId: number,
  notes: string
): Promise<SavedPostDetail> => {
  const response = await api.patch(`/posts/${postId}/`, { notes });
  return response.data;
};

/**
 * Soft delete a post
 */
export const deletePost = async (postId: number): Promise<void> => {
  await api.delete(`/posts/${postId}/`);
};

/**
 * Search posts by title/content
 */
export const searchPosts = async (query: string): Promise<PostsListResponse> => {
  const response = await api.get(`/posts/search/?q=${encodeURIComponent(query)}`);
  return response.data;
};

/**
 * Trigger import of Reddit saved posts
 */
export const importRedditPosts = async (): Promise<ImportPostsResponse> => {
  const response = await api.post('/posts/import/');
  return response.data;
};

/**
 * Trigger incremental sync of new Reddit saved posts
 */
export const syncRedditPosts = async (): Promise<ImportPostsResponse> => {
  const response = await api.post('/posts/import/', { incremental: true });
  return response.data;
};

/**
 * Get latest import job status
 */
export const getImportStatus = async (): Promise<ImportJob> => {
  const response = await api.get('/posts/import/status/');
  return response.data;
};

/**
 * Get list of unique subreddits from user's saved posts
 * This is derived client-side from posts data
 */
export const getSubreddits = async (): Promise<string[]> => {
  const response = await api.get('/posts/?page_size=1000'); // Get all posts
  const posts: SavedPost[] = response.data.results;
  const subreddits = Array.from(new Set(posts.map(post => post.subreddit)));
  return subreddits.sort();
};

// =====================
// Tags API
// =====================

export interface Tag {
  id: number;
  name: string;
  color: string;
  created_at: string;
}

export interface TagWithCount extends Tag {
  post_count: number;
}

export interface CreateTagData {
  name: string;
  color?: string;
}

export interface UpdateTagData {
  name?: string;
  color?: string;
}

export interface AddTagsToPostData {
  tag_ids: number[];
}

/**
 * Get all tags for the authenticated user with post counts
 */
export const getTags = async (): Promise<TagWithCount[]> => {
  const response = await api.get('/tags/');
  return response.data;
};

/**
 * Create a new tag
 */
export const createTag = async (data: CreateTagData): Promise<Tag> => {
  const response = await api.post('/tags/', data);
  return response.data;
};

/**
 * Update an existing tag
 */
export const updateTag = async (id: number, data: UpdateTagData): Promise<Tag> => {
  const response = await api.patch(`/tags/${id}/`, data);
  return response.data;
};

/**
 * Delete a tag (removes from all posts)
 */
export const deleteTag = async (id: number): Promise<void> => {
  await api.delete(`/tags/${id}/`);
};

/**
 * Get tag suggestions for autocomplete
 */
export const getTagSuggestions = async (query: string): Promise<TagWithCount[]> => {
  const response = await api.get(`/tags/suggestions/?q=${encodeURIComponent(query)}`);
  return response.data;
};

/**
 * Bulk add tags to a post
 */
export const addTagsToPost = async (
  postId: number,
  tagIds: number[]
): Promise<SavedPostDetail> => {
  const response = await api.post(`/posts/${postId}/tags/`, { tag_ids: tagIds });
  return response.data;
};

/**
 * Remove a tag from a post
 */
export const removeTagFromPost = async (postId: number, tagId: number): Promise<void> => {
  await api.delete(`/posts/${postId}/tags/${tagId}/`);
};

// =====================
// Reminders API
// =====================

export interface PostInReminder {
  id: number;
  title: string;
  subreddit: string;
  thumbnail: string | null;
  url: string;
}

export interface Reminder {
  id: number;
  post: PostInReminder;
  reminder_date: string;
  message: string;
  is_active: boolean;
  is_triggered: boolean;
  is_read: boolean;
  is_snoozed: boolean;
  triggered_at: string | null;
  read_at: string | null;
  email_sent_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface RemindersListResponse {
  count: number;
  limit: number;
  offset: number;
  results: Reminder[];
}

export interface CreateReminderData {
  post: number;  // Post ID
  reminder_date: string;  // ISO datetime string
  message?: string;
}

export interface UpdateReminderData {
  reminder_date?: string;
  message?: string;
}

export interface UnreadCountResponse {
  unread_count: number;
}

export interface UpdateEmailPreferencesData {
  notification_email?: string;
  email_notifications_enabled?: boolean;
}

export type ReminderFilter = 'upcoming' | 'triggered' | 'all';

/**
 * Get list of reminders with optional filtering
 */
export const getReminders = async (
  filter: ReminderFilter = 'all',
  limit = 20,
  offset = 0
): Promise<RemindersListResponse> => {
  const params = new URLSearchParams();
  params.append('filter', filter);
  params.append('limit', limit.toString());
  params.append('offset', offset.toString());

  const response = await api.get(`/reminders/?${params.toString()}`);
  return response.data;
};

/**
 * Get count of unread triggered reminders (for notification badge)
 */
export const getUnreadCount = async (): Promise<UnreadCountResponse> => {
  const response = await api.get('/reminders/unread-count/');
  return response.data;
};

/**
 * Get single reminder details
 */
export const getReminderById = async (id: number): Promise<Reminder> => {
  const response = await api.get(`/reminders/${id}/`);
  return response.data;
};

/**
 * Get reminders for a specific post
 */
export const getRemindersByPostId = async (postId: number): Promise<Reminder[]> => {
  const response = await api.get(`/reminders/?post=${postId}`);
  return response.data.results;
};

/**
 * Create a new reminder
 */
export const createReminder = async (data: CreateReminderData): Promise<Reminder> => {
  const response = await api.post('/reminders/', data);
  return response.data;
};

/**
 * Update an existing reminder
 */
export const updateReminder = async (
  id: number,
  data: UpdateReminderData
): Promise<Reminder> => {
  const response = await api.patch(`/reminders/${id}/`, data);
  return response.data;
};

/**
 * Delete a reminder
 */
export const deleteReminder = async (id: number): Promise<void> => {
  await api.delete(`/reminders/${id}/`);
};

/**
 * Mark a reminder as read
 */
export const markReminderAsRead = async (id: number): Promise<Reminder> => {
  const response = await api.post(`/reminders/${id}/mark-read/`);
  return response.data;
};

/**
 * Update user's email notification preferences
 * Uses the user profile endpoint with PATCH method
 */
export const updateNotificationEmail = async (
  email: string,
  enabled: boolean
): Promise<void> => {
  await api.patch('/auth/profile/', {
    email: email,
    email_notifications_enabled: enabled,
  });
};

// =====================
// Email Verification API
// =====================

export interface SendVerificationEmailResponse {
  message: string;
  email: string;
  expires_in_hours: number;
}

/**
 * Send or resend email verification email
 */
export const sendVerificationEmail = async (): Promise<SendVerificationEmailResponse> => {
  const response = await api.post('/auth/send-verification-email/');
  return response.data;
};

/**
 * Verify email using token (handled via backend redirect)
 * This is typically called by clicking the link in the email
 */
export const verifyEmail = async (token: string): Promise<void> => {
  const response = await api.get(`/auth/verify-email/${token}/`);
  return response.data;
};

export default api;