import { useEffect } from 'react';
import { useImportStatus } from '@/hooks/usePosts';
import { Progress } from '@/components/ui/progress';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { CheckCircle2, AlertCircle, Loader2, Clock } from 'lucide-react';
import { cn } from '@/lib/utils';

interface ImportProgressProps {
  /** Whether to show the progress component */
  show: boolean;
  /** Callback when import completes successfully */
  onComplete?: () => void;
  /** Callback when import fails */
  onError?: (error: string) => void;
  /** Custom polling interval in milliseconds (default: 3000) */
  pollingInterval?: number;
  /** Whether to show as a card (default: true) */
  asCard?: boolean;
  /** Custom class name */
  className?: string;
}

/**
 * ImportProgress Component
 *
 * Displays real-time import progress with polling updates
 * Shows progress bar, status, estimated time, and handles completion/errors
 *
 * @example
 * ```tsx
 * const [showProgress, setShowProgress] = useState(false);
 *
 * <ImportProgress
 *   show={showProgress}
 *   onComplete={() => {
 *     toast.success('Import completed!');
 *     setShowProgress(false);
 *   }}
 * />
 * ```
 */
export const ImportProgress = ({
  show,
  onComplete,
  onError,
  pollingInterval = 3000,
  asCard = true,
  className,
}: ImportProgressProps) => {
  const { data: importStatus, isLoading, error } = useImportStatus(
    show, // Only poll when show is true
    pollingInterval
  );

  // Handle completion
  useEffect(() => {
    if (!importStatus) return;

    if (importStatus.status === 'COMPLETED' && onComplete) {
      onComplete();
    }

    if (importStatus.status === 'FAILED' && onError && importStatus.error_message) {
      onError(importStatus.error_message);
    }
  }, [importStatus?.status, onComplete, onError, importStatus?.error_message]);

  if (!show) return null;

  if (isLoading && !importStatus) {
    return (
      <div className={cn('flex items-center justify-center p-8', className)}>
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
        <span className="ml-2 text-sm text-muted-foreground">Loading import status...</span>
      </div>
    );
  }

  if (error) {
    return (
      <Alert variant="destructive" className={className}>
        <AlertCircle className="h-4 w-4" />
        <AlertDescription>
          Failed to fetch import status. Please refresh the page.
        </AlertDescription>
      </Alert>
    );
  }

  if (!importStatus) return null;

  const { status, progress_percentage, processed_items, total_items, estimated_time_remaining } = importStatus;

  const formatEstimatedTime = (seconds: number | null): string => {
    if (!seconds) return 'Calculating...';

    if (seconds < 60) return `${Math.ceil(seconds)}s`;

    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = Math.ceil(seconds % 60);

    if (minutes < 60) {
      return remainingSeconds > 0
        ? `${minutes}m ${remainingSeconds}s`
        : `${minutes}m`;
    }

    const hours = Math.floor(minutes / 60);
    const remainingMinutes = minutes % 60;
    return remainingMinutes > 0
      ? `${hours}h ${remainingMinutes}m`
      : `${hours}h`;
  };

  const getStatusIcon = () => {
    switch (status) {
      case 'COMPLETED':
        return <CheckCircle2 className="h-5 w-5 text-green-500" />;
      case 'FAILED':
        return <AlertCircle className="h-5 w-5 text-destructive" />;
      case 'IN_PROGRESS':
      case 'PENDING':
        return <Loader2 className="h-5 w-5 animate-spin text-primary" />;
      default:
        return null;
    }
  };

  const getStatusText = () => {
    switch (status) {
      case 'PENDING':
        return 'Import starting...';
      case 'IN_PROGRESS':
        return total_items > 0
          ? `Importing... ${processed_items.toLocaleString()} / ${total_items.toLocaleString()} posts`
          : 'Fetching your saved posts...';
      case 'COMPLETED':
        return `Successfully imported ${processed_items.toLocaleString()} posts!`;
      case 'FAILED':
        return 'Import failed';
      default:
        return 'Unknown status';
    }
  };

  const getStatusColor = () => {
    switch (status) {
      case 'COMPLETED':
        return 'text-green-600 dark:text-green-400';
      case 'FAILED':
        return 'text-destructive';
      case 'IN_PROGRESS':
      case 'PENDING':
        return 'text-primary';
      default:
        return 'text-muted-foreground';
    }
  };

  const content = (
    <>
      {/* Status Header */}
      <div className="flex items-center gap-2 mb-4">
        {getStatusIcon()}
        <span className={cn('font-medium', getStatusColor())}>
          {getStatusText()}
        </span>
      </div>

      {/* Progress Bar */}
      {(status === 'IN_PROGRESS' || status === 'PENDING') && (
        <div className="space-y-2">
          <Progress value={progress_percentage} className="h-2" />
          <div className="flex items-center justify-between text-sm text-muted-foreground">
            <span>{progress_percentage}% complete</span>
            {estimated_time_remaining && (
              <div className="flex items-center gap-1">
                <Clock className="h-3 w-3" />
                <span>{formatEstimatedTime(estimated_time_remaining)} remaining</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Completed State */}
      {status === 'COMPLETED' && (
        <Alert className="bg-green-50 dark:bg-green-950 border-green-200 dark:border-green-800">
          <CheckCircle2 className="h-4 w-4 text-green-600 dark:text-green-400" />
          <AlertDescription className="text-green-800 dark:text-green-300">
            Your Reddit saved posts are now available in your dashboard!
          </AlertDescription>
        </Alert>
      )}

      {/* Failed State */}
      {status === 'FAILED' && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            {importStatus.error_message || 'An error occurred during import. Please try again.'}
          </AlertDescription>
        </Alert>
      )}

      {/* Info for long imports */}
      {status === 'IN_PROGRESS' && total_items > 100 && (
        <div className="mt-4 p-3 bg-muted rounded-md">
          <p className="text-xs text-muted-foreground">
            <strong>Note:</strong> Large imports may take several minutes due to Reddit API rate limits.
            You can safely close this window - the import will continue in the background.
          </p>
        </div>
      )}
    </>
  );

  if (!asCard) {
    return <div className={className}>{content}</div>;
  }

  return (
    <Card className={className}>
      <CardHeader>
        <CardTitle>Import Progress</CardTitle>
        <CardDescription>
          {status === 'IN_PROGRESS' || status === 'PENDING'
            ? 'We\'re fetching your saved posts from Reddit'
            : status === 'COMPLETED'
            ? 'Import completed successfully'
            : 'Import encountered an error'}
        </CardDescription>
      </CardHeader>
      <CardContent>{content}</CardContent>
    </Card>
  );
};

/**
 * Compact version of ImportProgress for inline display
 */
export const ImportProgressCompact = ({
  show,
  onComplete,
  className,
}: Pick<ImportProgressProps, 'show' | 'onComplete' | 'className'>) => {
  return (
    <ImportProgress
      show={show}
      onComplete={onComplete}
      asCard={false}
      className={className}
    />
  );
};
