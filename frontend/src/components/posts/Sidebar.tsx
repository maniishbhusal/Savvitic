import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible';
import { Skeleton } from '@/components/ui/skeleton';
import {
  BookMarked,
  FileQuestion,
  ChevronRight,
  ChevronDown,
  Hash,
  Download,
  Image as ImageIcon,
  Video,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { usePosts, useSubreddits } from '@/hooks/usePosts';
import type { PostType } from '@/lib/api';

export interface SidebarFilters {
  subreddit?: string;
  postType?: PostType;
  tag?: string;
  unsorted?: boolean;
}

interface PostsSidebarProps {
  /** Current active filters */
  filters?: SidebarFilters;
  /** Filter change handler */
  onFilterChange?: (filters: SidebarFilters) => void;
  /** Custom class name */
  className?: string;
}

/**
 * PostsSidebar Component
 *
 * Sidebar with filters for posts dashboard
 * - All Bookmarks (total count)
 * - Unsorted (posts without tags)
 * - By Subreddit (collapsible, top subreddits)
 * - By Post Type (text, link, image, video, gallery)
 * - By Tag (Phase 4)
 * - Downloads (Phase 8)
 *
 * @example
 * ```tsx
 * const [filters, setFilters] = useState<SidebarFilters>({});
 *
 * <PostsSidebar
 *   filters={filters}
 *   onFilterChange={setFilters}
 * />
 * ```
 */
export const PostsSidebar = ({
  filters = {},
  onFilterChange,
  className,
}: PostsSidebarProps) => {
  const [isSubredditsOpen, setIsSubredditsOpen] = useState(true);
  const [isPostTypesOpen, setIsPostTypesOpen] = useState(false);

  // Fetch data
  const { data: allPosts, isLoading: isLoadingPosts } = usePosts();
  const { data: subreddits, isLoading: isLoadingSubreddits } = useSubreddits();

  // Calculate counts
  const totalPosts = allPosts?.count || 0;
  const unsortedCount = 0; // Will be implemented in Phase 4 (posts without tags)

  // Get subreddit counts
  const subredditCounts: Record<string, number> = {};
  if (allPosts?.results) {
    allPosts.results.forEach((post) => {
      subredditCounts[post.subreddit] = (subredditCounts[post.subreddit] || 0) + 1;
    });
  }

  // Get post type counts
  const postTypeCounts: Record<PostType, number> = {
    text: 0,
    link: 0,
    image: 0,
    video: 0,
    gallery: 0,
  };
  if (allPosts?.results) {
    allPosts.results.forEach((post) => {
      if (post.post_type in postTypeCounts) {
        postTypeCounts[post.post_type]++;
      }
    });
  }

  // Sort subreddits by count
  const topSubreddits = (subreddits || [])
    .map((subreddit) => ({
      name: subreddit,
      count: subredditCounts[subreddit] || 0,
    }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 10);

  // Filter handlers
  const handleFilterChange = (newFilters: Partial<SidebarFilters>) => {
    if (!onFilterChange) return;

    // Clear all filters when clicking "All Bookmarks"
    if ('subreddit' in newFilters && newFilters.subreddit === undefined) {
      onFilterChange({});
      return;
    }

    onFilterChange({ ...filters, ...newFilters });
  };

  const clearFilters = () => {
    if (!onFilterChange) return;
    onFilterChange({});
  };

  const isFilterActive = (filterKey: keyof SidebarFilters, value?: string | PostType | boolean) => {
    if (value === undefined) {
      // Check if any filter is active
      return Object.keys(filters).length === 0;
    }
    return filters[filterKey] === value;
  };

  const postTypeIcons: Record<PostType, React.ReactNode> = {
    text: <FileQuestion className="h-4 w-4" />,
    link: <Hash className="h-4 w-4" />,
    image: <ImageIcon className="h-4 w-4" />,
    video: <Video className="h-4 w-4" />,
    gallery: <ImageIcon className="h-4 w-4" />,
  };

  return (
    <div className={cn('space-y-4', className)}>
      {/* Header */}
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">Filters</h3>
        {Object.keys(filters).length > 0 && (
          <Button
            variant="ghost"
            size="sm"
            onClick={clearFilters}
            className="h-auto py-1 px-2 text-xs"
          >
            Clear
          </Button>
        )}
      </div>

      <ScrollArea className="h-[calc(100vh-12rem)]">
        <div className="space-y-1 pr-4">
          {/* All Bookmarks */}
          <Button
            variant={isFilterActive('subreddit') ? 'secondary' : 'ghost'}
            className={cn(
              'w-full justify-start',
              isFilterActive('subreddit') && 'bg-secondary font-medium'
            )}
            onClick={() => handleFilterChange({ subreddit: undefined, postType: undefined })}
          >
            <BookMarked className="h-4 w-4 mr-2" />
            All Bookmarks
            <Badge variant="secondary" className="ml-auto">
              {isLoadingPosts ? '...' : totalPosts}
            </Badge>
          </Button>

          {/* Unsorted - Phase 4 (Tags) */}
          <Button
            variant={filters.unsorted ? 'secondary' : 'ghost'}
            className={cn(
              'w-full justify-start',
              filters.unsorted && 'bg-secondary font-medium'
            )}
            onClick={() => handleFilterChange({ unsorted: !filters.unsorted })}
            disabled // Will be enabled in Phase 4
          >
            <FileQuestion className="h-4 w-4 mr-2" />
            Unsorted
            <Badge variant="secondary" className="ml-auto">
              {unsortedCount}
            </Badge>
          </Button>

          {/* By Subreddit */}
          <Collapsible open={isSubredditsOpen} onOpenChange={setIsSubredditsOpen}>
            <CollapsibleTrigger asChild>
              <Button
                variant="ghost"
                className="w-full justify-start font-medium"
              >
                {isSubredditsOpen ? (
                  <ChevronDown className="h-4 w-4 mr-2" />
                ) : (
                  <ChevronRight className="h-4 w-4 mr-2" />
                )}
                By Subreddit
              </Button>
            </CollapsibleTrigger>
            <CollapsibleContent className="space-y-1 pl-6 mt-1">
              {isLoadingSubreddits ? (
                // Loading skeletons
                Array.from({ length: 5 }).map((_, i) => (
                  <Skeleton key={i} className="h-9 w-full" />
                ))
              ) : topSubreddits.length > 0 ? (
                topSubreddits.map((subreddit) => (
                  <Button
                    key={subreddit.name}
                    variant={
                      filters.subreddit === subreddit.name ? 'secondary' : 'ghost'
                    }
                    className={cn(
                      'w-full justify-start text-sm',
                      filters.subreddit === subreddit.name &&
                        'bg-secondary font-medium'
                    )}
                    onClick={() =>
                      handleFilterChange({
                        subreddit:
                          filters.subreddit === subreddit.name
                            ? undefined
                            : subreddit.name,
                      })
                    }
                  >
                    <span className="truncate">r/{subreddit.name}</span>
                    <Badge variant="outline" className="ml-auto text-xs">
                      {subreddit.count}
                    </Badge>
                  </Button>
                ))
              ) : (
                <p className="text-xs text-muted-foreground py-2">
                  No subreddits yet
                </p>
              )}
            </CollapsibleContent>
          </Collapsible>

          {/* By Post Type */}
          <Collapsible open={isPostTypesOpen} onOpenChange={setIsPostTypesOpen}>
            <CollapsibleTrigger asChild>
              <Button
                variant="ghost"
                className="w-full justify-start font-medium"
              >
                {isPostTypesOpen ? (
                  <ChevronDown className="h-4 w-4 mr-2" />
                ) : (
                  <ChevronRight className="h-4 w-4 mr-2" />
                )}
                By Type
              </Button>
            </CollapsibleTrigger>
            <CollapsibleContent className="space-y-1 pl-6 mt-1">
              {(['text', 'link', 'image', 'video', 'gallery'] as PostType[]).map(
                (type) => (
                  <Button
                    key={type}
                    variant={filters.postType === type ? 'secondary' : 'ghost'}
                    className={cn(
                      'w-full justify-start text-sm capitalize',
                      filters.postType === type && 'bg-secondary font-medium'
                    )}
                    onClick={() =>
                      handleFilterChange({
                        postType: filters.postType === type ? undefined : type,
                      })
                    }
                    disabled={postTypeCounts[type] === 0}
                  >
                    {postTypeIcons[type]}
                    <span className="ml-2">{type}</span>
                    <Badge variant="outline" className="ml-auto text-xs">
                      {postTypeCounts[type]}
                    </Badge>
                  </Button>
                )
              )}
            </CollapsibleContent>
          </Collapsible>

          {/* By Tag - Phase 4 */}
          <Button
            variant="ghost"
            className="w-full justify-start font-medium"
            disabled
          >
            <Hash className="h-4 w-4 mr-2" />
            By Tag
            <Badge variant="outline" className="ml-auto text-xs">
              Soon
            </Badge>
          </Button>

          {/* Downloads - Phase 8 */}
          <Button
            variant="ghost"
            className="w-full justify-start font-medium"
            disabled
          >
            <Download className="h-4 w-4 mr-2" />
            Downloads
            <Badge variant="outline" className="ml-auto text-xs">
              Soon
            </Badge>
          </Button>
        </div>
      </ScrollArea>

      {/* Info */}
      <div className="pt-4 border-t">
        <p className="text-xs text-muted-foreground">
          <strong>Coming Soon:</strong>
        </p>
        <ul className="text-xs text-muted-foreground mt-2 space-y-1 ml-4">
          <li>• Tag management (Phase 4)</li>
          <li>• Media downloads (Phase 8)</li>
          <li>• Smart collections</li>
        </ul>
      </div>
    </div>
  );
};

/**
 * Compact Sidebar variant for mobile/smaller screens
 */
export const PostsSidebarCompact = ({
  filters,
  onFilterChange,
  className,
}: PostsSidebarProps) => {
  return (
    <PostsSidebar
      filters={filters}
      onFilterChange={onFilterChange}
      className={cn('space-y-2', className)}
    />
  );
};
