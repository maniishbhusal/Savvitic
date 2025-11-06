import { PostCard, PostCardSkeleton } from './PostCard';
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
  isLoading = false,
  className,
}: PostsGridProps) => {
  if (isLoading) {
    return <PostsGridSkeleton className={className} />;
  }

  if (posts.length === 0) {
    return (
      <div className="text-center py-12 text-muted-foreground">
        No posts to display
      </div>
    );
  }

  return (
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
        />
      ))}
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
