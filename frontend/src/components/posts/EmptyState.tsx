import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { BookMarked, Search, Tag, FileQuestion } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';

type EmptyStateType = 'no-posts' | 'no-results' | 'no-tags' | 'generic';

interface EmptyStateConfig {
  icon: LucideIcon;
  title: string;
  description: string;
  actionLabel?: string;
  actionHandler?: () => void;
}

interface EmptyStateProps {
  /** Type of empty state to show */
  type?: EmptyStateType;
  /** Custom icon (overrides type) */
  icon?: LucideIcon;
  /** Custom title (overrides type) */
  title?: string;
  /** Custom description (overrides type) */
  description?: string;
  /** Action button label */
  actionLabel?: string;
  /** Action button handler */
  onAction?: () => void;
  /** Additional helper text */
  helperText?: string;
}

/**
 * EmptyState Component
 *
 * Reusable empty state for various scenarios
 * - No posts imported
 * - No search results
 * - No tags created (future)
 * - Generic empty state
 *
 * @example
 * ```tsx
 * // Pre-configured empty state
 * <EmptyState type="no-posts" />
 *
 * // Custom empty state
 * <EmptyState
 *   icon={AlertCircle}
 *   title="No data available"
 *   description="Try refreshing the page"
 * />
 * ```
 */
export const EmptyState = ({
  type = 'generic',
  icon,
  title,
  description,
  actionLabel,
  onAction,
  helperText,
}: EmptyStateProps) => {
  // Pre-configured empty states
  const configs: Record<EmptyStateType, EmptyStateConfig> = {
    'no-posts': {
      icon: BookMarked,
      title: 'No posts yet',
      description: 'Import your Reddit saved posts to get started',
      actionLabel: 'Import Posts',
      actionHandler: undefined, // Will be handled by WelcomeModal
    },
    'no-results': {
      icon: Search,
      title: 'No results found',
      description: 'Try adjusting your search query or filters',
      actionLabel: 'Clear filters',
    },
    'no-tags': {
      icon: Tag,
      title: 'No tags yet',
      description: 'Create your first tag to organize your posts',
      actionLabel: 'Create Tag',
    },
    generic: {
      icon: FileQuestion,
      title: 'No data available',
      description: 'There is nothing to display at the moment',
    },
  };

  const config = configs[type];
  const Icon = icon || config.icon;
  const displayTitle = title || config.title;
  const displayDescription = description || config.description;
  const displayActionLabel = actionLabel || config.actionLabel;
  const displayActionHandler = onAction || config.actionHandler;

  return (
    <Card className="border-dashed">
      <CardHeader className="text-center pb-4">
        <div className="mx-auto w-12 h-12 rounded-full bg-muted flex items-center justify-center mb-4">
          <Icon className="w-6 h-6 text-muted-foreground" />
        </div>
        <CardTitle>{displayTitle}</CardTitle>
        <CardDescription>{displayDescription}</CardDescription>
      </CardHeader>
      {(displayActionLabel || helperText) && (
        <CardContent className="text-center">
          {helperText && (
            <p className="text-sm text-muted-foreground mb-4">{helperText}</p>
          )}
          {displayActionLabel && displayActionHandler && (
            <Button onClick={displayActionHandler} variant="outline">
              {displayActionLabel}
            </Button>
          )}
        </CardContent>
      )}
    </Card>
  );
};

/**
 * NoPostsEmptyState - Specialized empty state for no posts
 */
export const NoPostsEmptyState = () => (
  <EmptyState
    type="no-posts"
    helperText="The Welcome Modal will guide you through importing your first posts. If you closed it, refresh the page to see it again."
  />
);

/**
 * NoSearchResultsEmptyState - Specialized empty state for no search results
 */
interface NoSearchResultsEmptyStateProps {
  query: string;
  onClear: () => void;
}

export const NoSearchResultsEmptyState = ({
  query,
  onClear,
}: NoSearchResultsEmptyStateProps) => (
  <EmptyState
    type="no-results"
    description={`No results found for "${query}"`}
    actionLabel="Clear search"
    onAction={onClear}
  />
);
