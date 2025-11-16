import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  getPosts,
  getPostById,
  updatePostNotes,
  deletePost,
  searchPosts,
  importRedditPosts,
  syncRedditPosts,
  getImportStatus,
  getSubreddits,
  type PostsFilters,
  type SavedPost,
  type SavedPostDetail,
  type ImportJob,
  type ImportPostsResponse,
  type PostsListResponse,
} from '@/lib/api';

// Query Keys
export const postsKeys = {
  all: ['posts'] as const,
  lists: () => [...postsKeys.all, 'list'] as const,
  list: (filters?: PostsFilters) => [...postsKeys.lists(), filters] as const,
  details: () => [...postsKeys.all, 'detail'] as const,
  detail: (id: number) => [...postsKeys.details(), id] as const,
  search: (query: string) => [...postsKeys.all, 'search', query] as const,
  import: () => [...postsKeys.all, 'import'] as const,
  importStatus: () => [...postsKeys.import(), 'status'] as const,
  subreddits: () => [...postsKeys.all, 'subreddits'] as const,
};

// =====================
// Query Hooks
// =====================

/**
 * Fetch paginated list of posts with optional filters
 * @param filters - Optional filters (subreddit, post_type, search, page)
 * @param enabled - Whether the query should run (default: true)
 */
export const usePosts = (filters?: PostsFilters, enabled = true) => {
  return useQuery<PostsListResponse, Error>({
    queryKey: postsKeys.list(filters),
    queryFn: () => getPosts(filters),
    staleTime: 2 * 60 * 1000, // 2 minutes
    enabled,
  });
};

/**
 * Fetch single post details
 * @param postId - Post ID
 * @param enabled - Whether the query should run (default: true)
 */
export const usePost = (postId: number, enabled = true) => {
  return useQuery<SavedPostDetail, Error>({
    queryKey: postsKeys.detail(postId),
    queryFn: () => getPostById(postId),
    staleTime: 5 * 60 * 1000, // 5 minutes
    enabled: enabled && postId > 0,
  });
};

/**
 * Search posts by title/content
 * @param query - Search query
 * @param enabled - Whether the query should run (default: true)
 */
export const useSearchPosts = (query: string, enabled = true) => {
  return useQuery<PostsListResponse, Error>({
    queryKey: postsKeys.search(query),
    queryFn: () => searchPosts(query),
    staleTime: 1 * 60 * 1000, // 1 minute
    enabled: enabled && query.length > 0,
  });
};

/**
 * Get latest import job status
 * @param enabled - Whether the query should run (default: true)
 * @param refetchInterval - Polling interval in milliseconds (default: 5000 for active imports)
 */
export const useImportStatus = (enabled = true, refetchInterval?: number) => {
  return useQuery<ImportJob, Error>({
    queryKey: postsKeys.importStatus(),
    queryFn: getImportStatus,
    staleTime: 0, // Always fetch fresh data
    refetchInterval: (query) => {
      // Auto-poll every 5 seconds if import is in progress
      const data = query.state.data;
      if (data?.status === 'IN_PROGRESS' || data?.status === 'PENDING') {
        return refetchInterval || 5000;
      }
      return false; // Stop polling when complete/failed
    },
    enabled,
  });
};

/**
 * Get list of unique subreddits from user's posts
 * @param enabled - Whether the query should run (default: true)
 */
export const useSubreddits = (enabled = true) => {
  return useQuery<string[], Error>({
    queryKey: postsKeys.subreddits(),
    queryFn: getSubreddits,
    staleTime: 10 * 60 * 1000, // 10 minutes
    enabled,
  });
};

// =====================
// Mutation Hooks
// =====================

/**
 * Update post notes
 */
export const useUpdatePostNotes = () => {
  const queryClient = useQueryClient();

  return useMutation<SavedPostDetail, Error, { postId: number; notes: string }>({
    mutationFn: ({ postId, notes }) => updatePostNotes(postId, notes),
    onSuccess: (data, variables) => {
      // Update the post detail cache
      queryClient.setQueryData(postsKeys.detail(variables.postId), data);

      // Invalidate posts list to refetch with updated notes
      queryClient.invalidateQueries({ queryKey: postsKeys.lists() });
    },
  });
};

/**
 * Delete a post (soft delete)
 */
export const useDeletePost = () => {
  const queryClient = useQueryClient();

  return useMutation<void, Error, number>({
    mutationFn: (postId) => deletePost(postId),
    onSuccess: (_, postId) => {
      // Remove from cache
      queryClient.removeQueries({ queryKey: postsKeys.detail(postId) });

      // Invalidate lists to refetch without deleted post
      queryClient.invalidateQueries({ queryKey: postsKeys.lists() });

      // Invalidate subreddits (in case deleted post was last from a subreddit)
      queryClient.invalidateQueries({ queryKey: postsKeys.subreddits() });
    },
  });
};

/**
 * Import Reddit saved posts
 */
export const useImportPosts = () => {
  const queryClient = useQueryClient();

  return useMutation<ImportPostsResponse, Error, void>({
    mutationFn: importRedditPosts,
    onSuccess: () => {
      // Start polling import status
      queryClient.invalidateQueries({ queryKey: postsKeys.importStatus() });
    },
  });
};

/**
 * Sync new Reddit saved posts (incremental import)
 */
export const useSyncPosts = () => {
  const queryClient = useQueryClient();

  return useMutation<ImportPostsResponse, Error, void>({
    mutationFn: syncRedditPosts,
    onSuccess: () => {
      // Start polling import status
      queryClient.invalidateQueries({ queryKey: postsKeys.importStatus() });
    },
  });
};

// =====================
// Utility Hooks
// =====================

/**
 * Hook to check if user has any posts
 */
export const useHasPosts = () => {
  const { data, isLoading } = usePosts({ page: 1 });
  return {
    hasPosts: (data?.count ?? 0) > 0,
    isLoading,
  };
};

/**
 * Hook to get post type icon
 */
export const usePostTypeIcon = (postType: SavedPost['post_type']): string => {
  const icons: Record<SavedPost['post_type'], string> = {
    text: '📝',
    link: '🔗',
    image: '🖼️',
    video: '🎥',
    gallery: '🎞️',
  };
  return icons[postType] || '📄';
};

/**
 * Hook to format Reddit date
 */
export const useFormatRedditDate = (dateString: string): string => {
  const date = new Date(dateString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return 'just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 30) return `${diffDays}d ago`;

  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
};
