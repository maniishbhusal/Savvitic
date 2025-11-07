import { X } from 'lucide-react';
import { cn } from '@/lib/utils';

interface TagBadgeProps {
  name: string;
  color: string;
  onRemove?: () => void;
  className?: string;
  size?: 'sm' | 'md' | 'lg';
}

/**
 * TagBadge - Displays a tag as a colored pill with optional close icon
 * Used in post cards, post details, and tag pickers
 */
export const TagBadge = ({
  name,
  color,
  onRemove,
  className,
  size = 'md',
}: TagBadgeProps) => {
  // Adjust text color based on background brightness
  const getTextColor = (hexColor: string): string => {
    // Remove # if present
    const hex = hexColor.replace('#', '');
    // Convert to RGB
    const r = parseInt(hex.substring(0, 2), 16);
    const g = parseInt(hex.substring(2, 4), 16);
    const b = parseInt(hex.substring(4, 6), 16);
    // Calculate brightness (perceived luminance)
    const brightness = (r * 299 + g * 587 + b * 114) / 1000;
    // Return white for dark backgrounds, black for light backgrounds
    return brightness > 128 ? '#000000' : '#FFFFFF';
  };

  const textColor = getTextColor(color);

  const sizeClasses = {
    sm: 'text-xs px-2 py-0.5',
    md: 'text-sm px-2.5 py-1',
    lg: 'text-base px-3 py-1.5',
  };

  const iconSizes = {
    sm: 12,
    md: 14,
    lg: 16,
  };

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full font-medium transition-all',
        sizeClasses[size],
        onRemove && 'pr-1.5',
        className
      )}
      style={{
        backgroundColor: color,
        color: textColor,
      }}
    >
      <span className="truncate">{name}</span>
      {onRemove && (
        <button
          type="button"
          onClick={(e) => {
            e.preventDefault();
            e.stopPropagation();
            onRemove();
          }}
          className="rounded-full hover:bg-black/10 dark:hover:bg-white/10 transition-colors p-0.5"
          aria-label={`Remove ${name} tag`}
        >
          <X size={iconSizes[size]} />
        </button>
      )}
    </span>
  );
};
