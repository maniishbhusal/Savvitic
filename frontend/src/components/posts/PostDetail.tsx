import { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Separator } from '@/components/ui/separator';
import {
  ExternalLink,
  ArrowBigUp,
  MessageSquare,
  Calendar,
  Trash2,
  Save,
  AlertCircle,
  Tags,
  Bell,
  Edit as EditIcon,
} from 'lucide-react';
import { useUpdatePostNotes, useDeletePost, useFormatRedditDate, usePost } from '@/hooks/usePosts';
import { useTags, useAddTagsToPost, useRemoveTagFromPost, useCreateTag } from '@/hooks/useTags';
import { usePostReminders, useDeleteReminder } from '@/hooks/useReminders';
import { TagPicker, TagBadge } from '@/components/tags';
import { CreateReminderDialog, ReminderBadge } from '@/components/reminders';
import { toast } from 'sonner';
import { format } from 'date-fns';
import type { SavedPost, Tag, Reminder } from '@/lib/api';

interface PostDetailProps {
  /** Post to display */
  post: SavedPost | null;
  /** Whether dialog is open */
  open: boolean;
  /** Close handler */
  onClose: () => void;
  /** Callback after successful delete */
  onDeleteSuccess?: () => void;
}

/**
 * PostDetail Component
 *
 * Modal for viewing and editing post details
 * - Shows full post content
 * - Edit notes inline
 * - Delete post
 * - Open in Reddit
 * - View all metadata
 *
 * @example
 * ```tsx
 * const [selectedPost, setSelectedPost] = useState<SavedPost | null>(null);
 *
 * <PostDetail
 *   post={selectedPost}
 *   open={!!selectedPost}
 *   onClose={() => setSelectedPost(null)}
 * />
 * ```
 */
export const PostDetail = ({
  post,
  open,
  onClose,
  onDeleteSuccess,
}: PostDetailProps) => {
  const [notes, setNotes] = useState(post?.notes || '');
  const [isEditingNotes, setIsEditingNotes] = useState(false);
  const [reminderDialogOpen, setReminderDialogOpen] = useState(false);
  const [editingReminder, setEditingReminder] = useState<Reminder | null>(null);

  const updateNotesMutation = useUpdatePostNotes();
  const deleteMutation = useDeletePost();

  // Fetch full post details (includes tags)
  const { data: postDetail } = usePost(post?.id || 0, !!post);

  // Tags hooks
  const { data: allTags = [] } = useTags();
  const addTagsMutation = useAddTagsToPost();
  const removeTagMutation = useRemoveTagFromPost();
  const createTagMutation = useCreateTag();

  // Reminders hooks
  const { data: reminders = [] } = usePostReminders(post?.id || 0, !!post);
  const deleteReminderMutation = useDeleteReminder();
  const hasReminder = reminders.length > 0;
  const upcomingReminder = reminders.find(r => !r.is_triggered);

  // Hooks must be called unconditionally
  const formattedDate = useFormatRedditDate(post?.saved_at || '');
  const formattedCreatedDate = useFormatRedditDate(post?.reddit_created_at || '');

  // Reset notes when post changes
  useEffect(() => {
    if (post) {
      setNotes(post.notes || '');
      setIsEditingNotes(false);
    }
  }, [post]);

  if (!post) return null;

  const handleSaveNotes = () => {
    updateNotesMutation.mutate(
      { postId: post.id, notes },
      {
        onSuccess: () => {
          toast.success('Notes saved successfully');
          setIsEditingNotes(false);
        },
        onError: (error) => {
          toast.error('Failed to save notes: ' + error.message);
        },
      }
    );
  };

  const handleDelete = () => {
    if (!confirm('Are you sure you want to delete this post? This action cannot be undone.')) {
      return;
    }

    deleteMutation.mutate(post.id, {
      onSuccess: () => {
        toast.success('Post deleted successfully');
        onClose();
        onDeleteSuccess?.();
      },
      onError: (error) => {
        toast.error('Failed to delete post: ' + error.message);
      },
    });
  };

  const handleOpenInReddit = () => {
    window.open(post.url, '_blank', 'noopener,noreferrer');
  };

  const handleTagsChange = (newTags: typeof allTags) => {
    if (!postDetail) return;

    // Find newly added tags
    const currentTagIds = postDetail.tags.map((t) => t.id);
    const newTagIds = newTags.map((t) => t.id);
    const addedTagIds = newTagIds.filter((id) => !currentTagIds.includes(id));

    if (addedTagIds.length > 0) {
      addTagsMutation.mutate(
        { postId: post.id, tagIds: addedTagIds },
        {
          onSuccess: () => {
            toast.success('Tags added successfully');
          },
          onError: (error) => {
            toast.error('Failed to add tags: ' + error.message);
          },
        }
      );
    }
  };

  const handleRemoveTag = (tagId: number) => {
    removeTagMutation.mutate(
      { postId: post.id, tagId },
      {
        onSuccess: () => {
          toast.success('Tag removed successfully');
        },
        onError: (error) => {
          toast.error('Failed to remove tag: ' + error.message);
        },
      }
    );
  };

  const handleCreateTag = async (name: string) => {
    return new Promise<Tag>((resolve, reject) => {
      createTagMutation.mutate(
        { name },
        {
          onSuccess: (newTag) => {
            toast.success('Tag created successfully');
            resolve(newTag);
          },
          onError: (error) => {
            toast.error('Failed to create tag: ' + error.message);
            reject(error);
          },
        }
      );
    });
  };

  const handleSetReminder = () => {
    setReminderDialogOpen(true);
    setEditingReminder(null);
  };

  const handleEditReminder = (reminder: Reminder) => {
    setEditingReminder(reminder);
    setReminderDialogOpen(true);
  };

  const handleDeleteReminder = (reminderId: number) => {
    if (!confirm('Are you sure you want to delete this reminder?')) {
      return;
    }

    deleteReminderMutation.mutate(reminderId, {
      onSuccess: () => {
        toast.success('Reminder deleted successfully');
      },
      onError: (error) => {
        toast.error('Failed to delete reminder: ' + error.message);
      },
    });
  };

  // Get current tags from postDetail
  const currentTags = postDetail?.tags || [];

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <div className="flex items-start gap-3">
            <div className="flex-1 min-w-0">
              <DialogTitle className="text-xl mb-2">{post.title}</DialogTitle>
              <div className="flex items-center gap-2 flex-wrap text-sm text-muted-foreground">
                <Badge variant="outline">r/{post.subreddit}</Badge>
                <span>by u/{post.author}</span>
                <span>•</span>
                <span>Posted {formattedCreatedDate}</span>
              </div>
            </div>
            <Badge variant="secondary">{post.post_type}</Badge>
          </div>
        </DialogHeader>

        <div className="space-y-4">
          {/* Thumbnail */}
          {post.thumbnail && (
            <div className="relative rounded-lg overflow-hidden bg-muted">
              <img
                src={post.thumbnail}
                alt={post.title}
                className="w-full max-h-96 object-contain"
                onError={(e) => {
                  e.currentTarget.style.display = 'none';
                }}
              />
            </div>
          )}

          {/* Content */}
          {post.content && (
            <div>
              <h4 className="text-sm font-medium mb-2">Content</h4>
              <div className="p-4 bg-muted rounded-lg prose prose-sm dark:prose-invert max-w-none">
                <ReactMarkdown
                  components={{
                    // Style headings
                    h1: ({ children }) => <h1 className="text-2xl font-bold mt-4 mb-2">{children}</h1>,
                    h2: ({ children }) => <h2 className="text-xl font-bold mt-3 mb-2">{children}</h2>,
                    h3: ({ children }) => <h3 className="text-lg font-semibold mt-2 mb-1">{children}</h3>,
                    // Style paragraphs
                    p: ({ children }) => <p className="mb-2 leading-relaxed">{children}</p>,
                    // Style lists
                    ul: ({ children }) => <ul className="list-disc list-inside mb-2 space-y-1">{children}</ul>,
                    ol: ({ children }) => <ol className="list-decimal list-inside mb-2 space-y-1">{children}</ol>,
                    // Style links
                    a: ({ children, href }) => (
                      <a
                        href={href}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-primary hover:underline"
                      >
                        {children}
                      </a>
                    ),
                    // Style code blocks
                    code: ({ children, className }) => {
                      const isInline = !className;
                      return isInline ? (
                        <code className="bg-muted-foreground/10 px-1.5 py-0.5 rounded text-xs font-mono">
                          {children}
                        </code>
                      ) : (
                        <code className="block bg-muted-foreground/10 p-2 rounded text-xs font-mono overflow-x-auto">
                          {children}
                        </code>
                      );
                    },
                    // Style blockquotes
                    blockquote: ({ children }) => (
                      <blockquote className="border-l-4 border-primary pl-4 italic my-2">
                        {children}
                      </blockquote>
                    ),
                  }}
                >
                  {post.content}
                </ReactMarkdown>
              </div>
            </div>
          )}

          {/* Stats */}
          <div className="flex items-center gap-4 text-sm">
            <div className="flex items-center gap-1.5">
              <ArrowBigUp className="h-4 w-4 text-muted-foreground" />
              <span className="font-medium">{post.score.toLocaleString()}</span>
              <span className="text-muted-foreground">points</span>
            </div>
            <div className="flex items-center gap-1.5">
              <MessageSquare className="h-4 w-4 text-muted-foreground" />
              <span className="font-medium">{post.num_comments.toLocaleString()}</span>
              <span className="text-muted-foreground">comments</span>
            </div>
            <div className="flex items-center gap-1.5 ml-auto">
              <Calendar className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Saved {formattedDate}</span>
            </div>
          </div>

          <Separator />

          {/* Notes */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <h4 className="text-sm font-medium">Your Notes</h4>
              {!isEditingNotes && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setIsEditingNotes(true)}
                >
                  Edit
                </Button>
              )}
            </div>

            {isEditingNotes ? (
              <div className="space-y-2">
                <Textarea
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Add notes about this post..."
                  rows={4}
                  maxLength={5000}
                />
                <div className="flex items-center justify-between">
                  <span className="text-xs text-muted-foreground">
                    {notes.length} / 5000 characters
                  </span>
                  <div className="flex gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        setNotes(post.notes || '');
                        setIsEditingNotes(false);
                      }}
                      disabled={updateNotesMutation.isPending}
                    >
                      Cancel
                    </Button>
                    <Button
                      size="sm"
                      onClick={handleSaveNotes}
                      disabled={updateNotesMutation.isPending}
                    >
                      {updateNotesMutation.isPending ? (
                        <>
                          <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent mr-2" />
                          Saving...
                        </>
                      ) : (
                        <>
                          <Save className="mr-2 h-4 w-4" />
                          Save Notes
                        </>
                      )}
                    </Button>
                  </div>
                </div>
              </div>
            ) : (
              <div className="p-3 bg-muted rounded-lg min-h-[60px]">
                {post.notes ? (
                  <p className="text-sm whitespace-pre-wrap">{post.notes}</p>
                ) : (
                  <p className="text-sm text-muted-foreground italic">
                    No notes yet. Click "Edit" to add some.
                  </p>
                )}
              </div>
            )}
          </div>

          <Separator />

          {/* Reminders */}
          <div>
            <div className="flex items-center gap-2 mb-3">
              <Bell className="h-4 w-4 text-muted-foreground" />
              <h4 className="text-sm font-medium">Reminders</h4>
            </div>

            {/* Display existing reminders */}
            {hasReminder ? (
              <div className="space-y-3">
                {reminders.map((reminder) => (
                  <div
                    key={reminder.id}
                    className="p-3 bg-muted rounded-lg flex items-start justify-between gap-3"
                  >
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <ReminderBadge reminderDate={reminder.reminder_date} />
                        {reminder.is_triggered && (
                          <Badge variant="secondary" className="text-xs">
                            Triggered
                          </Badge>
                        )}
                      </div>
                      {reminder.message && (
                        <p className="text-sm text-muted-foreground">
                          {reminder.message}
                        </p>
                      )}
                      <p className="text-xs text-muted-foreground mt-1">
                        Created {format(new Date(reminder.created_at), 'MMM d, yyyy')}
                      </p>
                    </div>
                    <div className="flex gap-1">
                      {!reminder.is_triggered && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleEditReminder(reminder)}
                        >
                          <EditIcon className="h-4 w-4" />
                        </Button>
                      )}
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleDeleteReminder(reminder.id)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                ))}

                {/* Add another reminder button */}
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleSetReminder}
                  className="w-full"
                >
                  <Bell className="mr-2 h-4 w-4" />
                  Add Another Reminder
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                <p className="text-sm text-muted-foreground italic">
                  No reminders set for this post.
                </p>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleSetReminder}
                >
                  <Bell className="mr-2 h-4 w-4" />
                  Set Reminder
                </Button>
              </div>
            )}
          </div>

          <Separator />

          {/* Tags */}
          <div>
            <div className="flex items-center gap-2 mb-3">
              <Tags className="h-4 w-4 text-muted-foreground" />
              <h4 className="text-sm font-medium">Tags</h4>
            </div>

            {/* Tag Picker */}
            <div className="space-y-3">
              <TagPicker
                availableTags={allTags}
                selectedTags={currentTags}
                onTagsChange={handleTagsChange}
                onCreateTag={handleCreateTag}
                placeholder="Add tags to organize this post..."
              />

              {/* Display current tags with remove option */}
              {currentTags.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {currentTags.map((tag) => (
                    <TagBadge
                      key={tag.id}
                      name={tag.name}
                      color={tag.color}
                      onRemove={() => handleRemoveTag(tag.id)}
                      size="md"
                    />
                  ))}
                </div>
              )}

              {currentTags.length === 0 && (
                <p className="text-sm text-muted-foreground italic">
                  No tags yet. Use the picker above to add some.
                </p>
              )}
            </div>
          </div>

          {/* Error messages */}
          {updateNotesMutation.isError && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                Failed to save notes. Please try again.
              </AlertDescription>
            </Alert>
          )}

          {deleteMutation.isError && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                Failed to delete post. Please try again.
              </AlertDescription>
            </Alert>
          )}
        </div>

        <DialogFooter className="gap-2 sm:gap-0">
          <Button
            variant="outline"
            onClick={handleOpenInReddit}
          >
            <ExternalLink className="mr-2 h-4 w-4" />
            Open in Reddit
          </Button>
          <div className="flex gap-2">
            <Button
              variant="destructive"
              onClick={handleDelete}
              disabled={deleteMutation.isPending}
            >
              {deleteMutation.isPending ? (
                <>
                  <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent mr-2" />
                  Deleting...
                </>
              ) : (
                <>
                  <Trash2 className="mr-2 h-4 w-4" />
                  Delete
                </>
              )}
            </Button>
            <Button onClick={onClose}>Close</Button>
          </div>
        </DialogFooter>
      </DialogContent>

      {/* Reminder Dialog */}
      {post && (
        <CreateReminderDialog
          open={reminderDialogOpen}
          onOpenChange={(open) => {
            setReminderDialogOpen(open);
            // Reset editing reminder when dialog closes
            if (!open) {
              setEditingReminder(null);
            }
          }}
          postId={post.id}
          postTitle={post.title}
          canCreateReminder={true}
          currentReminderCount={reminders.length}
          reminderLimit={-1}
          reminder={editingReminder || undefined}
          isEditing={!!editingReminder}
        />
      )}
    </Dialog>
  );
};
