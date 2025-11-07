import { X } from 'lucide-react';
import { PostCard, PostCardSkeleton } from './PostCard';
import { Button } from '@/components/ui/button';
import { TagBadge } from '@/components/tags';
import { cn } from '@/lib/utils';
import type { SavedPost } from '@/lib/api';

interface PostsGridProps {
  /** Array of posts to display */
  posts: SavedPost[];
  /** Click handler for post card */
  onPostClick?: (post: SavedPost) => void;
  /** Edit notes handler */
  onEditNotes?: (post: SavedPost) => void;
  /** Delete handler */
  onDelete?: (post: SavedPost) => void;
  /** Add reminder handler */
  onAddReminder?: (post: SavedPost) => void;
  /** Tag click handler for filtering */
  onTagClick?: (tagId: number, tagName: string) => void;
  /** Currently filtered tag (for display) */
  filteredTag?: { id: number; name: string; color: string };
  /** Handler to clear tag filter */
  onClearTagFilter?: () => void;
  /** Loading state */
  isLoading?: boolean;
  /** Custom class name */
  className?: string;
}

/**
 * PostsGrid Component
 *
 * Responsive grid layout for post cards
 * - 1 column mobile (< 640px)
 * - 2 columns tablet (640px - 1024px)
 * - 3 columns desktop (≥ 1024px)
 * - 4 columns wide desktop (≥ 1536px)
 *
 * @example
 * ```tsx
 * <PostsGrid
 *   posts={posts}
 *   onPostClick={handlePostClick}
 *   onEditNotes={handleEditNotes}
 *   onDelete={handleDelete}
 *   isLoading={isLoading}
 * />
 * ```
 */
export const PostsGrid = ({
  posts,
  onPostClick,
  onEditNotes,
  onDelete,
  onAddReminder,
  onTagClick,
  filteredTag,
  onClearTagFilter,
  isLoading = false,
  className,
}: PostsGridProps) => {
  if (isLoading) {
    return <PostsGridSkeleton className={className} />;
  }

  if (posts.length === 0) {
    return (
      <div className="text-center py-12 text-muted-foreground">
        {filteredTag ? (
          <div className="space-y-3">
            <p>No posts with this tag</p>
            <Button
              variant="outline"
              size="sm"
              onClick={onClearTagFilter}
            >
              Clear Filter
            </Button>
          </div>
        ) : (
          'No posts to display'
        )}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Filter Header */}
      {filteredTag && (
        <div className="flex items-center gap-2 p-3 bg-muted rounded-lg">
          <span className="text-sm text-muted-foreground">
            Showing posts tagged:
          </span>
          <TagBadge
            name={filteredTag.name}
            color={filteredTag.color}
            size="md"
          />
          <Button
            variant="ghost"
            size="icon"
            className="h-6 w-6 ml-auto"
            onClick={onClearTagFilter}
          >
            <X className="h-4 w-4" />
          </Button>
        </div>
      )}

      {/* Posts Grid */}
      <div
        className={cn(
          'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4 gap-4',
          className
        )}
      >
        {posts.map((post) => (
          <PostCard
            key={post.id}
            post={post}
            onClick={onPostClick}
            onEditNotes={onEditNotes}
            onDelete={onDelete}
            onAddReminder={onAddReminder}
            onTagClick={onTagClick}
          />
        ))}
      </div>
    </div>
  );
};

/**
 * PostsGridSkeleton - Loading state for PostsGrid
 */
interface PostsGridSkeletonProps {
  count?: number;
  className?: string;
}

export const PostsGridSkeleton = ({
  count = 6,
  className,
}: PostsGridSkeletonProps) => {
  return (
    <div
      className={cn(
        'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4 gap-4',
        className
      )}
    >
      {Array.from({ length: count }).map((_, i) => (
        <PostCardSkeleton key={i} />
      ))}
    </div>
  );
};
