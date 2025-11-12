import { useState } from 'react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Search, Calendar, Loader2, AlertCircle } from 'lucide-react';
import { usePosts } from '@/hooks/usePosts';
import { CreateReminderDialog } from './CreateReminderDialog';
import type { SavedPost } from '@/lib/api';
import { cn } from '@/lib/utils';

interface CreateReminderFromListProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

/**
 * CreateReminderFromList - Dialog to select a post and create a reminder
 *
 * Two-step process:
 * 1. Select a post from the user's saved posts (with search)
 * 2. Create a reminder for the selected post
 */
export const CreateReminderFromList = ({
  open,
  onOpenChange,
}: CreateReminderFromListProps) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedPost, setSelectedPost] = useState<SavedPost | null>(null);
  const [reminderDialogOpen, setReminderDialogOpen] = useState(false);

  // Fetch posts with search filter
  const { data: postsData, isLoading } = usePosts({
    search: searchQuery || undefined,
  });

  const posts = postsData?.results || [];

  const handleSelectPost = (post: SavedPost) => {
    setSelectedPost(post);
    setReminderDialogOpen(true);
  };

  const handleReminderDialogClose = () => {
    setReminderDialogOpen(false);
    // Small delay before clearing selection to avoid UI flash
    setTimeout(() => setSelectedPost(null), 200);
  };

  const handleReminderCreated = () => {
    // Close both dialogs
    setReminderDialogOpen(false);
    onOpenChange(false);
    // Reset state
    setTimeout(() => {
      setSelectedPost(null);
      setSearchQuery('');
    }, 200);
  };

  const handleClose = () => {
    onOpenChange(false);
    // Reset state after close animation
    setTimeout(() => {
      setSearchQuery('');
      setSelectedPost(null);
    }, 200);
  };

  return (
    <>
      {/* Post Selection Dialog */}
      <Dialog open={open} onOpenChange={handleClose}>
        <DialogContent className="max-w-2xl max-h-[80vh]">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Calendar className="h-5 w-5" />
              Create Reminder
            </DialogTitle>
            <DialogDescription>
              Select a saved post to set a reminder for
            </DialogDescription>
          </DialogHeader>

          {/* Search Input */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search your saved posts..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-9"
            />
          </div>

          {/* Posts List */}
          <ScrollArea className="h-[400px] pr-4">
            {isLoading && (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                <span className="ml-3 text-muted-foreground">Loading posts...</span>
              </div>
            )}

            {!isLoading && posts.length === 0 && (
              <div className="flex flex-col items-center justify-center py-12 text-center">
                <AlertCircle className="h-12 w-12 text-muted-foreground mb-4" />
                <h3 className="text-lg font-semibold mb-2">No posts found</h3>
                <p className="text-sm text-muted-foreground">
                  {searchQuery
                    ? 'Try a different search term'
                    : 'You don\'t have any saved posts yet'}
                </p>
              </div>
            )}

            {!isLoading && posts.length > 0 && (
              <div className="space-y-2">
                {posts.map((post) => (
                  <button
                    key={post.id}
                    onClick={() => handleSelectPost(post)}
                    className={cn(
                      'w-full text-left p-4 rounded-lg border transition-all',
                      'hover:bg-muted hover:border-primary',
                      'focus:outline-none focus:ring-2 focus:ring-primary'
                    )}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex-1 min-w-0">
                        <h4 className="font-medium line-clamp-2 mb-1">
                          {post.title}
                        </h4>
                        <div className="flex items-center gap-2 text-xs text-muted-foreground">
                          <span>r/{post.subreddit}</span>
                          <span>•</span>
                          <span>u/{post.author}</span>
                        </div>
                      </div>
                      <Badge variant="secondary" className="text-xs shrink-0">
                        {post.post_type}
                      </Badge>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </ScrollArea>

          {/* Results Count */}
          {!isLoading && posts.length > 0 && (
            <p className="text-sm text-muted-foreground text-center">
              Showing {posts.length} {posts.length === 1 ? 'post' : 'posts'}
              {postsData && postsData.count > posts.length &&
                ` of ${postsData.count} total`
              }
            </p>
          )}
        </DialogContent>
      </Dialog>

      {/* Create Reminder Dialog (opens after post selection) */}
      {selectedPost && (
        <CreateReminderDialog
          post={selectedPost}
          open={reminderDialogOpen}
          onOpenChange={handleReminderDialogClose}
          onSuccess={handleReminderCreated}
        />
      )}
    </>
  );
};
