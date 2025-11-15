import { useQuery } from '@tanstack/react-query';
import { getUsageStats } from '@/lib/api';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Crown, FileText, Bell, Sparkles } from 'lucide-react';
import { useCreateCheckout } from '@/hooks/useSubscription';

export const UsageIndicator = () => {
  const { data: usage, isLoading, error } = useQuery({
    queryKey: ['usageStats'],
    queryFn: getUsageStats,
    staleTime: 5 * 60 * 1000, // 5 minutes
    refetchInterval: 5 * 60 * 1000, // Refetch every 5 minutes
  });

  const createCheckout = useCreateCheckout();

  const handleUpgrade = () => {
    createCheckout.mutate({
      success_url: `${window.location.origin}/checkout/success`,
      cancel_url: window.location.href, // Return to current page if cancelled
    });
  };

  if (isLoading) {
    return (
      <Card className="w-full">
        <CardHeader>
          <CardTitle className="text-sm font-medium">Usage</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-sm text-muted-foreground">Loading...</div>
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className="w-full">
        <CardHeader>
          <CardTitle className="text-sm font-medium">Usage</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-sm text-destructive">Failed to load usage stats</div>
        </CardContent>
      </Card>
    );
  }

  if (!usage) return null;

  // Determine color based on usage percentage
  const getProgressColor = (percentage: number) => {
    if (percentage >= 90) return 'bg-red-500';
    if (percentage >= 70) return 'bg-yellow-500';
    return 'bg-green-500';
  };

  const postsColor = usage.is_premium ? 'bg-purple-500' : getProgressColor(usage.posts_percentage);
  const remindersColor = usage.is_premium ? 'bg-purple-500' : getProgressColor(usage.reminders_percentage);

  return (
    <Card className="w-full">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-medium">Usage</CardTitle>
          {usage.is_premium ? (
            <Badge variant="default" className="bg-purple-600 hover:bg-purple-700">
              <Crown className="mr-1 h-3 w-3" />
              Premium
            </Badge>
          ) : (
            <Badge variant="secondary">
              Free
            </Badge>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Posts Usage */}
        <div className="space-y-2">
          <div className="flex items-center justify-between text-sm">
            <div className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-muted-foreground" />
              <span className="font-medium">Posts</span>
            </div>
            <span className="text-muted-foreground">
              {usage.is_premium ? (
                <span className="text-purple-600 font-medium">Unlimited</span>
              ) : (
                <>{usage.posts_used}/{usage.posts_limit}</>
              )}
            </span>
          </div>
          {!usage.is_premium && (
            <Progress
              value={usage.posts_percentage}
              className="h-2"
              indicatorClassName={postsColor}
            />
          )}
        </div>

        {/* Reminders Usage */}
        <div className="space-y-2">
          <div className="flex items-center justify-between text-sm">
            <div className="flex items-center gap-2">
              <Bell className="h-4 w-4 text-muted-foreground" />
              <span className="font-medium">Reminders</span>
            </div>
            <span className="text-muted-foreground">
              {usage.is_premium ? (
                <span className="text-purple-600 font-medium">Unlimited</span>
              ) : (
                <>{usage.reminders_used}/{usage.reminders_limit}</>
              )}
            </span>
          </div>
          {!usage.is_premium && (
            <Progress
              value={usage.reminders_percentage}
              className="h-2"
              indicatorClassName={remindersColor}
            />
          )}
        </div>

        {/* Warning messages and upgrade button */}
        {!usage.is_premium && (
          <>
            {(!usage.can_import_more || !usage.can_create_reminder) && (
              <div className="space-y-3 pt-2 border-t">
                {/* Warning messages */}
                <div className="space-y-1">
                  {!usage.can_import_more && (
                    <div className="text-xs text-red-600 dark:text-red-400 font-medium">
                      Post limit reached. Upgrade to continue importing.
                    </div>
                  )}
                  {!usage.can_create_reminder && (
                    <div className="text-xs text-red-600 dark:text-red-400 font-medium">
                      Reminder limit reached. Upgrade for unlimited reminders.
                    </div>
                  )}
                </div>

                {/* Upgrade button */}
                <Button
                  onClick={handleUpgrade}
                  disabled={createCheckout.isPending}
                  size="sm"
                  className="w-full bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 dark:from-purple-500 dark:to-blue-500 text-white"
                >
                  {createCheckout.isPending ? (
                    <>
                      <Sparkles className="mr-2 h-4 w-4 animate-spin" />
                      Creating checkout...
                    </>
                  ) : (
                    <>
                      <Crown className="mr-2 h-4 w-4" />
                      Upgrade to Premium
                    </>
                  )}
                </Button>
              </div>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
};
