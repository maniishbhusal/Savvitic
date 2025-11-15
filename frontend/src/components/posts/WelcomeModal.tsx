import { useState } from 'react';
import { useImportPosts, useHasPosts } from '@/hooks/usePosts';
import { getUsageStats } from '@/lib/api';
import { useQuery } from '@tanstack/react-query';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { ImportProgress } from './ImportProgress';
import {
  Bookmark,
  Clock,
  Zap,
  AlertCircle,
  Sparkles,
  TrendingUp
} from 'lucide-react';

interface WelcomeModalProps {
  /** Whether to force show the modal (for testing) */
  forceShow?: boolean;
  /** Callback when modal is closed */
  onClose?: () => void;
  /** Callback when import starts */
  onImportStart?: () => void;
  /** Callback when import completes */
  onImportComplete?: () => void;
}

/**
 * WelcomeModal Component
 *
 * Shows on first login to welcome users and guide them to import their Reddit saves
 * Only displays if user has no posts yet (posts_count === 0)
 *
 * Features:
 * - Checks subscription usage to show available limits
 * - Estimates import time based on Reddit API constraints
 * - Triggers import and shows live progress
 * - Handles subscription limit errors gracefully
 *
 * @example
 * ```tsx
 * // In your Dashboard or App component
 * <WelcomeModal
 *   onImportComplete={() => {
 *     toast.success('Welcome to Savvitic!');
 *     // Redirect to posts page or refresh
 *   }}
 * />
 * ```
 */
export const WelcomeModal = ({
  forceShow = false,
  onClose,
  onImportStart,
  onImportComplete,
}: WelcomeModalProps) => {
  const [isOpen, setIsOpen] = useState(true);
  const [showProgress, setShowProgress] = useState(false);

  const { hasPosts, isLoading: isCheckingPosts } = useHasPosts();
  const { data: usageStats } = useQuery({
    queryKey: ['usage'],
    queryFn: getUsageStats,
  });

  const importMutation = useImportPosts();

  // Don't show modal if user already has posts (unless forced for testing)
  const shouldShow = forceShow || (!isCheckingPosts && !hasPosts);

  if (!shouldShow || !isOpen) return null;

  const handleClose = () => {
    setIsOpen(false);
    onClose?.();
  };

  const handleStartImport = () => {
    if (!usageStats?.can_import_more) {
      return; // Button should be disabled, but double-check
    }

    importMutation.mutate(undefined, {
      onSuccess: () => {
        setShowProgress(true);
        onImportStart?.();
      },
      onError: (error: any) => {
        console.error('Import failed:', error);
        // Error will be shown in the UI via importMutation.error
      },
    });
  };

  const handleImportComplete = () => {
    setShowProgress(false);
    handleClose();
    onImportComplete?.();
  };

  // Calculate estimated time (1 request per second, 100 posts per request)
  const estimateImportTime = () => {
    if (!usageStats) return 'a few minutes';

    const postsLimit = usageStats.posts_limit === -1 ? 1000 : usageStats.posts_limit;
    const estimatedRequests = Math.ceil(postsLimit / 100);
    const estimatedSeconds = estimatedRequests * 1; // 1 second per request minimum

    if (estimatedSeconds < 60) return `${estimatedSeconds} seconds`;
    const minutes = Math.ceil(estimatedSeconds / 60);
    return `${minutes} ${minutes === 1 ? 'minute' : 'minutes'}`;
  };

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="sm:max-w-[600px]">
        {/* Show progress if import has started */}
        {showProgress ? (
          <div className="py-4">
            <ImportProgress
              show={showProgress}
              onComplete={handleImportComplete}
              asCard={false}
            />
          </div>
        ) : (
          <>
            <DialogHeader>
              <div className="flex items-center gap-2 mb-2">
                <div className="p-2 bg-primary/10 rounded-lg">
                  <Sparkles className="h-6 w-6 text-primary" />
                </div>
                <DialogTitle className="text-2xl">Welcome to Savvitic!</DialogTitle>
              </div>
              <DialogDescription className="text-base">
                Import your Reddit saved posts to get started
              </DialogDescription>
            </DialogHeader>

            <div className="space-y-4 py-4">
              {/* Key Features */}
              <div className="grid gap-3">
                <div className="flex items-start gap-3 p-3 bg-muted rounded-lg">
                  <Bookmark className="h-5 w-5 text-primary mt-0.5" />
                  <div>
                    <h4 className="font-medium text-sm">Import Your Saves</h4>
                    <p className="text-sm text-muted-foreground">
                      Bring in all your Reddit saved posts in one place
                    </p>
                  </div>
                </div>

                <div className="flex items-start gap-3 p-3 bg-muted rounded-lg">
                  <Zap className="h-5 w-5 text-primary mt-0.5" />
                  <div>
                    <h4 className="font-medium text-sm">Search & Filter</h4>
                    <p className="text-sm text-muted-foreground">
                      Quickly find posts by subreddit, type, or keywords
                    </p>
                  </div>
                </div>

                <div className="flex items-start gap-3 p-3 bg-muted rounded-lg">
                  <TrendingUp className="h-5 w-5 text-primary mt-0.5" />
                  <div>
                    <h4 className="font-medium text-sm">Organize with Tags</h4>
                    <p className="text-sm text-muted-foreground">
                      Add custom tags and notes to keep everything organized
                    </p>
                  </div>
                </div>
              </div>

              {/* Import Info */}
              <div className="space-y-2 pt-2">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Available posts:</span>
                  <span className="font-medium">
                    {usageStats?.posts_limit === -1
                      ? 'Unlimited'
                      : `${usageStats?.posts_limit || 0} posts`}
                  </span>
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Estimated time:</span>
                  <div className="flex items-center gap-1.5">
                    <Clock className="h-3.5 w-3.5 text-muted-foreground" />
                    <span className="font-medium">{estimateImportTime()}</span>
                  </div>
                </div>
              </div>

              {/* Subscription Limit Warning */}
              {!usageStats?.can_import_more && (
                <Alert variant="destructive">
                  <AlertCircle className="h-4 w-4" />
                  <AlertDescription>
                    You've reached your import limit. Upgrade to Premium for unlimited posts.
                  </AlertDescription>
                </Alert>
              )}

              {/* Import Error */}
              {importMutation.isError && (
                <Alert variant="destructive">
                  <AlertCircle className="h-4 w-4" />
                  <AlertDescription>
                    {(() => {
                      const error = importMutation.error as any;
                      if (error?.response?.data?.code === 'EMAIL_VERIFICATION_REQUIRED') {
                        return (
                          <>
                            {error.response.data.error}{' '}
                            <a href="/settings" className="underline font-medium">
                              Verify your email in Settings
                            </a>
                          </>
                        );
                      }
                      if (error?.response?.data?.error) {
                        return error.response.data.error;
                      }
                      if (error instanceof Error) {
                        return error.message;
                      }
                      return 'Failed to start import. Please try again.';
                    })()}
                  </AlertDescription>
                </Alert>
              )}

              {/* Info Note */}
              <div className="p-3 bg-blue-50 dark:bg-blue-950 border border-blue-200 dark:border-blue-800 rounded-md">
                <p className="text-xs text-blue-800 dark:text-blue-300">
                  <strong>Note:</strong> The import runs in the background. You can close this
                  window and continue using Savvitic while your posts are being imported.
                </p>
              </div>
            </div>

            <DialogFooter className="gap-2 sm:gap-0">
              <Button
                variant="outline"
                onClick={handleClose}
                disabled={importMutation.isPending}
              >
                Skip for Now
              </Button>
              <Button
                onClick={handleStartImport}
                disabled={
                  importMutation.isPending ||
                  !usageStats?.can_import_more ||
                  isCheckingPosts
                }
                className="gap-2"
              >
                {importMutation.isPending ? (
                  <>
                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
                    Starting Import...
                  </>
                ) : (
                  <>
                    <Bookmark className="h-4 w-4" />
                    Start Import
                  </>
                )}
              </Button>
            </DialogFooter>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
};

/**
 * Hook to manage WelcomeModal visibility
 * Useful for programmatically controlling the modal
 *
 * @example
 * ```tsx
 * const { showWelcome, setShowWelcome } = useWelcomeModal();
 *
 * return (
 *   <>
 *     <Button onClick={() => setShowWelcome(true)}>
 *       Show Welcome
 *     </Button>
 *     <WelcomeModal forceShow={showWelcome} onClose={() => setShowWelcome(false)} />
 *   </>
 * );
 * ```
 */
export const useWelcomeModal = () => {
  const [showWelcome, setShowWelcome] = useState(false);
  return { showWelcome, setShowWelcome };
};
