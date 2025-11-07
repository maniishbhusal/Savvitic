import { useState } from 'react';
import { Edit2, Trash2, Plus, Loader2, X } from 'lucide-react';
import { useMediaQuery } from '@/hooks/use-media-query';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerHeader,
  DrawerTitle,
} from '@/components/ui/drawer';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { TagBadge } from './TagBadge';
import type { TagWithCount } from '@/lib/api';

// Color palette for editing tags
const COLOR_PALETTE = [
  '#3B82F6', '#EF4444', '#10B981', '#F59E0B', '#8B5CF6',
  '#EC4899', '#06B6D4', '#F97316', '#14B8A6', '#6366F1',
];

interface TagManagerProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  tags: TagWithCount[];
  onCreateTag: () => void;
  onUpdateTag: (tagId: number, name: string, color: string) => Promise<void>;
  onDeleteTag: (tagId: number) => Promise<void>;
  isLoading?: boolean;
}

/**
 * TagManager - Modal/drawer for managing all tags
 * Shows on desktop as dialog, on mobile as drawer
 * Allows editing name/color and deleting tags with confirmation
 */
export const TagManager = ({
  open,
  onOpenChange,
  tags,
  onCreateTag,
  onUpdateTag,
  onDeleteTag,
  isLoading = false,
}: TagManagerProps) => {
  const isDesktop = useMediaQuery('(min-width: 768px)');
  const [editingTagId, setEditingTagId] = useState<number | null>(null);
  const [editName, setEditName] = useState('');
  const [editColor, setEditColor] = useState('');
  const [deleteTagId, setDeleteTagId] = useState<number | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleStartEdit = (tag: TagWithCount) => {
    setEditingTagId(tag.id);
    setEditName(tag.name);
    setEditColor(tag.color);
    setError(null);
  };

  const handleCancelEdit = () => {
    setEditingTagId(null);
    setEditName('');
    setEditColor('');
    setError(null);
  };

  const handleSaveEdit = async (tagId: number) => {
    setError(null);

    const trimmedName = editName.trim();

    if (!trimmedName) {
      setError('Tag name cannot be empty');
      return;
    }

    if (trimmedName.length > 50) {
      setError('Tag name cannot exceed 50 characters');
      return;
    }

    // Check for duplicate name (excluding current tag)
    const isDuplicate = tags.some(
      (tag) =>
        tag.id !== tagId &&
        tag.name.toLowerCase() === trimmedName.toLowerCase()
    );

    if (isDuplicate) {
      setError('You already have a tag with this name');
      return;
    }

    setIsSubmitting(true);

    try {
      await onUpdateTag(tagId, trimmedName, editColor);
      handleCancelEdit();
    } catch (err) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError('Failed to update tag');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!deleteTagId) return;

    setIsSubmitting(true);
    setError(null);

    try {
      await onDeleteTag(deleteTagId);
      setDeleteTagId(null);
    } catch (err) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError('Failed to delete tag');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const TagContent = () => (
    <div className="space-y-4">
      {/* Create New Tag Button */}
      <Button
        onClick={onCreateTag}
        className="w-full"
        variant="outline"
        disabled={isLoading}
      >
        <Plus className="mr-2 h-4 w-4" />
        Create New Tag
      </Button>

      {/* Error Message */}
      {error && (
        <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
          {error}
        </div>
      )}

      {/* Tags List */}
      <ScrollArea className="h-[400px] pr-4">
        {isLoading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
          </div>
        ) : tags.length === 0 ? (
          <div className="py-8 text-center text-sm text-muted-foreground">
            No tags yet. Create your first tag to get started!
          </div>
        ) : (
          <div className="space-y-2">
            {tags.map((tag) => (
              <div
                key={tag.id}
                className="flex items-center gap-2 rounded-lg border p-3"
              >
                {editingTagId === tag.id ? (
                  // Edit Mode
                  <div className="flex-1 space-y-2">
                    <Input
                      value={editName}
                      onChange={(e) => setEditName(e.target.value)}
                      maxLength={50}
                      placeholder="Tag name"
                      disabled={isSubmitting}
                    />
                    <div className="flex gap-1">
                      {COLOR_PALETTE.map((color) => (
                        <button
                          key={color}
                          type="button"
                          onClick={() => setEditColor(color)}
                          className={`h-8 w-8 rounded border-2 transition-all hover:scale-110 ${
                            editColor === color
                              ? 'border-foreground ring-2 ring-foreground'
                              : 'border-transparent'
                          }`}
                          style={{ backgroundColor: color }}
                          disabled={isSubmitting}
                        />
                      ))}
                    </div>
                    <div className="flex gap-2">
                      <Button
                        size="sm"
                        onClick={() => handleSaveEdit(tag.id)}
                        disabled={isSubmitting}
                      >
                        {isSubmitting && (
                          <Loader2 className="mr-2 h-3 w-3 animate-spin" />
                        )}
                        Save
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={handleCancelEdit}
                        disabled={isSubmitting}
                      >
                        Cancel
                      </Button>
                    </div>
                  </div>
                ) : (
                  // View Mode
                  <>
                    <div className="flex-1">
                      <div className="flex items-center gap-2">
                        <TagBadge name={tag.name} color={tag.color} size="md" />
                        <span className="text-xs text-muted-foreground">
                          {tag.post_count} post{tag.post_count !== 1 ? 's' : ''}
                        </span>
                      </div>
                    </div>
                    <div className="flex gap-1">
                      <Button
                        size="icon"
                        variant="ghost"
                        onClick={() => handleStartEdit(tag)}
                        disabled={isSubmitting}
                        title="Edit tag"
                      >
                        <Edit2 className="h-4 w-4" />
                      </Button>
                      <Button
                        size="icon"
                        variant="ghost"
                        onClick={() => setDeleteTagId(tag.id)}
                        disabled={isSubmitting}
                        title="Delete tag"
                      >
                        <Trash2 className="h-4 w-4 text-destructive" />
                      </Button>
                    </div>
                  </>
                )}
              </div>
            ))}
          </div>
        )}
      </ScrollArea>
    </div>
  );

  // Delete Confirmation Dialog
  const deleteTag = tags.find((tag) => tag.id === deleteTagId);

  if (isDesktop) {
    return (
      <>
        <Dialog open={open} onOpenChange={onOpenChange}>
          <DialogContent className="sm:max-w-lg">
            <DialogHeader>
              <DialogTitle>Manage Tags</DialogTitle>
              <DialogDescription>
                Create, edit, or delete your tags. Deleting a tag will remove it from all
                posts.
              </DialogDescription>
            </DialogHeader>
            <TagContent />
          </DialogContent>
        </Dialog>

        {/* Delete Confirmation */}
        <AlertDialog
          open={deleteTagId !== null}
          onOpenChange={(open) => !open && setDeleteTagId(null)}
        >
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Delete Tag</AlertDialogTitle>
              <AlertDialogDescription>
                Are you sure you want to delete &quot;{deleteTag?.name}&quot;? This will
                remove it from all {deleteTag?.post_count} post
                {deleteTag?.post_count !== 1 ? 's' : ''}. This action cannot be undone.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel disabled={isSubmitting}>Cancel</AlertDialogCancel>
              <AlertDialogAction
                onClick={handleDeleteConfirm}
                disabled={isSubmitting}
                className="bg-destructive hover:bg-destructive/90"
              >
                {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Delete
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </>
    );
  }

  // Mobile: Drawer
  return (
    <>
      <Drawer open={open} onOpenChange={onOpenChange}>
        <DrawerContent>
          <DrawerHeader>
            <DrawerTitle>Manage Tags</DrawerTitle>
            <DrawerDescription>
              Create, edit, or delete your tags.
            </DrawerDescription>
          </DrawerHeader>
          <div className="px-4 pb-4">
            <TagContent />
          </div>
        </DrawerContent>
      </Drawer>

      {/* Delete Confirmation */}
      <AlertDialog
        open={deleteTagId !== null}
        onOpenChange={(open) => !open && setDeleteTagId(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Tag</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete &quot;{deleteTag?.name}&quot;? This will
              remove it from all {deleteTag?.post_count} post
              {deleteTag?.post_count !== 1 ? 's' : ''}. This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={isSubmitting}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDeleteConfirm}
              disabled={isSubmitting}
              className="bg-destructive hover:bg-destructive/90"
            >
              {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
};
