import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  getTags,
  createTag,
  updateTag,
  deleteTag,
  addTagsToPost,
  removeTagFromPost,
  type Tag,
  type TagWithCount,
  type CreateTagData,
  type UpdateTagData,
  type SavedPostDetail,
} from '@/lib/api';
import { postsKeys } from './usePosts';

// Query Keys
export const tagsKeys = {
  all: ['tags'] as const,
  lists: () => [...tagsKeys.all, 'list'] as const,
  list: () => [...tagsKeys.lists()] as const,
};

// =====================
// Query Hooks
// =====================

/**
 * Fetch all tags for the authenticated user with post counts
 */
export const useTags = (enabled = true) => {
  return useQuery<TagWithCount[], Error>({
    queryKey: tagsKeys.list(),
    queryFn: getTags,
    staleTime: 5 * 60 * 1000, // 5 minutes
    enabled,
  });
};

// =====================
// Mutation Hooks
// =====================

/**
 * Create a new tag
 */
export const useCreateTag = () => {
  const queryClient = useQueryClient();

  return useMutation<Tag, Error, CreateTagData>({
    mutationFn: createTag,
    onSuccess: () => {
      // Invalidate tags list to refetch with new tag
      queryClient.invalidateQueries({ queryKey: tagsKeys.lists() });
    },
  });
};

/**
 * Update an existing tag
 */
export const useUpdateTag = () => {
  const queryClient = useQueryClient();

  return useMutation<Tag, Error, { id: number; data: UpdateTagData }>({
    mutationFn: ({ id, data }) => updateTag(id, data),
    onSuccess: () => {
      // Invalidate tags list to refetch with updated tag
      queryClient.invalidateQueries({ queryKey: tagsKeys.lists() });

      // Invalidate all post details since they contain tag data
      queryClient.invalidateQueries({ queryKey: postsKeys.details() });

      // Invalidate posts list to show updated tags
      queryClient.invalidateQueries({ queryKey: postsKeys.lists() });
    },
  });
};

/**
 * Delete a tag (removes from all posts)
 */
export const useDeleteTag = () => {
  const queryClient = useQueryClient();

  return useMutation<void, Error, number>({
    mutationFn: deleteTag,
    onSuccess: () => {
      // Invalidate tags list to refetch without deleted tag
      queryClient.invalidateQueries({ queryKey: tagsKeys.lists() });

      // Invalidate all post details since they may have had this tag
      queryClient.invalidateQueries({ queryKey: postsKeys.details() });

      // Invalidate posts list
      queryClient.invalidateQueries({ queryKey: postsKeys.lists() });
    },
  });
};

/**
 * Add tags to a post
 */
export const useAddTagsToPost = () => {
  const queryClient = useQueryClient();

  return useMutation<
    SavedPostDetail,
    Error,
    { postId: number; tagIds: number[] },
    { previousPost: SavedPostDetail | undefined }
  >({
    mutationFn: ({ postId, tagIds }) => addTagsToPost(postId, tagIds),
    onMutate: async ({ postId, tagIds }) => {
      // Cancel any outgoing refetches
      await queryClient.cancelQueries({ queryKey: postsKeys.detail(postId) });

      // Snapshot the previous value
      const previousPost = queryClient.getQueryData<SavedPostDetail>(
        postsKeys.detail(postId)
      );

      // Optimistically update post detail
      if (previousPost) {
        const allTags = queryClient.getQueryData<TagWithCount[]>(
          tagsKeys.list()
        );
        if (allTags) {
          const newTags = allTags.filter((tag) => tagIds.includes(tag.id));
          queryClient.setQueryData<SavedPostDetail>(
            postsKeys.detail(postId),
            {
              ...previousPost,
              tags: [
                ...previousPost.tags,
                ...newTags.filter(
                  (newTag) =>
                    !previousPost.tags.some((t) => t.id === newTag.id)
                ),
              ],
            }
          );
        }
      }

      return { previousPost };
    },
    onError: (_err, { postId }, context) => {
      // Rollback on error
      if (context?.previousPost) {
        queryClient.setQueryData(
          postsKeys.detail(postId),
          context.previousPost
        );
      }
    },
    onSuccess: (data, { postId }) => {
      // Update the post detail cache with server response
      queryClient.setQueryData(postsKeys.detail(postId), data);

      // Invalidate tags list to update post counts
      queryClient.invalidateQueries({ queryKey: tagsKeys.lists() });

      // Invalidate posts list to show updated tags
      queryClient.invalidateQueries({ queryKey: postsKeys.lists() });
    },
  });
};

/**
 * Remove a tag from a post
 */
export const useRemoveTagFromPost = () => {
  const queryClient = useQueryClient();

  return useMutation<
    void,
    Error,
    { postId: number; tagId: number },
    { previousPost: SavedPostDetail | undefined }
  >({
    mutationFn: ({ postId, tagId }) => removeTagFromPost(postId, tagId),
    onMutate: async ({ postId, tagId }) => {
      // Cancel any outgoing refetches
      await queryClient.cancelQueries({ queryKey: postsKeys.detail(postId) });

      // Snapshot the previous value
      const previousPost = queryClient.getQueryData<SavedPostDetail>(
        postsKeys.detail(postId)
      );

      // Optimistically update post detail
      if (previousPost) {
        queryClient.setQueryData<SavedPostDetail>(postsKeys.detail(postId), {
          ...previousPost,
          tags: previousPost.tags.filter((tag) => tag.id !== tagId),
        });
      }

      return { previousPost };
    },
    onError: (_err, { postId }, context) => {
      // Rollback on error
      if (context?.previousPost) {
        queryClient.setQueryData(
          postsKeys.detail(postId),
          context.previousPost
        );
      }
    },
    onSuccess: (_, { postId }) => {
      // Refetch post detail to ensure consistency
      queryClient.invalidateQueries({ queryKey: postsKeys.detail(postId) });

      // Invalidate tags list to update post counts
      queryClient.invalidateQueries({ queryKey: tagsKeys.lists() });

      // Invalidate posts list to show updated tags
      queryClient.invalidateQueries({ queryKey: postsKeys.lists() });
    },
  });
};

// =====================
// Utility Hooks
// =====================

/**
 * Hook to check if user has any tags
 */
export const useHasTags = () => {
  const { data, isLoading } = useTags();
  return {
    hasTags: (data?.length ?? 0) > 0,
    isLoading,
  };
};

/**
 * Hook to get tag by ID
 */
export const useTagById = (tagId: number) => {
  const { data: tags } = useTags();
  return tags?.find((tag) => tag.id === tagId);
};
