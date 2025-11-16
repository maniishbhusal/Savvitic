import { useState, useEffect } from 'react';
import { Check, Plus } from 'lucide-react';
import { cn } from '@/lib/utils';
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { Button } from '@/components/ui/button';
import { TagBadge } from './TagBadge';
import type { Tag } from '@/lib/api';

interface TagPickerProps {
  availableTags: Tag[];
  selectedTags: Tag[];
  onTagsChange: (tags: Tag[]) => void;
  onRemoveTag?: (tagId: number) => void;
  onCreateTag?: (name: string) => Promise<Tag>;
  placeholder?: string;
  maxTags?: number;
  disabled?: boolean;
}

/**
 * TagPicker - Multi-select dropdown for tags with autocomplete and inline creation
 * Uses shadcn Command component for search/filter functionality
 */
export const TagPicker = ({
  availableTags,
  selectedTags,
  onTagsChange,
  onRemoveTag,
  onCreateTag,
  placeholder = 'Select tags...',
  maxTags = 50,
  disabled = false,
}: TagPickerProps) => {
  const [open, setOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [isCreating, setIsCreating] = useState(false);

  // Filter available tags to exclude already selected ones
  const unselectedTags = availableTags.filter(
    (tag) => !selectedTags.some((selected) => selected.id === tag.id)
  );

  // Filter tags based on search query
  const filteredTags = unselectedTags.filter((tag) =>
    tag.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Check if search query matches an existing tag
  const exactMatch = availableTags.some(
    (tag) => tag.name.toLowerCase() === searchQuery.toLowerCase()
  );

  // Show "Create new tag" option if query doesn't match any tag
  const canCreateNew =
    onCreateTag &&
    searchQuery.trim().length > 0 &&
    !exactMatch &&
    selectedTags.length < maxTags;

  const handleSelectTag = (tag: Tag) => {
    if (selectedTags.length >= maxTags) {
      return;
    }
    onTagsChange([...selectedTags, tag]);
    setSearchQuery('');
  };

  const handleRemoveTag = (tagId: number) => {
    if (onRemoveTag) {
      // Use the dedicated remove handler if provided
      onRemoveTag(tagId);
    } else {
      // Fallback to filtering the tags array
      onTagsChange(selectedTags.filter((tag) => tag.id !== tagId));
    }
  };

  const handleCreateTag = async () => {
    if (!onCreateTag || !searchQuery.trim()) return;

    setIsCreating(true);
    try {
      const newTag = await onCreateTag(searchQuery.trim());
      handleSelectTag(newTag);
      setSearchQuery('');
    } catch (error) {
      console.error('Failed to create tag:', error);
    } finally {
      setIsCreating(false);
    }
  };

  // Reset search when popover closes
  useEffect(() => {
    if (!open) {
      setSearchQuery('');
    }
  }, [open]);

  return (
    <div className="space-y-2">
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <Button
            variant="outline"
            role="combobox"
            aria-expanded={open}
            className="w-full justify-between"
            disabled={disabled || selectedTags.length >= maxTags}
          >
            {selectedTags.length > 0
              ? `${selectedTags.length} tag${selectedTags.length > 1 ? 's' : ''} selected`
              : placeholder}
            <Plus className="ml-2 h-4 w-4 shrink-0 opacity-50" />
          </Button>
        </PopoverTrigger>
        <PopoverContent className="w-full p-0" align="start">
          <Command shouldFilter={false}>
            <CommandInput
              placeholder="Search or create tags..."
              value={searchQuery}
              onValueChange={setSearchQuery}
            />
            <CommandList>
              <CommandEmpty>
                {searchQuery.trim() ? 'No tags found.' : 'Start typing to search...'}
              </CommandEmpty>

              {/* Existing tags */}
              {filteredTags.length > 0 && (
                <CommandGroup heading="Your Tags">
                  {filteredTags.map((tag) => (
                    <CommandItem
                      key={tag.id}
                      onSelect={() => handleSelectTag(tag)}
                      className="cursor-pointer"
                    >
                      <Check
                        className={cn(
                          'mr-2 h-4 w-4',
                          selectedTags.some((t) => t.id === tag.id)
                            ? 'opacity-100'
                            : 'opacity-0'
                        )}
                      />
                      <TagBadge name={tag.name} color={tag.color} size="sm" />
                    </CommandItem>
                  ))}
                </CommandGroup>
              )}

              {/* Create new tag option */}
              {canCreateNew && (
                <CommandGroup heading="Create New">
                  <CommandItem
                    onSelect={handleCreateTag}
                    disabled={isCreating}
                    className="cursor-pointer"
                  >
                    <Plus className="mr-2 h-4 w-4" />
                    <span>
                      Create &quot;{searchQuery.trim()}&quot;
                    </span>
                  </CommandItem>
                </CommandGroup>
              )}
            </CommandList>
          </Command>
        </PopoverContent>
      </Popover>

      {/* Selected tags display */}
      {selectedTags.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {selectedTags.map((tag) => (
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

      {/* Max tags warning */}
      {selectedTags.length >= maxTags && (
        <p className="text-xs text-muted-foreground">
          Maximum {maxTags} tags allowed
        </p>
      )}
    </div>
  );
};
