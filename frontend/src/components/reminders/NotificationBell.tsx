import { useState } from 'react';
import { Bell } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { NotificationPanel } from './NotificationPanel';
import { useUnreadCount } from '@/hooks/useReminders';
import { cn } from '@/lib/utils';

interface NotificationBellProps {
  className?: string;
}

/**
 * NotificationBell - Bell icon with unread count badge
 * Opens NotificationPanel on click
 * Polls for unread count every 60 seconds
 */
export const NotificationBell = ({ className }: NotificationBellProps) => {
  const [open, setOpen] = useState(false);

  // Fetch unread count (polls every 60s)
  const { data: unreadData, isLoading } = useUnreadCount();
  const unreadCount = unreadData?.unread_count || 0;

  const tooltipText =
    unreadCount > 0
      ? `Notifications (${unreadCount} unread)`
      : 'Notifications';

  return (
    <TooltipProvider>
      <Tooltip>
        <Popover open={open} onOpenChange={setOpen}>
          <TooltipTrigger asChild>
            <PopoverTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                className={cn('relative', className)}
                aria-label={tooltipText}
              >
                <Bell className="h-5 w-5" />
                {unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 flex h-5 w-5 items-center justify-center rounded-full bg-primary text-[10px] font-bold text-primary-foreground">
                    {unreadCount > 9 ? '9+' : unreadCount}
                  </span>
                )}
                {/* Animated pulse for new notifications */}
                {unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 flex h-5 w-5 animate-ping rounded-full bg-primary opacity-75" />
                )}
              </Button>
            </PopoverTrigger>
          </TooltipTrigger>

          <TooltipContent>
            <p>{tooltipText}</p>
          </TooltipContent>

          <PopoverContent
            align="end"
            className="w-auto p-0"
            sideOffset={8}
          >
            <NotificationPanel onClose={() => setOpen(false)} />
          </PopoverContent>
        </Popover>
      </Tooltip>
    </TooltipProvider>
  );
};
