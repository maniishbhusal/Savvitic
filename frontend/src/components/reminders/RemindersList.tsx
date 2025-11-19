import { useState } from 'react';
import {
  Bell,
  Clock,
  Crown,
  Edit,
  ExternalLink,
  Loader2,
  MoreVertical,
  Trash2,
} from 'lucide-react';
import { format, isToday, isTomorrow, isThisWeek } from 'date-fns';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Skeleton } from '@/components/ui/skeleton';
import { useReminders, useDeleteReminder } from '@/hooks/useReminders';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import type { Reminder, ReminderFilter } from '@/lib/api';
import { cn } from '@/lib/utils';

interface RemindersListProps {
  filter?: ReminderFilter;
  onEditReminder?: (reminder: Reminder) => void;
  className?: string;
}

/**
 * RemindersList - Comprehensive list of reminders with grouping and actions
 * Displays reminders grouped by date with edit/delete actions
 */
export const RemindersList = ({
  filter = 'upcoming',
  onEditReminder,
  className,
}: RemindersListProps) => {
  const navigate = useNavigate();
  const [reminderToDelete, setReminderToDelete] = useState<number | null>(null);

  const { data: remindersData, isLoading } = useReminders(filter, 100, 0);
  const deleteReminderMutation = useDeleteReminder();

  const reminders = remindersData?.results || [];

  // Group reminders by date
  const groupedReminders = reminders.reduce(
    (groups, reminder) => {
      const date = new Date(reminder.reminder_date);
      let group: string;

      if (isToday(date)) {
        group = 'Today';
      } else if (isTomorrow(date)) {
        group = 'Tomorrow';
      } else if (isThisWeek(date)) {
        group = 'This Week';
      } else {
        group = format(date, 'MMMM yyyy');
      }

      if (!groups[group]) {
        groups[group] = [];
      }
      groups[group].push(reminder);

      return groups;
    },
    {} as Record<string, Reminder[]>
  );

  const handleDeleteReminder = async (id: number) => {
    try {
      await deleteReminderMutation.mutateAsync(id);
      toast.success('Reminder deleted');
      setReminderToDelete(null);
    } catch (error) {
      toast.error('Failed to delete reminder');
    }
  };

  const handleViewPost = (postId: number) => {
    navigate(`/dashboard/posts/${postId}`);
  };

  const getEmptyState = () => {
    const states = {
      upcoming: {
        title: 'No upcoming reminders',
        description: 'You haven\'t set any upcoming reminders yet. Set one from a post to get started!',
      },
      triggered: {
        title: 'No triggered reminders',
        description: 'Reminders that have been triggered will appear here.',
      },
      all: {
        title: 'No reminders yet',
        description: 'You haven\'t set any reminders yet. Visit a post and set a reminder to get notified later!',
      },
    };

    return states[filter];
  };

  if (isLoading) {
    return (
      <div className={cn('space-y-4', className)}>
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-32 w-full" />
      </div>
    );
  }

  return (
    <div className={cn('space-y-6', className)}>
      {reminders.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <div className="rounded-full bg-muted p-4 mb-4">
              <Bell className="h-8 w-8 text-muted-foreground" />
            </div>
            <h3 className="text-lg font-semibold mb-2">
              {getEmptyState().title}
            </h3>
            <p className="text-sm text-muted-foreground text-center max-w-md">
              {getEmptyState().description}
            </p>
          </CardContent>
        </Card>
      ) : (
        Object.entries(groupedReminders).map(([group, groupReminders]) => (
          <div key={group} className="space-y-3">
            <h3 className="text-sm font-semibold text-muted-foreground">
              {group}
            </h3>
            <div className="space-y-3">
              {groupReminders.map((reminder) => (
                <ReminderCard
                  key={reminder.id}
                  reminder={reminder}
                  onEdit={onEditReminder}
                  onDelete={(id) => setReminderToDelete(id)}
                  onViewPost={handleViewPost}
                />
              ))}
            </div>
          </div>
        ))
      )}

      {/* Delete Confirmation Dialog */}
      <AlertDialog
        open={reminderToDelete !== null}
        onOpenChange={(open) => !open && setReminderToDelete(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Reminder?</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently delete this reminder. You won't receive any
              notifications for it.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => reminderToDelete && handleDeleteReminder(reminderToDelete)}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {deleteReminderMutation.isPending && (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              )}
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

interface ReminderCardProps {
  reminder: Reminder;
  onEdit?: (reminder: Reminder) => void;
  onDelete: (id: number) => void;
  onViewPost: (postId: number) => void;
}

const ReminderCard = ({
  reminder,
  onEdit,
  onDelete,
  onViewPost,
}: ReminderCardProps) => {
  const formattedDate = format(
    new Date(reminder.reminder_date),
    "MMM d, yyyy 'at' h:mm a"
  );

  const isPast = new Date(reminder.reminder_date) < new Date();

  return (
    <Card
      className={cn(
        'transition-all hover:shadow-md',
        reminder.is_triggered && 'border-primary/50',
        !reminder.is_active && 'opacity-60 border-muted bg-muted/30'
      )}
    >
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1 min-w-0 space-y-1">
            <div className="flex items-center gap-2">
              <CardTitle className="text-base line-clamp-2">
                {reminder.post.title}
              </CardTitle>
              {!reminder.is_active && (
                <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-400 flex-shrink-0">
                  Inactive
                </span>
              )}
            </div>
            <CardDescription className="text-xs">
              r/{reminder.post.subreddit}
            </CardDescription>
          </div>

          {/* Post Thumbnail */}
          {reminder.post.thumbnail && (
            <img
              src={reminder.post.thumbnail}
              alt={reminder.post.title}
              className="h-12 w-12 rounded object-cover flex-shrink-0"
              onError={(e) => {
                e.currentTarget.style.display = 'none';
              }}
            />
          )}
        </div>
      </CardHeader>

      <CardContent className="space-y-3">
        {/* Reminder Date/Time */}
        <div className="flex items-center gap-2 text-sm">
          <Clock
            className={cn(
              'h-4 w-4',
              reminder.is_triggered
                ? 'text-primary'
                : isPast
                  ? 'text-muted-foreground'
                  : 'text-foreground'
            )}
          />
          <span
            className={cn(
              reminder.is_triggered && 'font-semibold text-primary',
              isPast && 'text-muted-foreground'
            )}
          >
            {formattedDate}
          </span>
          {reminder.is_triggered && (
            <span className="text-xs text-primary">(Triggered)</span>
          )}
        </div>

        {/* Custom Message */}
        {reminder.message && (
          <p className="text-sm text-muted-foreground italic line-clamp-3">
            "{reminder.message}"
          </p>
        )}

        {/* Inactive Reminder Warning */}
        {!reminder.is_active && (
          <div className="flex items-start gap-2 p-3 bg-amber-50 dark:bg-amber-900/10 border border-amber-200 dark:border-amber-800/30 rounded-md">
            <Crown className="h-4 w-4 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
            <div className="flex-1 min-w-0">
              <p className="text-xs text-amber-800 dark:text-amber-200">
                This reminder is inactive due to FREE tier limits. Upgrade to Premium to activate it, or delete it to create a new one.
              </p>
            </div>
          </div>
        )}

        {/* Actions */}
        <div className="flex items-center gap-2 pt-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => onViewPost(reminder.post.id)}
          >
            <ExternalLink className="h-3 w-3 mr-1" />
            View Post
          </Button>

          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm">
                <MoreVertical className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              {onEdit && !reminder.is_triggered && reminder.is_active && (
                <DropdownMenuItem onClick={() => onEdit(reminder)}>
                  <Edit className="h-4 w-4 mr-2" />
                  Edit
                </DropdownMenuItem>
              )}
              {!reminder.is_active && (
                <DropdownMenuItem disabled className="text-muted-foreground">
                  <Edit className="h-4 w-4 mr-2" />
                  Edit (Inactive)
                </DropdownMenuItem>
              )}
              <DropdownMenuItem
                onClick={() => onDelete(reminder.id)}
                className="text-destructive focus:text-destructive"
              >
                <Trash2 className="h-4 w-4 mr-2" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardContent>
    </Card>
  );
};
