import { Clock, ExternalLink } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useFormatReminderDate } from '@/hooks/useReminders';
import { cn } from '@/lib/utils';
import type { Reminder } from '@/lib/api';

interface NotificationItemProps {
  reminder: Reminder;
  onMarkAsRead: (id: number) => void;
  onViewPost: (postId: number) => void;
  className?: string;
}

/**
 * NotificationItem - Individual notification item in the notification panel
 * Displays post thumbnail, title, reminder message, and time
 */
export const NotificationItem = ({
  reminder,
  onMarkAsRead,
  onViewPost,
  className,
}: NotificationItemProps) => {
  const formattedDate = useFormatReminderDate(reminder.reminder_date);
  const isUnread = !reminder.is_read;

  const handleClick = () => {
    if (isUnread) {
      onMarkAsRead(reminder.id);
    }
    onViewPost(reminder.post.id);
  };

  const handleMarkAsRead = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    onMarkAsRead(reminder.id);
  };

  return (
    <div
      className={cn(
        'flex gap-3 p-3 rounded-lg hover:bg-muted/50 transition-colors cursor-pointer',
        isUnread && 'bg-primary/5',
        className
      )}
      onClick={handleClick}
    >
      {/* Unread indicator */}
      {isUnread && (
        <div className="flex-shrink-0 pt-2">
          <div className="w-2 h-2 rounded-full bg-primary" />
        </div>
      )}

      {/* Post thumbnail */}
      <div className="flex-shrink-0">
        {reminder.post.thumbnail ? (
          <img
            src={reminder.post.thumbnail}
            alt={reminder.post.title}
            className="w-10 h-10 rounded object-cover"
            onError={(e) => {
              // Fallback if image fails to load
              e.currentTarget.style.display = 'none';
            }}
          />
        ) : (
          <div className="w-10 h-10 rounded bg-muted flex items-center justify-center">
            <Clock className="w-5 h-5 text-muted-foreground" />
          </div>
        )}
      </div>

      {/* Content */}
      <div className="flex-1 min-w-0 space-y-1">
        {/* Post title */}
        <h4
          className={cn(
            'text-sm line-clamp-2 leading-snug',
            isUnread ? 'font-semibold' : 'font-medium'
          )}
        >
          {reminder.post.title}
        </h4>

        {/* Subreddit */}
        <p className="text-xs text-muted-foreground">r/{reminder.post.subreddit}</p>

        {/* Reminder message (if exists) */}
        {reminder.message && (
          <p className="text-xs text-muted-foreground italic line-clamp-2">
            "{reminder.message}"
          </p>
        )}

        {/* Time */}
        <div className="flex items-center gap-1 text-xs text-muted-foreground">
          <Clock className="w-3 h-3" />
          <span>{formattedDate}</span>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2 pt-1">
          <Button
            variant="ghost"
            size="sm"
            className="h-7 text-xs"
            onClick={handleClick}
          >
            <ExternalLink className="w-3 h-3 mr-1" />
            View Post
          </Button>
          {isUnread && (
            <Button
              variant="ghost"
              size="sm"
              className="h-7 text-xs"
              onClick={handleMarkAsRead}
            >
              Mark as read
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};
