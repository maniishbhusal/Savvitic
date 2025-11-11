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
import { usePostReminders } from '@/hooks/useReminders';
import { TagBadge } from '@/components/tags';
import { ReminderBadge } from '@/components/reminders';
import type { SavedPost, SavedPostDetail } from '@/lib/api';

interface PostCardProps {
  /** Post data */
  post: SavedPost | SavedPostDetail;
  /** Click handler for post card */
  onClick?: (post: SavedPost | SavedPostDetail) => void;
  /** Edit notes handler */
  onEditNotes?: (post: SavedPost | SavedPostDetail) => void;
  /** Delete handler */
  onDelete?: (post: SavedPost | SavedPostDetail) => void;
  /** Add reminder handler */
  onAddReminder?: (post: SavedPost | SavedPostDetail) => void;
  /** Tag click handler for filtering */
  onTagClick?: (tagId: number, tagName: string) => void;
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
  onTagClick,
  className,
}: PostCardProps) => {
  const [isHovered, setIsHovered] = useState(false);
  const formattedDate = useFormatRedditDate(post.saved_at);
  const typeIcon = usePostTypeIcon(post.post_type);

  // Fetch reminders for this post
  const { data: reminders = [] } = usePostReminders(post.id);
  const hasReminder = reminders.length > 0;
  const upcomingReminder = reminders.find(r => !r.is_triggered);

  // Check if post has tags (only SavedPostDetail has tags)
  const postWithTags = post as SavedPostDetail;
  const hasTags = postWithTags.tags && postWithTags.tags.length > 0;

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

  const handleTagClick = (e: React.MouseEvent, tagId: number, tagName: string) => {
    e.stopPropagation();
    if (onTagClick) {
      onTagClick(tagId, tagName);
    }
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
          {/* Post type badge */}
          <Badge variant="secondary" className="text-xs">
            {typeIcon} {post.post_type}
          </Badge>

          {/* Engagement stats */}
          <div className="flex items-center gap-3">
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

        {/* Tags and Reminder display */}
        {(hasTags || upcomingReminder) && (
          <div className="mt-2 flex flex-wrap gap-1.5 items-center">
            {/* Tags */}
            {hasTags && (
              <>
                {postWithTags.tags.slice(0, 5).map((tag) => (
                  <button
                    key={tag.id}
                    onClick={(e) => handleTagClick(e, tag.id, tag.name)}
                    className="transition-transform hover:scale-105"
                  >
                    <TagBadge
                      name={tag.name}
                      color={tag.color}
                      size="sm"
                    />
                  </button>
                ))}
                {postWithTags.tags.length > 5 && (
                  <span className="text-xs text-muted-foreground self-center">
                    +{postWithTags.tags.length - 5} more
                  </span>
                )}
              </>
            )}

            {/* Reminder Badge */}
            {upcomingReminder && (
              <ReminderBadge
                reminderDate={upcomingReminder.reminder_date}
                onClick={() => onClick?.(post)}
              />
            )}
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
      <CardHeader className="pb-3">
        <div className="h-5 bg-muted rounded w-3/4 mb-2" />
        <div className="h-4 bg-muted rounded w-1/2" />
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="space-y-2">
          <div className="h-4 bg-muted rounded" />
          <div className="h-4 bg-muted rounded" />
          <div className="h-4 bg-muted rounded w-2/3" />
        </div>
        <div className="flex items-center justify-between">
          <div className="h-5 bg-muted rounded w-16" />
          <div className="flex items-center gap-3">
            <div className="h-4 bg-muted rounded w-12" />
            <div className="h-4 bg-muted rounded w-12" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
