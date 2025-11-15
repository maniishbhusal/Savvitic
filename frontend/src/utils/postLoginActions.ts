/**
 * Post-login action utilities for handling redirects after authentication.
 * Stores user intentions (like upgrading to Premium) before OAuth redirect.
 */

const POST_LOGIN_ACTION_KEY = 'savvitic_post_login_action';
const ACTION_EXPIRY_MS = 10 * 60 * 1000; // 10 minutes

export interface PostLoginAction {
  action: 'upgrade' | 'dashboard';
  tier?: 'PREMIUM';
  timestamp: number;
}

/**
 * Store a post-login action in localStorage.
 * This action will be retrieved after OAuth callback to redirect user appropriately.
 */
export const setPostLoginAction = (action: PostLoginAction['action'], data?: Partial<PostLoginAction>): void => {
  const actionData: PostLoginAction = {
    action,
    timestamp: Date.now(),
    ...data,
  };

  try {
    localStorage.setItem(POST_LOGIN_ACTION_KEY, JSON.stringify(actionData));
  } catch (error) {
    console.error('Failed to store post-login action:', error);
  }
};

/**
 * Retrieve and validate stored post-login action.
 * Returns null if action doesn't exist or has expired.
 */
export const getPostLoginAction = (): PostLoginAction | null => {
  try {
    const stored = localStorage.getItem(POST_LOGIN_ACTION_KEY);
    if (!stored) return null;

    const action: PostLoginAction = JSON.parse(stored);

    // Check if action has expired (older than 10 minutes)
    const isExpired = Date.now() - action.timestamp > ACTION_EXPIRY_MS;
    if (isExpired) {
      clearPostLoginAction();
      return null;
    }

    return action;
  } catch (error) {
    console.error('Failed to retrieve post-login action:', error);
    clearPostLoginAction();
    return null;
  }
};

/**
 * Clear stored post-login action from localStorage.
 */
export const clearPostLoginAction = (): void => {
  try {
    localStorage.removeItem(POST_LOGIN_ACTION_KEY);
  } catch (error) {
    console.error('Failed to clear post-login action:', error);
  }
};

/**
 * Check if a post-login action exists and is valid.
 */
export const hasPostLoginAction = (): boolean => {
  return getPostLoginAction() !== null;
};
