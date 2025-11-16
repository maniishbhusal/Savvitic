import { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { RefreshCw } from 'lucide-react';
import { toast } from 'sonner';
import { useSyncPosts, useImportStatus } from '@/hooks/usePosts';
import { useQueryClient } from '@tanstack/react-query';
import { formatDistanceToNow } from 'date-fns';
import { useAuth } from '@/contexts/AuthContext';

interface SyncButtonProps {
  variant?: 'default' | 'ghost' | 'outline';
  size?: 'default' | 'sm' | 'lg' | 'icon';
  showLabel?: boolean;
}

const SyncButton = ({ variant = 'ghost', size = 'sm', showLabel = true }: SyncButtonProps) => {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const syncPosts = useSyncPosts();
  const [jobId, setJobId] = useState<number | null>(null);

  // Poll for import status if we have an active job
  const { data: importStatus } = useImportStatus(
    jobId !== null, // enabled
    1000 // pollingInterval - poll every second while syncing
  );

  // Handle sync completion
  useEffect(() => {
    if (importStatus && jobId !== null) {
      if (importStatus.status === 'COMPLETED') {
        // Calculate new posts count (processed - failed)
        const newPostsCount = importStatus.processed_items - importStatus.failed_items;

        // Show success message
        if (newPostsCount > 0) {
          toast.success(`Synced ${newPostsCount} new post${newPostsCount === 1 ? '' : 's'}!`);
        } else {
          toast.success("You're all caught up!", {
            description: "No new posts to sync",
          });
        }

        // Invalidate queries to refresh the UI
        queryClient.invalidateQueries({ queryKey: ['posts'] });
        queryClient.invalidateQueries({ queryKey: ['usage'] });

        // Clear job ID
        setJobId(null);
      } else if (importStatus.status === 'FAILED') {
        toast.error('Sync failed', {
          description: importStatus.error_message || 'Please try again',
        });
        setJobId(null);
      }
    }
  }, [importStatus, jobId, queryClient]);

  const handleSync = () => {
    syncPosts.mutate(undefined, {
      onSuccess: (data) => {
        setJobId(data.job_id);
        toast.info('Syncing new posts...', {
          description: 'This may take a moment',
        });
      },
      onError: (error: Error) => {
        const apiError = error as { response?: { data?: { code?: string; error?: string } } };
        const errorCode = apiError.response?.data?.code;
        const errorMessage = apiError.response?.data?.error || 'Failed to start sync';

        if (errorCode === 'IMPORT_IN_PROGRESS') {
          toast.info('Sync already in progress', {
            description: 'Please wait for the current sync to complete',
          });
        } else if (errorCode === 'USAGE_LIMIT_EXCEEDED') {
          toast.error('Import limit reached', {
            description: 'Upgrade to Premium for unlimited posts',
            action: {
              label: 'Upgrade',
              onClick: () => window.location.href = '/settings?upgrade=true',
            },
          });
        } else {
          toast.error('Sync failed', {
            description: errorMessage,
          });
        }
      },
    });
  };

  const isSyncing = syncPosts.isPending || (jobId !== null && importStatus?.status === 'IN_PROGRESS');

  // Get last sync time from user if available
  const lastSyncText = user?.last_import_completed_at
    ? `Last synced ${formatDistanceToNow(new Date(user.last_import_completed_at), { addSuffix: true })}`
    : null;

  return (
    <Button
      variant={variant}
      size={size}
      onClick={handleSync}
      disabled={isSyncing}
      title={lastSyncText || 'Sync new posts from Reddit'}
    >
      <RefreshCw className={`w-4 h-4 ${isSyncing ? 'animate-spin' : ''} ${showLabel ? 'sm:mr-2' : ''}`} />
      {showLabel && (
        <span className="hidden sm:inline">
          {isSyncing ? 'Syncing...' : 'Sync'}
        </span>
      )}
    </Button>
  );
};

export default SyncButton;
