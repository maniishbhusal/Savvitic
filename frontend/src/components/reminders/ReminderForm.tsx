import { useState, useEffect } from 'react';
import { Calendar as CalendarIcon, Loader2, Clock } from 'lucide-react';
import { format } from 'date-fns';
import { Button } from '@/components/ui/button';
import { Calendar } from '@/components/ui/calendar';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { cn } from '@/lib/utils';

interface ReminderFormProps {
  postId: number;
  onSubmit: (reminderDate: string, message: string) => Promise<void>;
  initialDate?: Date;
  initialMessage?: string;
  isEditing?: boolean;
  canCreateReminder?: boolean;
  currentReminderCount?: number;
  reminderLimit?: number;
  className?: string;
}

/**
 * ReminderForm - Form for creating/editing reminders with date/time picker and message
 * Validates future dates and enforces subscription limits
 */
export const ReminderForm = ({
  postId,
  onSubmit,
  initialDate,
  initialMessage = '',
  isEditing = false,
  canCreateReminder = true,
  currentReminderCount = 0,
  reminderLimit = 1,
  className,
}: ReminderFormProps) => {
  const [date, setDate] = useState<Date | undefined>(initialDate);
  const [time, setTime] = useState<string>(() => {
    if (initialDate) {
      return format(initialDate, 'HH:mm');
    }
    // Default to next hour
    const nextHour = new Date();
    nextHour.setHours(nextHour.getHours() + 1, 0, 0, 0);
    return format(nextHour, 'HH:mm');
  });
  const [message, setMessage] = useState(initialMessage);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Generate time options (every 30 minutes)
  const timeOptions = Array.from({ length: 48 }, (_, i) => {
    const hour = Math.floor(i / 2);
    const minute = i % 2 === 0 ? '00' : '30';
    const displayHour = hour === 0 ? 12 : hour > 12 ? hour - 12 : hour;
    const period = hour < 12 ? 'AM' : 'PM';
    const value = `${hour.toString().padStart(2, '0')}:${minute}`;
    const label = `${displayHour}:${minute} ${period}`;
    return { value, label };
  });

  // Combine date and time into ISO string
  const getCombinedDateTime = (): string | null => {
    if (!date) return null;

    const [hours, minutes] = time.split(':').map(Number);
    const combined = new Date(date);
    combined.setHours(hours, minutes, 0, 0);

    return combined.toISOString();
  };

  // Validate that datetime is in the future
  const isDateTimeValid = (): boolean => {
    const combined = getCombinedDateTime();
    if (!combined) return false;

    const reminderTime = new Date(combined);
    const now = new Date();

    return reminderTime > now;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Validation
    if (!date) {
      setError('Please select a date');
      return;
    }

    if (!isDateTimeValid()) {
      setError('Reminder date and time must be in the future');
      return;
    }

    if (!canCreateReminder && !isEditing) {
      setError(
        `You've reached your reminder limit (${reminderLimit}). Upgrade to Premium for unlimited reminders.`
      );
      return;
    }

    if (message.length > 500) {
      setError('Message cannot exceed 500 characters');
      return;
    }

    const combinedDateTime = getCombinedDateTime();
    if (!combinedDateTime) {
      setError('Invalid date/time selected');
      return;
    }

    setIsSubmitting(true);

    try {
      await onSubmit(combinedDateTime, message.trim());
    } catch (err) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError('Failed to set reminder. Please try again.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  // Update error message when date/time changes
  useEffect(() => {
    if (date && !isDateTimeValid() && error === null) {
      setError('Reminder date and time must be in the future');
    } else if (date && isDateTimeValid() && error) {
      setError(null);
    }
  }, [date, time]);

  const limitReached = !canCreateReminder && !isEditing;
  const reminderDateTime = getCombinedDateTime();
  const formattedDateTime = reminderDateTime
    ? format(new Date(reminderDateTime), "MMM d, yyyy 'at' h:mm a")
    : null;

  return (
    <form onSubmit={handleSubmit} className={cn('space-y-4', className)}>
      {/* Limit Warning for FREE Users */}
      {limitReached && (
        <Alert variant="destructive">
          <AlertDescription>
            You've reached your reminder limit ({currentReminderCount}/
            {reminderLimit}). Upgrade to Premium for unlimited reminders.
          </AlertDescription>
        </Alert>
      )}

      {/* Date Picker */}
      <div className="space-y-2">
        <Label htmlFor="reminder-date">Date</Label>
        <Popover>
          <PopoverTrigger asChild>
            <Button
              id="reminder-date"
              variant="outline"
              className={cn(
                'w-full justify-start text-left font-normal',
                !date && 'text-muted-foreground'
              )}
              disabled={isSubmitting || limitReached}
            >
              <CalendarIcon className="mr-2 h-4 w-4" />
              {date ? format(date, 'PPP') : 'Pick a date'}
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-auto p-0" align="start">
            <Calendar
              mode="single"
              selected={date}
              onSelect={setDate}
              disabled={(date) => {
                const today = new Date();
                today.setHours(0, 0, 0, 0);
                return date < today;
              }}
              initialFocus
            />
          </PopoverContent>
        </Popover>
      </div>

      {/* Time Picker */}
      <div className="space-y-2">
        <Label htmlFor="reminder-time">Time</Label>
        <Select
          value={time}
          onValueChange={setTime}
          disabled={isSubmitting || limitReached}
        >
          <SelectTrigger id="reminder-time" className="w-full">
            <Clock className="mr-2 h-4 w-4" />
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {timeOptions.map((option) => (
              <SelectItem key={option.value} value={option.value}>
                {option.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Preview Selected DateTime */}
      {date && isDateTimeValid() && formattedDateTime && (
        <div className="rounded-md bg-muted p-3 text-sm">
          <span className="text-muted-foreground">Reminder will trigger on: </span>
          <span className="font-medium">{formattedDateTime}</span>
        </div>
      )}

      {/* Message (Optional) */}
      <div className="space-y-2">
        <Label htmlFor="reminder-message">
          Message <span className="text-muted-foreground">(optional)</span>
        </Label>
        <Textarea
          id="reminder-message"
          placeholder="Add a note about why you saved this..."
          value={message}
          onChange={(e) => {
            setMessage(e.target.value);
            setError(null);
          }}
          maxLength={500}
          disabled={isSubmitting || limitReached}
          rows={3}
        />
        <p className="text-xs text-muted-foreground">
          {message.length}/500 characters
        </p>
      </div>

      {/* Error Message */}
      {error && (
        <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {/* Submit Button */}
      <Button
        type="submit"
        className="w-full"
        disabled={isSubmitting || limitReached || !date || !isDateTimeValid()}
      >
        {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
        {isEditing ? 'Update Reminder' : 'Set Reminder'}
      </Button>
    </form>
  );
};
