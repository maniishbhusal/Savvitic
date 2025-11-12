import { useParams, useNavigate } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { ArrowLeft, AlertCircle, Loader2, LogOut } from 'lucide-react';
import { PostDetail, DashboardLayout } from '@/components/posts';
import { NotificationBell } from '@/components/reminders';
import { useAuth } from '@/contexts/AuthContext';
import { usePost } from '@/hooks/usePosts';

/**
 * PostDetailPage - Full page view for a single post
 * Accessible via /dashboard/posts/:id
 * Shows post details in a modal with ability to edit notes, manage tags, and set reminders
 */
const PostDetailPage = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const postId = parseInt(id || '0', 10);

  const [modalOpen, setModalOpen] = useState(false);

  // Fetch post details using existing hook
  const { data: post, isLoading, error } = usePost(postId);

  // Open modal when post is loaded
  useEffect(() => {
    if (post) {
      setModalOpen(true);
    }
  }, [post]);

  const handleClose = () => {
    setModalOpen(false);
    // Navigate back after modal close animation
    setTimeout(() => navigate('/dashboard'), 200);
  };

  const handleDeleteSuccess = () => {
    setModalOpen(false);
    setTimeout(() => navigate('/dashboard'), 200);
  };

  // Header actions
  const headerActions = (
    <div className="flex items-center gap-2">
      <NotificationBell />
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
    <DashboardLayout
      showUsageIndicator={false}
      headerActions={headerActions}
    >
      <div className="max-w-4xl mx-auto py-8">
        {/* Back Button */}
        <Button variant="ghost" size="sm" onClick={() => navigate('/dashboard')} className="mb-6">
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Dashboard
        </Button>

        {/* Loading State */}
        {isLoading && (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            <span className="ml-3 text-muted-foreground">Loading post...</span>
          </div>
        )}

        {/* Error State */}
        {error && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              Failed to load post. The post may not exist or you don't have permission to view it.
            </AlertDescription>
            <Button
              variant="outline"
              size="sm"
              className="mt-4"
              onClick={() => navigate('/dashboard')}
            >
              Return to Dashboard
            </Button>
          </Alert>
        )}

        {/* Post Detail Modal */}
        {post && (
          <PostDetail
            post={post}
            open={modalOpen}
            onClose={handleClose}
            onDeleteSuccess={handleDeleteSuccess}
          />
        )}
      </div>
    </DashboardLayout>
  );
};

export default PostDetailPage;
