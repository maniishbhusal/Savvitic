import { useState, useEffect } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { LogOut, AlertCircle, Loader2, Settings, Crown, Archive } from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  DashboardLayout,
  WelcomeModal,
  ViewMode,
  PostsSidebar,
  SidebarFilters,
  PostsGrid,
  PostsList,
  PostDetail,
  SearchBar,
  SearchResults,
  NoPostsEmptyState,
  NoSearchResultsEmptyState,
  SyncButton,
} from '@/components/posts';
import { NotificationBell } from '@/components/reminders';
import { usePosts, useHasPosts } from '@/hooks/usePosts';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import type { SavedPost } from '@/lib/api';
import { getExcessData } from '@/lib/api';

const Dashboard = () => {
  const { user, logout } = useAuth();
  const queryClient = useQueryClient();
  const [searchQuery, setSearchQuery] = useState('');
  const [viewMode, setViewMode] = useState<ViewMode>('grid');
  const [filters, setFilters] = useState<SidebarFilters>({});
  const [selectedPost, setSelectedPost] = useState<SavedPost | null>(null);
  const [currentPage, setCurrentPage] = useState(1);
  const [allLoadedPosts, setAllLoadedPosts] = useState<SavedPost[]>([]);

  const { hasPosts, isLoading: isCheckingPosts } = useHasPosts();

  // Fetch excess data for FREE tier users
  const { data: excessData } = useQuery({
    queryKey: ['excessData'],
    queryFn: getExcessData,
    enabled: !!user,
  });

  // Post action handlers
  const handlePostClick = (post: SavedPost) => {
    setSelectedPost(post);
  };

  const handleEditNotes = (post: SavedPost) => {
    setSelectedPost(post);
  };

  const handleDelete = (post: SavedPost) => {
    if (!confirm('Are you sure you want to delete this post?')) return;
    // Delete will be handled by PostDetail modal
    setSelectedPost(post);
  };

  const handleDeleteSuccess = () => {
    queryClient.invalidateQueries({ queryKey: ['posts'] });
    toast.success('Post deleted successfully');
  };

  // Combine search and filters for the posts query
  const postsFilters = {
    search: searchQuery || undefined,
    subreddit: filters.subreddit,
    post_type: filters.postType,
    tag: filters.tagId,
    page: currentPage,
  };

  const { data: posts, isLoading, error } = usePosts(postsFilters);

  // Reset to page 1 when filters or search changes
  useEffect(() => {
    setCurrentPage(1);
  }, [searchQuery, filters.subreddit, filters.postType, filters.tagId]);

  // Accumulate posts from all loaded pages
  useEffect(() => {
    if (posts?.results) {
      if (currentPage === 1) {
        // First page or filters changed - replace accumulated posts
        setAllLoadedPosts(posts.results);
      } else {
        // Subsequent page - append new posts
        setAllLoadedPosts(prev => {
          // Check if posts are already loaded to avoid duplicates
          const newPosts = posts.results.filter(
            post => !prev.some(p => p.id === post.id)
          );
          return [...prev, ...newPosts];
        });
      }
    } else if (posts?.results?.length === 0 && currentPage === 1) {
      // Empty results on first page - clear accumulated posts
      setAllLoadedPosts([]);
    }
  }, [posts, currentPage]);

  // Determine if there are more pages to load
  const hasMorePages = posts?.next !== null;
  const isLoadingMore = isLoading && currentPage > 1;

  // Handle Load More button click
  const handleLoadMore = () => {
    if (hasMorePages && !isLoading) {
      setCurrentPage(prev => prev + 1);
    }
  };

  // Sidebar with filters
  const sidebar = (
    <PostsSidebar
      filters={filters}
      onFilterChange={setFilters}
    />
  );

  // Custom header actions
  const headerActions = (
    <div className="flex items-center gap-2">
      <SyncButton />
      <NotificationBell />
      <Link to="/settings">
        <Button variant="ghost" size="sm">
          <Settings className="w-4 h-4 sm:mr-2" />
          <span className="hidden sm:inline">Settings</span>
        </Button>
      </Link>
      <span className="text-sm text-muted-foreground hidden sm:inline">
        {user?.username}
      </span>
      <Button variant="outline" size="sm" onClick={logout}>
        <LogOut className="w-4 h-4 sm:mr-2" />
        <span className="hidden sm:inline">Logout</span>
      </Button>
    </div>
  );

  return (
    <>
      {/* Welcome Modal - shows automatically for new users */}
      <WelcomeModal
        onImportComplete={() => {
          queryClient.invalidateQueries({ queryKey: ['posts'] });
          queryClient.invalidateQueries({ queryKey: ['usage'] });
        }}
      />

      <DashboardLayout
        sidebar={sidebar}
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        showUsageIndicator={true}
        headerActions={headerActions}
        searchSlot={
          <SearchBar
            value={searchQuery}
            onSearch={setSearchQuery}
            placeholder="Search posts..."
          />
        }
      >
        {/* Loading State (Initial Load) */}
        {isLoading && currentPage === 1 && (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            <span className="ml-3 text-muted-foreground">Loading posts...</span>
          </div>
        )}

        {/* Error State */}
        {error && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              Failed to load posts. Please try refreshing the page.
            </AlertDescription>
          </Alert>
        )}

        {/* Excess Posts Warning for FREE tier users */}
        {excessData && excessData.posts.excess > 0 && (
          <Alert className="border-orange-500 bg-orange-50 dark:bg-orange-950/20 mb-4">
            <Archive className="h-4 w-4 text-orange-600" />
            <AlertDescription className="text-sm text-orange-800 dark:text-orange-200">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <span className="font-medium">
                    {excessData.posts.excess} post{excessData.posts.excess > 1 ? 's' : ''} archived.
                  </span>
                  {' '}Showing {excessData.posts.visible} of {excessData.posts.total} posts (FREE tier limit).
                </div>
                <Link to="/settings?upgrade=true">
                  <Button size="sm" className="bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700">
                    <Crown className="w-3 h-3 mr-1.5" />
                    Upgrade to Premium
                  </Button>
                </Link>
              </div>
            </AlertDescription>
          </Alert>
        )}

        {/* Excess Reminders Warning for FREE tier users */}
        {excessData && excessData.reminders.excess > 0 && (
          <Alert className="border-amber-500 bg-amber-50 dark:bg-amber-950/20 mb-4">
            <AlertCircle className="h-4 w-4 text-amber-600" />
            <AlertDescription className="text-sm text-amber-800 dark:text-amber-200">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <span className="font-medium">
                    {excessData.reminders.inactive} reminder{excessData.reminders.inactive > 1 ? 's' : ''} inactive.
                  </span>
                  {' '}Only {excessData.reminders.limit} reminder{excessData.reminders.limit > 1 ? 's' : ''} allowed on FREE tier.
                  {' '}Delete inactive reminders or upgrade to activate more.
                </div>
                <Link to="/settings?upgrade=true">
                  <Button size="sm" className="bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700">
                    <Crown className="w-3 h-3 mr-1.5" />
                    Upgrade
                  </Button>
                </Link>
              </div>
            </AlertDescription>
          </Alert>
        )}

        {/* Empty State - No Posts Yet */}
        {!isLoading && !error && !hasPosts && (
          <NoPostsEmptyState />
        )}

        {/* Empty Search Results */}
        {!isLoading && !error && hasPosts && posts?.count === 0 && searchQuery && (
          <NoSearchResultsEmptyState
            query={searchQuery}
            onClear={() => setSearchQuery('')}
          />
        )}

        {/* Posts Display */}
        {!isLoading && !error && posts && posts.count > 0 && (
          <div>
            {/* Search Results Header or Default Header */}
            {searchQuery ? (
              <SearchResults
                query={searchQuery}
                count={posts.count}
                results={allLoadedPosts}
                onClear={() => setSearchQuery('')}
              />
            ) : (
              <div className="mb-6">
                <h2 className="text-2xl font-bold">Your Saved Posts</h2>
                <p className="text-muted-foreground">
                  {posts.count} {posts.count === 1 ? 'post' : 'posts'} found
                </p>
              </div>
            )}

            {/* Grid View */}
            {viewMode === 'grid' && (
              <PostsGrid
                posts={allLoadedPosts}
                onPostClick={handlePostClick}
                onEditNotes={handleEditNotes}
                onDelete={handleDelete}
              />
            )}

            {/* List View */}
            {viewMode === 'list' && (
              <PostsList
                posts={allLoadedPosts}
                onClick={handlePostClick}
                onEditNotes={handleEditNotes}
                onDelete={handleDelete}
              />
            )}

            {/* Pagination Controls */}
            {(hasMorePages || allLoadedPosts.length < posts.count) && (
              <div className="mt-8 flex flex-col items-center gap-4">
                <p className="text-sm text-muted-foreground">
                  Showing {allLoadedPosts.length} of {posts.count} posts
                </p>
                <Button
                  onClick={handleLoadMore}
                  disabled={isLoadingMore || !hasMorePages}
                  variant="outline"
                  size="lg"
                  className="min-w-[200px]"
                >
                  {isLoadingMore ? (
                    <>
                      <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      Loading more...
                    </>
                  ) : (
                    'Load More'
                  )}
                </Button>
              </div>
            )}

            {/* All Posts Loaded Message */}
            {!hasMorePages && allLoadedPosts.length === posts.count && posts.count > 20 && (
              <div className="mt-8 text-center">
                <p className="text-sm text-muted-foreground">
                  All {posts.count} posts loaded
                </p>
              </div>
            )}
          </div>
        )}

        {/* Loading More State (for subsequent pages) */}
        {isLoadingMore && (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            <span className="ml-3 text-sm text-muted-foreground">Loading more posts...</span>
          </div>
        )}

        {/* Post Detail Modal */}
        <PostDetail
          post={selectedPost}
          open={!!selectedPost}
          onClose={() => setSelectedPost(null)}
          onDeleteSuccess={handleDeleteSuccess}
        />
      </DashboardLayout>
    </>
  );
};

export default Dashboard;
