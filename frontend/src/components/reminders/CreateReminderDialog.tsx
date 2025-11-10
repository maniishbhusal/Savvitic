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

interface CreateReminderDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  postId: number;
  postTitle: string;
  canCreateReminder?: boolean;
  currentReminderCount?: number;
  reminderLimit?: number;
}

/**
 * CreateReminderDialog - Dialog wrapper for ReminderForm
 * Used in PostDetail component to create reminders for posts
 */
export const CreateReminderDialog = ({
  open,
  onOpenChange,
  postId,
  postTitle,
  canCreateReminder = true,
  currentReminderCount = 0,
  reminderLimit = 1,
}: CreateReminderDialogProps) => {
  const createReminderMutation = useCreateReminder();

  const handleSubmit = async (reminderDate: string, message: string) => {
    await createReminderMutation.mutateAsync({
      post: postId,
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
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Set Reminder</DialogTitle>
          <DialogDescription className="line-clamp-2">
            Set a reminder for: {postTitle}
          </DialogDescription>
        </DialogHeader>

        <ReminderForm
          postId={postId}
          onSubmit={handleSubmit}
          canCreateReminder={canCreateReminder}
          currentReminderCount={currentReminderCount}
          reminderLimit={reminderLimit}
        />
      </DialogContent>
    </Dialog>
  );
};
