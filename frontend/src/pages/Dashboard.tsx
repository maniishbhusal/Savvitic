import { useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { LogOut, BookMarked, AlertCircle, Loader2 } from 'lucide-react';
import { DashboardLayout, WelcomeModal, ViewMode } from '@/components/posts';
import { usePosts, useHasPosts } from '@/hooks/usePosts';
import { useQueryClient } from '@tanstack/react-query';

const Dashboard = () => {
  const { user, logout } = useAuth();
  const queryClient = useQueryClient();
  const [searchQuery, setSearchQuery] = useState('');
  const [viewMode, setViewMode] = useState<ViewMode>('grid');

  const { hasPosts, isLoading: isCheckingPosts } = useHasPosts();
  const { data: posts, isLoading, error } = usePosts({ search: searchQuery });

  // Sidebar content (filters will be added in Phase 3.2.5)
  const sidebar = (
    <div className="space-y-4">
      <div>
        <h3 className="text-lg font-semibold mb-3">Filters</h3>
        <div className="space-y-2">
          <Button variant="secondary" className="w-full justify-start">
            <BookMarked className="w-4 h-4 mr-2" />
            All Posts
            {!isLoading && posts && (
              <span className="ml-auto text-xs text-muted-foreground">
                {posts.count}
              </span>
            )}
          </Button>
        </div>
      </div>

      <div className="pt-4 border-t">
        <p className="text-xs text-muted-foreground">
          More filters coming soon:
        </p>
        <ul className="text-xs text-muted-foreground mt-2 space-y-1 ml-4">
          <li>• By Subreddit</li>
          <li>• By Post Type</li>
          <li>• By Tags</li>
        </ul>
      </div>
    </div>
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

        {/* Posts Display - Grid View */}
        {!isLoading && !error && posts && posts.count > 0 && viewMode === 'grid' && (
          <div>
            <div className="mb-6">
              <h2 className="text-2xl font-bold">
                {searchQuery ? 'Search Results' : 'Your Saved Posts'}
              </h2>
              <p className="text-muted-foreground">
                {posts.count} {posts.count === 1 ? 'post' : 'posts'} found
              </p>
            </div>

            {/* Temporary Grid Layout (PostCard component will be created in Phase 3.2.6) */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {posts.results.map((post) => (
                <Card key={post.id} className="hover:shadow-lg transition-shadow">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-base line-clamp-2">
                      {post.title}
                    </CardTitle>
                    <CardDescription className="flex items-center gap-2">
                      <span className="text-xs">r/{post.subreddit}</span>
                      <span className="text-xs">•</span>
                      <span className="text-xs">{post.author}</span>
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    {post.content && (
                      <p className="text-sm text-muted-foreground line-clamp-3 mb-3">
                        {post.content}
                      </p>
                    )}
                    <div className="flex items-center justify-between text-xs text-muted-foreground">
                      <span className="px-2 py-1 bg-muted rounded">
                        {post.post_type}
                      </span>
                      <span>↑ {post.score}</span>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>

            {/* Pagination Info */}
            {posts.next && (
              <div className="mt-8 text-center">
                <p className="text-sm text-muted-foreground">
                  Showing {posts.results.length} of {posts.count} posts
                </p>
                <p className="text-xs text-muted-foreground mt-1">
                  Pagination will be added in Phase 3.2.6
                </p>
              </div>
            )}
          </div>
        )}

        {/* Posts Display - List View */}
        {!isLoading && !error && posts && posts.count > 0 && viewMode === 'list' && (
          <div>
            <div className="mb-6">
              <h2 className="text-2xl font-bold">
                {searchQuery ? 'Search Results' : 'Your Saved Posts'}
              </h2>
              <p className="text-muted-foreground">
                {posts.count} {posts.count === 1 ? 'post' : 'posts'} found
              </p>
            </div>

            {/* Temporary List Layout (PostsList component will be created in Phase 3.2.6) */}
            <div className="space-y-2">
              {posts.results.map((post) => (
                <Card key={post.id} className="hover:shadow-md transition-shadow">
                  <CardHeader className="py-3">
                    <div className="flex items-start gap-4">
                      <div className="flex-1">
                        <CardTitle className="text-base line-clamp-1 mb-1">
                          {post.title}
                        </CardTitle>
                        <CardDescription className="flex items-center gap-2 flex-wrap">
                          <span className="text-xs">r/{post.subreddit}</span>
                          <span className="text-xs">•</span>
                          <span className="text-xs">{post.author}</span>
                          <span className="text-xs">•</span>
                          <span className="px-1.5 py-0.5 bg-muted rounded text-xs">
                            {post.post_type}
                          </span>
                          <span className="text-xs">•</span>
                          <span className="text-xs">↑ {post.score}</span>
                        </CardDescription>
                      </div>
                    </div>
                  </CardHeader>
                </Card>
              ))}
            </div>

            {/* Pagination Info */}
            {posts.next && (
              <div className="mt-8 text-center">
                <p className="text-sm text-muted-foreground">
                  Showing {posts.results.length} of {posts.count} posts
                </p>
                <p className="text-xs text-muted-foreground mt-1">
                  Pagination will be added in Phase 3.2.6
                </p>
              </div>
            )}
          </div>
        )}
      </DashboardLayout>
    </>
  );
};

export default Dashboard;
