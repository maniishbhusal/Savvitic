/**
 * Token management utilities
 * Handles JWT token validation, expiration checking, and refresh logic
 */

// Token refresh buffer: refresh tokens this many seconds before expiration
const TOKEN_REFRESH_BUFFER_SECONDS = 5 * 60; // 5 minutes

/**
 * Get access token from localStorage
 */
export const getAccessToken = (): string | null => {
  return localStorage.getItem('access_token');
};

/**
 * Get refresh token from localStorage
 */
export const getRefreshToken = (): string | null => {
  return localStorage.getItem('refresh_token');
};

/**
 * Get token expiration time from localStorage
 * @returns Expiration timestamp in seconds, or null if not found
 */
export const getTokenExpiresAt = (): number | null => {
  const expiresAt = localStorage.getItem('access_token_expires_at');
  return expiresAt ? parseInt(expiresAt, 10) : null;
};

/**
 * Store tokens and expiration time in localStorage
 */
export const setTokens = (
  accessToken: string,
  refreshToken: string,
  expiresAt: number
): void => {
  localStorage.setItem('access_token', accessToken);
  localStorage.setItem('refresh_token', refreshToken);
  localStorage.setItem('access_token_expires_at', expiresAt.toString());
};

/**
 * Clear all tokens from localStorage
 */
export const clearTokens = (): void => {
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  localStorage.removeItem('access_token_expires_at');
};

/**
 * Check if access token is expired
 * @returns true if token is expired or missing
 */
export const isTokenExpired = (): boolean => {
  const expiresAt = getTokenExpiresAt();

  if (!expiresAt) {
    return true;
  }

  const currentTime = Math.floor(Date.now() / 1000); // Current time in seconds
  return currentTime >= expiresAt;
};

/**
 * Check if token needs refresh (within buffer time before expiration)
 * @returns true if token should be refreshed proactively
 */
export const needsTokenRefresh = (): boolean => {
  const expiresAt = getTokenExpiresAt();

  if (!expiresAt) {
    return true;
  }

  const currentTime = Math.floor(Date.now() / 1000);
  const timeUntilExpiration = expiresAt - currentTime;

  // Refresh if expired or will expire within buffer time
  return timeUntilExpiration <= TOKEN_REFRESH_BUFFER_SECONDS;
};

/**
 * Get time until token expiration
 * @returns Seconds until expiration, or null if no expiration time found
 */
export const getTimeUntilExpiration = (): number | null => {
  const expiresAt = getTokenExpiresAt();

  if (!expiresAt) {
    return null;
  }

  const currentTime = Math.floor(Date.now() / 1000);
  return Math.max(0, expiresAt - currentTime);
};

/**
 * Check if user has valid tokens (both access and refresh)
 */
export const hasValidTokens = (): boolean => {
  const accessToken = getAccessToken();
  const refreshToken = getRefreshToken();
  return !!(accessToken && refreshToken);
};
