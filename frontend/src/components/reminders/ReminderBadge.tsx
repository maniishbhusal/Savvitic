import { Bell } from 'lucide-react';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { useFormatReminderDate } from '@/hooks/useReminders';
import { cn } from '@/lib/utils';

interface ReminderBadgeProps {
  reminderDate: string;
  onClick?: () => void;
  className?: string;
}

/**
 * ReminderBadge - Small bell icon badge showing reminder exists for a post
 * Displays on PostCard with formatted date tooltip
 */
export const ReminderBadge = ({
  reminderDate,
  onClick,
  className,
}: ReminderBadgeProps) => {
  const formattedDate = useFormatReminderDate(reminderDate);

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <button
            type="button"
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              onClick?.();
            }}
            className={cn(
              'inline-flex items-center gap-1 rounded-full bg-muted px-2 py-1 text-xs font-medium text-muted-foreground transition-colors hover:bg-muted/80',
              className
            )}
            aria-label={`Reminder set for ${formattedDate}`}
          >
            <Bell className="h-3 w-3" />
            <span>{formattedDate}</span>
          </button>
        </TooltipTrigger>
        <TooltipContent>
          <p>Reminder: {formattedDate}</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
};
