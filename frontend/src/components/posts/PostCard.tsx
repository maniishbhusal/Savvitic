import { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  MoreVertical,
  ExternalLink,
  Edit,
  Trash2,
  Calendar,
  ArrowBigUp,
  MessageSquare,
  FileText,
  Link as LinkIcon,
  Image as ImageIcon,
  Video,
  Images,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { useFormatRedditDate, usePostTypeIcon } from '@/hooks/usePosts';
import type { SavedPost } from '@/lib/api';

interface PostCardProps {
  /** Post data */
  post: SavedPost;
  /** Click handler for post card */
  onClick?: (post: SavedPost) => void;
  /** Edit notes handler */
  onEditNotes?: (post: SavedPost) => void;
  /** Delete handler */
  onDelete?: (post: SavedPost) => void;
  /** Add reminder handler */
  onAddReminder?: (post: SavedPost) => void;
  /** Custom class name */
  className?: string;
}

/**
 * PostCard Component
 *
 * Card-style display for a single saved post
 * - Shows thumbnail (if available)
 * - Title, excerpt, metadata
 * - Hover actions menu
 * - Click to open detail modal
 *
 * @example
 * ```tsx
 * <PostCard
 *   post={post}
 *   onClick={handlePostClick}
 *   onEditNotes={handleEditNotes}
 *   onDelete={handleDelete}
 * />
 * ```
 */
export const PostCard = ({
  post,
  onClick,
  onEditNotes,
  onDelete,
  onAddReminder,
  className,
}: PostCardProps) => {
  const [isHovered, setIsHovered] = useState(false);
  const formattedDate = useFormatRedditDate(post.saved_at);
  const typeIcon = usePostTypeIcon(post.post_type);

  // Truncate content to 150 characters and strip markdown
  const excerpt = post.content && post.content.trim()
    ? (() => {
        // Strip markdown formatting for excerpt display
        const stripped = post.content
          .replace(/#{1,6}\s+/g, '') // Remove headers
          .replace(/\*\*(.+?)\*\*/g, '$1') // Remove bold
          .replace(/\*(.+?)\*/g, '$1') // Remove italic
          .replace(/\[(.+?)\]\(.+?\)/g, '$1') // Remove links, keep text
          .replace(/`(.+?)`/g, '$1') // Remove inline code
          .replace(/^\s*[-*+]\s+/gm, '') // Remove list markers
          .replace(/^\s*\d+\.\s+/gm, '') // Remove ordered list markers
          .trim();

        return stripped.length > 150
          ? stripped.substring(0, 150) + '...'
          : stripped;
      })()
    : null;

  const handleCardClick = () => {
    if (onClick) {
      onClick(post);
    }
  };

  const handleEditNotes = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (onEditNotes) {
      onEditNotes(post);
    }
  };

  const handleDelete = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (onDelete) {
      onDelete(post);
    }
  };

  const handleAddReminder = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (onAddReminder) {
      onAddReminder(post);
    }
  };

  const handleOpenInReddit = (e: React.MouseEvent) => {
    e.stopPropagation();
    window.open(post.url, '_blank', 'noopener,noreferrer');
  };

  return (
    <Card
      className={cn(
        'group cursor-pointer transition-all hover:shadow-lg relative',
        className
      )}
      onClick={handleCardClick}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* Thumbnail (if available) */}
      {post.thumbnail && (
        <div className="relative h-40 w-full overflow-hidden rounded-t-lg bg-muted">
          <img
            src={post.thumbnail}
            alt={post.title}
            className="w-full h-full object-cover"
            loading="lazy"
            onError={(e) => {
              // Hide image on error
              e.currentTarget.style.display = 'none';
            }}
          />
          {/* Post type badge on thumbnail */}
          <Badge
            variant="secondary"
            className="absolute top-2 left-2 bg-background/80 backdrop-blur-sm"
          >
            {typeIcon} {post.post_type}
          </Badge>
        </div>
      )}

      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1 min-w-0">
            <CardTitle className="text-base line-clamp-2 mb-2">
              {post.title}
            </CardTitle>
            <CardDescription className="flex items-center gap-2 flex-wrap text-xs">
              <span className="font-medium">r/{post.subreddit}</span>
              <span>•</span>
              <span>u/{post.author}</span>
              <span>•</span>
              <span>{formattedDate}</span>
            </CardDescription>
          </div>

          {/* Actions Menu */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild onClick={(e) => e.stopPropagation()}>
              <Button
                variant="ghost"
                size="icon"
                className={cn(
                  'h-8 w-8 opacity-0 transition-opacity',
                  isHovered && 'opacity-100'
                )}
              >
                <MoreVertical className="h-4 w-4" />
                <span className="sr-only">More actions</span>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={handleOpenInReddit}>
                <ExternalLink className="mr-2 h-4 w-4" />
                Open in Reddit
              </DropdownMenuItem>
              <DropdownMenuItem onClick={handleEditNotes}>
                <Edit className="mr-2 h-4 w-4" />
                Edit Notes
              </DropdownMenuItem>
              <DropdownMenuItem onClick={handleAddReminder} disabled>
                <Calendar className="mr-2 h-4 w-4" />
                Add Reminder
              </DropdownMenuItem>
              <DropdownMenuItem
                onClick={handleDelete}
                className="text-destructive focus:text-destructive"
              >
                <Trash2 className="mr-2 h-4 w-4" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardHeader>

      {/* Content excerpt */}
      {excerpt && (
        <CardContent className="pt-0">
          <p className="text-sm text-muted-foreground line-clamp-3">
            {excerpt}
          </p>
        </CardContent>
      )}

      {/* Footer */}
      <CardContent className="pt-0">
        <div className="flex items-center justify-between text-xs text-muted-foreground">
          {/* Post type (if no thumbnail) */}
          {!post.thumbnail && (
            <Badge variant="secondary" className="text-xs">
              {typeIcon} {post.post_type}
            </Badge>
          )}

          {/* Engagement stats */}
          <div className="flex items-center gap-3 ml-auto">
            <div className="flex items-center gap-1">
              <ArrowBigUp className="h-3.5 w-3.5" />
              <span>{post.score.toLocaleString()}</span>
            </div>
            <div className="flex items-center gap-1">
              <MessageSquare className="h-3.5 w-3.5" />
              <span>{post.num_comments.toLocaleString()}</span>
            </div>
          </div>
        </div>

        {/* Notes preview (if exists) */}
        {post.notes && (
          <div className="mt-2 p-2 bg-muted rounded text-xs">
            <span className="font-medium">Note: </span>
            <span className="line-clamp-1">{post.notes}</span>
          </div>
        )}
      </CardContent>
    </Card>
  );
};

/**
 * PostCardSkeleton - Loading state for PostCard
 */
export const PostCardSkeleton = () => {
  return (
    <Card className="animate-pulse">
      <div className="h-40 bg-muted rounded-t-lg" />
      <CardHeader>
        <div className="h-5 bg-muted rounded w-3/4 mb-2" />
        <div className="h-4 bg-muted rounded w-1/2" />
      </CardHeader>
      <CardContent>
        <div className="space-y-2">
          <div className="h-4 bg-muted rounded" />
          <div className="h-4 bg-muted rounded" />
          <div className="h-4 bg-muted rounded w-2/3" />
        </div>
      </CardContent>
    </Card>
  );
};
