import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  getReminders,
  getUnreadCount,
  getReminderById,
  getRemindersByPostId,
  createReminder,
  updateReminder,
  deleteReminder,
  markReminderAsRead,
  type Reminder,
  type RemindersListResponse,
  type CreateReminderData,
  type UpdateReminderData,
  type ReminderFilter,
  type UnreadCountResponse,
} from '@/lib/api';
import { postsKeys } from './usePosts';

// Query Keys
export const remindersKeys = {
  all: ['reminders'] as const,
  lists: () => [...remindersKeys.all, 'list'] as const,
  list: (filter?: ReminderFilter, limit?: number, offset?: number) =>
    [...remindersKeys.lists(), { filter, limit, offset }] as const,
  details: () => [...remindersKeys.all, 'detail'] as const,
  detail: (id: number) => [...remindersKeys.details(), id] as const,
  byPost: (postId: number) => [...remindersKeys.all, 'by-post', postId] as const,
  unreadCount: () => [...remindersKeys.all, 'unread-count'] as const,
};

// =====================
// Query Hooks
// =====================

/**
 * Fetch paginated list of reminders with optional filter
 * @param filter - Filter reminders (upcoming/triggered/all)
 * @param limit - Number of reminders per page (default: 20)
 * @param offset - Pagination offset (default: 0)
 * @param enabled - Whether the query should run (default: true)
 */
export const useReminders = (
  filter: ReminderFilter = 'all',
  limit = 20,
  offset = 0,
  enabled = true
) => {
  return useQuery<RemindersListResponse, Error>({
    queryKey: remindersKeys.list(filter, limit, offset),
    queryFn: () => getReminders(filter, limit, offset),
    staleTime: 2 * 60 * 1000, // 2 minutes
    refetchOnWindowFocus: true,
    enabled,
  });
};

/**
 * Fetch unread reminder count (for notification badge)
 * @param enabled - Whether the query should run (default: true)
 */
export const useUnreadCount = (enabled = true) => {
  return useQuery<UnreadCountResponse, Error>({
    queryKey: remindersKeys.unreadCount(),
    queryFn: getUnreadCount,
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 60 * 1000, // Refetch every 60 seconds
    refetchOnWindowFocus: true,
    enabled,
  });
};

/**
 * Fetch single reminder details
 * @param reminderId - Reminder ID
 * @param enabled - Whether the query should run (default: true)
 */
export const useReminder = (reminderId: number, enabled = true) => {
  return useQuery<Reminder, Error>({
    queryKey: remindersKeys.detail(reminderId),
    queryFn: () => getReminderById(reminderId),
    staleTime: 5 * 60 * 1000, // 5 minutes
    enabled: enabled && reminderId > 0,
  });
};

/**
 * Fetch reminders for a specific post
 * @param postId - Post ID
 * @param enabled - Whether the query should run (default: true)
 */
export const usePostReminders = (postId: number, enabled = true) => {
  return useQuery<Reminder[], Error>({
    queryKey: remindersKeys.byPost(postId),
    queryFn: () => getRemindersByPostId(postId),
    staleTime: 2 * 60 * 1000, // 2 minutes
    enabled: enabled && postId > 0,
  });
};

// =====================
// Mutation Hooks
// =====================

/**
 * Create a new reminder
 */
export const useCreateReminder = () => {
  const queryClient = useQueryClient();

  return useMutation<
    Reminder,
    Error,
    CreateReminderData,
    { previousReminders: RemindersListResponse | undefined }
  >({
    mutationFn: createReminder,
    onMutate: async (newReminder) => {
      // Cancel any outgoing refetches
      await queryClient.cancelQueries({ queryKey: remindersKeys.lists() });

      // Snapshot the previous values
      const previousReminders = queryClient.getQueryData<RemindersListResponse>(
        remindersKeys.list('all', 20, 0)
      );

      // Optimistically update reminders list
      if (previousReminders) {
        const optimisticReminder: Partial<Reminder> = {
          id: Date.now(), // Temporary ID
          reminder_date: newReminder.reminder_date,
          message: newReminder.message || '',
          is_triggered: false,
          is_read: false,
          is_snoozed: false,
          triggered_at: null,
          read_at: null,
          email_sent_at: null,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        };

        queryClient.setQueryData<RemindersListResponse>(
          remindersKeys.list('all', 20, 0),
          {
            ...previousReminders,
            count: previousReminders.count + 1,
            results: [optimisticReminder as Reminder, ...previousReminders.results],
          }
        );
      }

      return { previousReminders };
    },
    onError: (_err, _newReminder, context) => {
      // Rollback on error
      if (context?.previousReminders) {
        queryClient.setQueryData(
          remindersKeys.list('all', 20, 0),
          context.previousReminders
        );
      }
    },
    onSuccess: (data) => {
      // Invalidate all reminder queries to refetch with new data
      queryClient.invalidateQueries({ queryKey: remindersKeys.lists() });
      queryClient.invalidateQueries({ queryKey: remindersKeys.unreadCount() });

      // Invalidate reminders for the specific post
      queryClient.invalidateQueries({ queryKey: remindersKeys.byPost(data.post.id) });

      // Invalidate post details (they may show reminder status)
      queryClient.invalidateQueries({ queryKey: postsKeys.details() });
    },
  });
};

/**
 * Update an existing reminder
 */
export const useUpdateReminder = () => {
  const queryClient = useQueryClient();

  return useMutation<Reminder, Error, { id: number; data: UpdateReminderData }>({
    mutationFn: ({ id, data }) => updateReminder(id, data),
    onSuccess: (data, variables) => {
      // Update the reminder detail cache
      queryClient.setQueryData(remindersKeys.detail(variables.id), data);

      // Invalidate reminders list to refetch with updated reminder
      queryClient.invalidateQueries({ queryKey: remindersKeys.lists() });

      // Invalidate reminders for the specific post
      queryClient.invalidateQueries({ queryKey: remindersKeys.byPost(data.post.id) });

      // Invalidate post details (they may show reminder status)
      queryClient.invalidateQueries({ queryKey: postsKeys.details() });
    },
  });
};

/**
 * Delete a reminder
 */
export const useDeleteReminder = () => {
  const queryClient = useQueryClient();

  return useMutation<void, Error, number>({
    mutationFn: deleteReminder,
    onSuccess: (_, reminderId) => {
      // Remove from cache
      queryClient.removeQueries({ queryKey: remindersKeys.detail(reminderId) });

      // Invalidate lists to refetch without deleted reminder
      queryClient.invalidateQueries({ queryKey: remindersKeys.lists() });
      queryClient.invalidateQueries({ queryKey: remindersKeys.unreadCount() });

      // Invalidate all byPost queries (we don't know which post it was for)
      queryClient.invalidateQueries({ queryKey: [...remindersKeys.all, 'by-post'] });

      // Invalidate post details (they may show reminder status)
      queryClient.invalidateQueries({ queryKey: postsKeys.details() });
    },
  });
};

/**
 * Mark a reminder as read
 */
export const useMarkAsRead = () => {
  const queryClient = useQueryClient();

  return useMutation<
    Reminder,
    Error,
    number,
    { previousReminder: Reminder | undefined }
  >({
    mutationFn: markReminderAsRead,
    onMutate: async (reminderId) => {
      // Cancel any outgoing refetches
      await queryClient.cancelQueries({
        queryKey: remindersKeys.detail(reminderId),
      });

      // Snapshot the previous value
      const previousReminder = queryClient.getQueryData<Reminder>(
        remindersKeys.detail(reminderId)
      );

      // Optimistically update reminder detail
      if (previousReminder) {
        queryClient.setQueryData<Reminder>(remindersKeys.detail(reminderId), {
          ...previousReminder,
          is_read: true,
          read_at: new Date().toISOString(),
        });
      }

      // Optimistically update unread count
      const previousUnreadCount = queryClient.getQueryData<UnreadCountResponse>(
        remindersKeys.unreadCount()
      );
      if (previousUnreadCount && previousUnreadCount.unread_count > 0) {
        queryClient.setQueryData<UnreadCountResponse>(
          remindersKeys.unreadCount(),
          {
            unread_count: previousUnreadCount.unread_count - 1,
          }
        );
      }

      return { previousReminder };
    },
    onError: (_err, reminderId, context) => {
      // Rollback on error
      if (context?.previousReminder) {
        queryClient.setQueryData(
          remindersKeys.detail(reminderId),
          context.previousReminder
        );
      }
    },
    onSuccess: (data, reminderId) => {
      // Update the reminder detail cache with server response
      queryClient.setQueryData(remindersKeys.detail(reminderId), data);

      // Invalidate reminders list to refetch with updated read status
      queryClient.invalidateQueries({ queryKey: remindersKeys.lists() });

      // Invalidate unread count to get accurate count
      queryClient.invalidateQueries({ queryKey: remindersKeys.unreadCount() });
    },
  });
};

// =====================
// Utility Hooks
// =====================

/**
 * Hook to check if user has any reminders
 */
export const useHasReminders = () => {
  const { data, isLoading } = useReminders('all', 1, 0);
  return {
    hasReminders: (data?.count ?? 0) > 0,
    isLoading,
  };
};

/**
 * Hook to check if user has any unread reminders
 */
export const useHasUnreadReminders = () => {
  const { data, isLoading } = useUnreadCount();
  return {
    hasUnread: (data?.unread_count ?? 0) > 0,
    unreadCount: data?.unread_count ?? 0,
    isLoading,
  };
};

/**
 * Hook to format reminder date
 * Returns human-readable time until/since reminder
 */
export const useFormatReminderDate = (reminderDate: string): string => {
  const date = new Date(reminderDate);
  const now = new Date();
  const diffMs = date.getTime() - now.getTime();
  const isPast = diffMs < 0;
  const absDiffMs = Math.abs(diffMs);

  const diffMins = Math.floor(absDiffMs / 60000);
  const diffHours = Math.floor(absDiffMs / 3600000);
  const diffDays = Math.floor(absDiffMs / 86400000);

  if (diffMins < 1) return isPast ? 'just now' : 'in a moment';
  if (diffMins < 60)
    return isPast ? `${diffMins}m ago` : `in ${diffMins}m`;
  if (diffHours < 24)
    return isPast ? `${diffHours}h ago` : `in ${diffHours}h`;
  if (diffDays < 30)
    return isPast ? `${diffDays}d ago` : `in ${diffDays}d`;

  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
};
