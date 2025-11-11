import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { ReminderForm } from './ReminderForm';
import { useCreateReminder } from '@/hooks/useReminders';
import { toast } from 'sonner';
import { format } from 'date-fns';
import type { SavedPost } from '@/lib/api';

interface CreateReminderDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  /** Post object (preferred) */
  post?: SavedPost;
  /** Legacy: Post ID (use post object instead) */
  postId?: number;
  /** Legacy: Post title (use post object instead) */
  postTitle?: string;
  canCreateReminder?: boolean;
  currentReminderCount?: number;
  reminderLimit?: number;
  /** Callback after successful reminder creation */
  onSuccess?: () => void;
}

/**
 * CreateReminderDialog - Dialog wrapper for ReminderForm
 * Used in PostDetail component to create reminders for posts
 */
export const CreateReminderDialog = ({
  open,
  onOpenChange,
  post,
  postId: legacyPostId,
  postTitle: legacyPostTitle,
  canCreateReminder = true,
  currentReminderCount = 0,
  reminderLimit = 1,
  onSuccess,
}: CreateReminderDialogProps) => {
  const createReminderMutation = useCreateReminder();

  // Support both post object and legacy postId/postTitle
  const actualPostId = post?.id || legacyPostId;
  const actualPostTitle = post?.title || legacyPostTitle || 'this post';

  const handleSubmit = async (reminderDate: string, message: string) => {
    if (!actualPostId) {
      toast.error('Post ID is required');
      return;
    }

    await createReminderMutation.mutateAsync({
      post: actualPostId,
      reminder_date: reminderDate,
      message,
    });

    // Format date for success message
    const formattedDate = format(
      new Date(reminderDate),
      "MMM d, yyyy 'at' h:mm a"
    );

    toast.success('Reminder set!', {
      description: `You'll be notified on ${formattedDate}`,
    });

    onOpenChange(false);

    // Call onSuccess callback if provided
    if (onSuccess) {
      onSuccess();
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Set Reminder</DialogTitle>
          <DialogDescription className="line-clamp-2">
            Set a reminder for: {actualPostTitle}
          </DialogDescription>
        </DialogHeader>

        <ReminderForm
          postId={actualPostId || 0}
          onSubmit={handleSubmit}
          canCreateReminder={canCreateReminder}
          currentReminderCount={currentReminderCount}
          reminderLimit={reminderLimit}
        />
      </DialogContent>
    </Dialog>
  );
};
