import { useState } from 'react';
import { BellOff, CheckCheck, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import { NotificationItem } from './NotificationItem';
import { useReminders, useMarkAsRead } from '@/hooks/useReminders';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';

interface NotificationPanelProps {
  onClose?: () => void;
}

/**
 * NotificationPanel - Dropdown panel showing triggered reminders
 * Displays up to 10 most recent triggered reminders with mark as read functionality
 */
export const NotificationPanel = ({ onClose }: NotificationPanelProps) => {
  const navigate = useNavigate();
  const [markingAllAsRead, setMarkingAllAsRead] = useState(false);

  // Fetch triggered reminders (max 10)
  const { data: remindersData, isLoading } = useReminders('triggered', 10, 0);
  const markAsReadMutation = useMarkAsRead();

  const reminders = remindersData?.results || [];
  const unreadReminders = reminders.filter((r) => !r.is_read);

  const handleMarkAsRead = (id: number) => {
    markAsReadMutation.mutate(id, {
      onError: () => {
        toast.error('Failed to mark reminder as read');
      },
    });
  };

  const handleMarkAllAsRead = async () => {
    if (unreadReminders.length === 0) return;

    setMarkingAllAsRead(true);

    try {
      // Mark all unread reminders as read
      await Promise.all(
        unreadReminders.map((reminder) =>
          markAsReadMutation.mutateAsync(reminder.id)
        )
      );
      toast.success('All reminders marked as read');
    } catch (error) {
      toast.error('Failed to mark all reminders as read');
    } finally {
      setMarkingAllAsRead(false);
    }
  };

  const handleViewPost = (postId: number) => {
    navigate(`/dashboard/posts/${postId}`);
    onClose?.();
  };

  const handleViewAllReminders = () => {
    navigate('/dashboard/reminders');
    onClose?.();
  };

  return (
    <div className="w-[380px] max-w-[calc(100vw-2rem)]">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3">
        <h3 className="font-semibold text-base">Notifications</h3>
        {unreadReminders.length > 0 && (
          <Button
            variant="ghost"
            size="sm"
            onClick={handleMarkAllAsRead}
            disabled={markingAllAsRead}
            className="h-8 text-xs"
          >
            {markingAllAsRead ? (
              <>
                <Loader2 className="w-3 h-3 mr-1 animate-spin" />
                Marking...
              </>
            ) : (
              <>
                <CheckCheck className="w-3 h-3 mr-1" />
                Mark all as read
              </>
            )}
          </Button>
        )}
      </div>

      <Separator />

      {/* Content */}
      {isLoading ? (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />
        </div>
      ) : reminders.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
          <div className="w-12 h-12 rounded-full bg-muted flex items-center justify-center mb-3">
            <BellOff className="w-6 h-6 text-muted-foreground" />
          </div>
          <h4 className="font-medium text-sm mb-1">No notifications</h4>
          <p className="text-xs text-muted-foreground">
            You're all caught up! Your triggered reminders will appear here.
          </p>
        </div>
      ) : (
        <>
          <ScrollArea className="h-[400px]">
            <div className="divide-y">
              {reminders.map((reminder) => (
                <NotificationItem
                  key={reminder.id}
                  reminder={reminder}
                  onMarkAsRead={handleMarkAsRead}
                  onViewPost={handleViewPost}
                />
              ))}
            </div>
          </ScrollArea>

          {/* Footer */}
          <div className="border-t">
            <Button
              variant="ghost"
              className="w-full justify-center py-3 text-sm font-medium"
              onClick={handleViewAllReminders}
            >
              View all reminders
            </Button>
          </div>
        </>
      )}
    </div>
  );
};
