import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  MoreHorizontal,
  ExternalLink,
  Edit,
  Trash2,
  Calendar,
  ArrowBigUp,
  MessageSquare,
} from 'lucide-react';
import { useFormatRedditDate, usePostTypeIcon } from '@/hooks/usePosts';
import type { SavedPost } from '@/lib/api';

interface PostsListProps {
  /** Array of posts to display */
  posts: SavedPost[];
  /** Click handler for post row */
  onClick?: (post: SavedPost) => void;
  /** Edit notes handler */
  onEditNotes?: (post: SavedPost) => void;
  /** Delete handler */
  onDelete?: (post: SavedPost) => void;
  /** Add reminder handler */
  onAddReminder?: (post: SavedPost) => void;
}

/**
 * PostsList Component
 *
 * Compact table view for posts
 * - Shows: Title, Subreddit, Type, Score, Comments, Date
 * - Row click opens detail modal
 * - Actions menu per row
 *
 * @example
 * ```tsx
 * <PostsList
 *   posts={posts}
 *   onClick={handlePostClick}
 *   onEditNotes={handleEditNotes}
 *   onDelete={handleDelete}
 * />
 * ```
 */
export const PostsList = ({
  posts,
  onClick,
  onEditNotes,
  onDelete,
  onAddReminder,
}: PostsListProps) => {
  const handleRowClick = (post: SavedPost) => {
    if (onClick) {
      onClick(post);
    }
  };

  const handleEditNotes = (e: React.MouseEvent, post: SavedPost) => {
    e.stopPropagation();
    if (onEditNotes) {
      onEditNotes(post);
    }
  };

  const handleDelete = (e: React.MouseEvent, post: SavedPost) => {
    e.stopPropagation();
    if (onDelete) {
      onDelete(post);
    }
  };

  const handleAddReminder = (e: React.MouseEvent, post: SavedPost) => {
    e.stopPropagation();
    if (onAddReminder) {
      onAddReminder(post);
    }
  };

  const handleOpenInReddit = (e: React.MouseEvent, post: SavedPost) => {
    e.stopPropagation();
    window.open(post.url, '_blank', 'noopener,noreferrer');
  };

  if (posts.length === 0) {
    return (
      <div className="text-center py-12 text-muted-foreground">
        No posts to display
      </div>
    );
  }

  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-[40%]">Title</TableHead>
            <TableHead className="w-[15%]">Subreddit</TableHead>
            <TableHead className="w-[10%]">Type</TableHead>
            <TableHead className="w-[10%] text-center">Score</TableHead>
            <TableHead className="w-[10%] text-center">Comments</TableHead>
            <TableHead className="w-[10%]">Saved</TableHead>
            <TableHead className="w-[5%]"></TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {posts.map((post) => (
            <PostsListRow
              key={post.id}
              post={post}
              onClick={() => handleRowClick(post)}
              onEditNotes={(e) => handleEditNotes(e, post)}
              onDelete={(e) => handleDelete(e, post)}
              onAddReminder={(e) => handleAddReminder(e, post)}
              onOpenInReddit={(e) => handleOpenInReddit(e, post)}
            />
          ))}
        </TableBody>
      </Table>
    </div>
  );
};

/**
 * PostsListRow - Single row component
 */
interface PostsListRowProps {
  post: SavedPost;
  onClick: () => void;
  onEditNotes: (e: React.MouseEvent) => void;
  onDelete: (e: React.MouseEvent) => void;
  onAddReminder: (e: React.MouseEvent) => void;
  onOpenInReddit: (e: React.MouseEvent) => void;
}

const PostsListRow = ({
  post,
  onClick,
  onEditNotes,
  onDelete,
  onAddReminder,
  onOpenInReddit,
}: PostsListRowProps) => {
  const formattedDate = useFormatRedditDate(post.saved_at);
  const typeIcon = usePostTypeIcon(post.post_type);

  return (
    <TableRow
      className="cursor-pointer hover:bg-muted/50"
      onClick={onClick}
    >
      <TableCell className="font-medium">
        <div className="flex flex-col gap-1">
          <span className="line-clamp-1">{post.title}</span>
          {post.notes && (
            <span className="text-xs text-muted-foreground line-clamp-1">
              Note: {post.notes}
            </span>
          )}
        </div>
      </TableCell>
      <TableCell>
        <Badge variant="outline" className="text-xs">
          r/{post.subreddit}
        </Badge>
      </TableCell>
      <TableCell>
        <Badge variant="secondary" className="text-xs">
          {typeIcon} {post.post_type}
        </Badge>
      </TableCell>
      <TableCell className="text-center">
        <div className="flex items-center justify-center gap-1">
          <ArrowBigUp className="h-3.5 w-3.5 text-muted-foreground" />
          <span className="text-sm">{post.score.toLocaleString()}</span>
        </div>
      </TableCell>
      <TableCell className="text-center">
        <div className="flex items-center justify-center gap-1">
          <MessageSquare className="h-3.5 w-3.5 text-muted-foreground" />
          <span className="text-sm">{post.num_comments.toLocaleString()}</span>
        </div>
      </TableCell>
      <TableCell className="text-sm text-muted-foreground">
        {formattedDate}
      </TableCell>
      <TableCell>
        <DropdownMenu>
          <DropdownMenuTrigger asChild onClick={(e) => e.stopPropagation()}>
            <Button variant="ghost" size="icon" className="h-8 w-8">
              <MoreHorizontal className="h-4 w-4" />
              <span className="sr-only">Actions</span>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem onClick={onOpenInReddit}>
              <ExternalLink className="mr-2 h-4 w-4" />
              Open in Reddit
            </DropdownMenuItem>
            <DropdownMenuItem onClick={onEditNotes}>
              <Edit className="mr-2 h-4 w-4" />
              Edit Notes
            </DropdownMenuItem>
            <DropdownMenuItem onClick={onAddReminder} disabled>
              <Calendar className="mr-2 h-4 w-4" />
              Add Reminder
            </DropdownMenuItem>
            <DropdownMenuItem
              onClick={onDelete}
              className="text-destructive focus:text-destructive"
            >
              <Trash2 className="mr-2 h-4 w-4" />
              Delete
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </TableCell>
    </TableRow>
  );
};

/**
 * PostsListSkeleton - Loading state for PostsList
 */
export const PostsListSkeleton = () => {
  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-[40%]">Title</TableHead>
            <TableHead className="w-[15%]">Subreddit</TableHead>
            <TableHead className="w-[10%]">Type</TableHead>
            <TableHead className="w-[10%]">Score</TableHead>
            <TableHead className="w-[10%]">Comments</TableHead>
            <TableHead className="w-[10%]">Saved</TableHead>
            <TableHead className="w-[5%]"></TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {Array.from({ length: 5 }).map((_, i) => (
            <TableRow key={i} className="animate-pulse">
              <TableCell>
                <div className="h-4 bg-muted rounded w-3/4" />
              </TableCell>
              <TableCell>
                <div className="h-4 bg-muted rounded w-20" />
              </TableCell>
              <TableCell>
                <div className="h-4 bg-muted rounded w-16" />
              </TableCell>
              <TableCell>
                <div className="h-4 bg-muted rounded w-12 mx-auto" />
              </TableCell>
              <TableCell>
                <div className="h-4 bg-muted rounded w-12 mx-auto" />
              </TableCell>
              <TableCell>
                <div className="h-4 bg-muted rounded w-16" />
              </TableCell>
              <TableCell>
                <div className="h-8 w-8 bg-muted rounded" />
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
};
