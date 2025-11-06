import { useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { LogOut, BookMarked, AlertCircle, Loader2 } from 'lucide-react';
import {
  DashboardLayout,
  WelcomeModal,
  ViewMode,
  PostsSidebar,
  SidebarFilters,
  PostsGrid,
  PostsList,
  PostDetail,
} from '@/components/posts';
import { usePosts, useHasPosts } from '@/hooks/usePosts';
import { useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import type { SavedPost } from '@/lib/api';

const Dashboard = () => {
  const { user, logout } = useAuth();
  const queryClient = useQueryClient();
  const [searchQuery, setSearchQuery] = useState('');
  const [viewMode, setViewMode] = useState<ViewMode>('grid');
  const [filters, setFilters] = useState<SidebarFilters>({});
  const [selectedPost, setSelectedPost] = useState<SavedPost | null>(null);

  const { hasPosts, isLoading: isCheckingPosts } = useHasPosts();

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
  };

  const { data: posts, isLoading, error } = usePosts(postsFilters);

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
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        showUsageIndicator={true}
        headerActions={headerActions}
      >
        {/* Loading State */}
        {isLoading && (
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

        {/* Empty State - No Posts Yet */}
        {!isLoading && !error && !hasPosts && (
          <Card className="border-dashed">
            <CardHeader className="text-center pb-4">
              <div className="mx-auto w-12 h-12 rounded-full bg-muted flex items-center justify-center mb-4">
                <BookMarked className="w-6 h-6 text-muted-foreground" />
              </div>
              <CardTitle>No posts yet</CardTitle>
              <CardDescription>
                Import your Reddit saved posts to get started
              </CardDescription>
            </CardHeader>
            <CardContent className="text-center">
              <p className="text-sm text-muted-foreground mb-4">
                The Welcome Modal will guide you through importing your first posts.
                If you closed it, refresh the page to see it again.
              </p>
            </CardContent>
          </Card>
        )}

        {/* Empty Search Results */}
        {!isLoading && !error && hasPosts && posts?.count === 0 && searchQuery && (
          <Card className="border-dashed">
            <CardHeader className="text-center">
              <CardTitle>No results found</CardTitle>
              <CardDescription>
                Try adjusting your search query: "{searchQuery}"
              </CardDescription>
            </CardHeader>
            <CardContent className="text-center">
              <Button
                variant="outline"
                onClick={() => setSearchQuery('')}
              >
                Clear search
              </Button>
            </CardContent>
          </Card>
        )}

        {/* Posts Display */}
        {!isLoading && !error && posts && posts.count > 0 && (
          <div>
            <div className="mb-6">
              <h2 className="text-2xl font-bold">
                {searchQuery ? 'Search Results' : 'Your Saved Posts'}
              </h2>
              <p className="text-muted-foreground">
                {posts.count} {posts.count === 1 ? 'post' : 'posts'} found
              </p>
            </div>

            {/* Grid View */}
            {viewMode === 'grid' && (
              <PostsGrid
                posts={posts.results}
                onPostClick={handlePostClick}
                onEditNotes={handleEditNotes}
                onDelete={handleDelete}
              />
            )}

            {/* List View */}
            {viewMode === 'list' && (
              <PostsList
                posts={posts.results}
                onClick={handlePostClick}
                onEditNotes={handleEditNotes}
                onDelete={handleDelete}
              />
            )}

            {/* Pagination Info */}
            {posts.next && (
              <div className="mt-8 text-center">
                <p className="text-sm text-muted-foreground">
                  Showing {posts.results.length} of {posts.count} posts
                </p>
                <p className="text-xs text-muted-foreground mt-1">
                  Load more functionality coming soon
                </p>
              </div>
            )}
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
