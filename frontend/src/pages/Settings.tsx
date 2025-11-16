import { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Separator } from '@/components/ui/separator';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog';
import { Settings as SettingsIcon, ArrowLeft, Mail, Bell, CreditCard, Crown, ExternalLink, Loader2, CheckCircle2, AlertCircle, Sparkles } from 'lucide-react';
import { Link, useSearchParams } from 'react-router-dom';
import { NotificationPreferences } from '@/components/reminders';
import { useAuth } from '@/contexts/AuthContext';
import { useSubscription, useCreateCheckout, useCancelSubscription, useBillingPortal } from '@/hooks/useSubscription';

/**
 * Settings Page
 *
 * Comprehensive settings page for managing user preferences
 * - Email notifications
 * - Notification preferences
 * - Account settings (future)
 */
const Settings = () => {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [activeTab, setActiveTab] = useState('notifications');
  const { data: subscription, isLoading: subscriptionLoading } = useSubscription();
  const createCheckout = useCreateCheckout();
  const cancelSubscription = useCancelSubscription();
  const getBillingPortal = useBillingPortal();

  const handleUpgrade = () => {
    createCheckout.mutate({
      success_url: `${window.location.origin}/checkout/success`,
      cancel_url: `${window.location.origin}/settings`,
    });
  };

  // Auto-trigger upgrade if coming from pricing page
  useEffect(() => {
    const shouldAutoUpgrade = searchParams.get('upgrade') === 'true';

    if (shouldAutoUpgrade && subscription?.tier === 'FREE' && !createCheckout.isPending) {
      // Switch to subscription tab
      setActiveTab('subscription');

      // Remove the upgrade param from URL
      setSearchParams({});

      // Trigger upgrade
      createCheckout.mutate({
        success_url: `${window.location.origin}/checkout/success`,
        cancel_url: `${window.location.origin}/settings`,
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams, subscription?.tier, createCheckout.isPending]);

  const handleCancelSubscription = () => {
    cancelSubscription.mutate();
  };

  const handleManageBilling = () => {
    getBillingPortal.mutate();
  };

  const formatDate = (dateString: string | null) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 sticky top-0 z-10">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center gap-4">
            <Link to="/dashboard">
              <Button variant="ghost" size="icon">
                <ArrowLeft className="h-5 w-5" />
              </Button>
            </Link>
            <div>
              <h1 className="text-2xl font-bold flex items-center gap-2">
                <SettingsIcon className="h-6 w-6" />
                Settings
              </h1>
              <p className="text-sm text-muted-foreground">
                Manage your account preferences
              </p>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8 max-w-4xl">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="notifications">
              <Bell className="h-4 w-4 mr-2" />
              Notifications
            </TabsTrigger>
            <TabsTrigger value="subscription">
              <CreditCard className="h-4 w-4 mr-2" />
              Subscription
            </TabsTrigger>
            <TabsTrigger value="account">
              <SettingsIcon className="h-4 w-4 mr-2" />
              Account
            </TabsTrigger>
          </TabsList>

          {/* Subscription Tab */}
          <TabsContent value="subscription" className="space-y-6">
            {subscriptionLoading ? (
              <Card>
                <CardContent className="flex items-center justify-center py-12">
                  <Loader2 className="w-8 h-8 animate-spin text-muted-foreground" />
                </CardContent>
              </Card>
            ) : (
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle>Current Plan</CardTitle>
                      <CardDescription>
                        {subscription?.tier === 'PREMIUM'
                          ? 'You have full access to all features'
                          : 'Upgrade to unlock unlimited access'}
                      </CardDescription>
                    </div>
                    <Badge
                      variant={subscription?.tier === 'PREMIUM' ? 'default' : 'secondary'}
                      className="text-base px-4 py-1.5"
                    >
                      {subscription?.tier === 'PREMIUM' && (
                        <Crown className="w-4 h-4 mr-1.5 text-yellow-500" />
                      )}
                      {subscription?.tier}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent className="space-y-6">
                  {/* Usage Stats */}
                  <div className="space-y-4">
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span className="font-medium">Posts</span>
                        <span className="text-muted-foreground">
                          {subscription?.posts_count} /{' '}
                          {subscription?.posts_limit === -1
                            ? 'Unlimited'
                            : subscription?.posts_limit}
                        </span>
                      </div>
                      {subscription?.tier === 'FREE' && subscription?.posts_limit !== -1 && (
                        <Progress
                          value={
                            ((subscription.posts_count || 0) / (subscription.posts_limit || 1)) * 100
                          }
                          className="h-2"
                        />
                      )}
                    </div>

                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span className="font-medium">Reminders</span>
                        <span className="text-muted-foreground">
                          {subscription?.reminders_count} /{' '}
                          {subscription?.reminders_limit === -1
                            ? 'Unlimited'
                            : subscription?.reminders_limit}
                        </span>
                      </div>
                      {subscription?.tier === 'FREE' &&
                        subscription?.reminders_limit !== -1 && (
                          <Progress
                            value={
                              ((subscription.reminders_count || 0) / (subscription.reminders_limit || 1)) *
                              100
                            }
                            className="h-2"
                          />
                        )}
                    </div>
                  </div>

                  <Separator />

                  {/* Upgrade/Manage buttons */}
                  {subscription?.tier === 'FREE' ? (
                    <div className="space-y-4">
                      <div className="bg-gradient-to-br from-purple-50 to-blue-50 dark:from-purple-900/20 dark:to-blue-900/20 rounded-lg p-4 space-y-3">
                        <div className="flex items-center gap-2">
                          <Sparkles className="w-5 h-5 text-purple-600 dark:text-purple-400" />
                          <h4 className="font-semibold">Premium Benefits</h4>
                        </div>
                        <ul className="space-y-2 text-sm">
                          <li className="flex items-center gap-2">
                            <CheckCircle2 className="w-4 h-4 text-green-600 dark:text-green-400 flex-shrink-0" />
                            Unlimited posts and reminders
                          </li>
                          <li className="flex items-center gap-2">
                            <CheckCircle2 className="w-4 h-4 text-green-600 dark:text-green-400 flex-shrink-0" />
                            Priority support
                          </li>
                          <li className="flex items-center gap-2">
                            <CheckCircle2 className="w-4 h-4 text-green-600 dark:text-green-400 flex-shrink-0" />
                            Early access to new features
                          </li>
                        </ul>
                      </div>

                      <Button
                        onClick={handleUpgrade}
                        disabled={createCheckout.isPending}
                        className="w-full bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 dark:from-purple-500 dark:to-blue-500"
                        size="lg"
                      >
                        {createCheckout.isPending ? (
                          <>
                            <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                            Creating checkout...
                          </>
                        ) : (
                          <>
                            <Crown className="w-4 h-4 mr-2" />
                            Upgrade to Premium
                          </>
                        )}
                      </Button>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {/* Billing info */}
                      {subscription?.current_period_end && (
                        <div className="bg-muted rounded-lg p-4 space-y-2">
                          <div className="flex items-center justify-between text-sm">
                            <span className="font-medium">Status</span>
                            <Badge
                              variant={
                                subscription.subscription_status === 'ACTIVE'
                                  ? 'default'
                                  : subscription.subscription_status === 'CANCELLED'
                                    ? 'destructive'
                                    : 'secondary'
                              }
                            >
                              {subscription.subscription_status}
                            </Badge>
                          </div>
                          <div className="flex items-center justify-between text-sm">
                            <span className="font-medium">Next Billing</span>
                            <span className="text-muted-foreground">
                              {formatDate(subscription.current_period_end)}
                            </span>
                          </div>
                          {subscription.cancel_at_period_end && (
                            <div className="flex items-center gap-2 text-sm text-orange-600 dark:text-orange-400 mt-2">
                              <AlertCircle className="w-4 h-4" />
                              <span>
                                Your subscription will end on{' '}
                                {formatDate(subscription.current_period_end)}
                              </span>
                            </div>
                          )}
                        </div>
                      )}

                      {/* Action buttons */}
                      <div className="space-y-2">
                        <Button
                          onClick={handleManageBilling}
                          disabled={getBillingPortal.isPending}
                          variant="outline"
                          className="w-full"
                          size="lg"
                        >
                          {getBillingPortal.isPending ? (
                            <>
                              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                              Opening portal...
                            </>
                          ) : (
                            <>
                              <ExternalLink className="w-4 h-4 mr-2" />
                              Manage Billing
                            </>
                          )}
                        </Button>

                        {!subscription?.cancel_at_period_end && (
                          <AlertDialog>
                            <AlertDialogTrigger asChild>
                              <Button
                                variant="ghost"
                                className="w-full text-destructive hover:text-destructive hover:bg-destructive/10"
                                disabled={cancelSubscription.isPending}
                              >
                                Cancel Subscription
                              </Button>
                            </AlertDialogTrigger>
                            <AlertDialogContent>
                              <AlertDialogHeader>
                                <AlertDialogTitle>
                                  Are you sure you want to cancel?
                                </AlertDialogTitle>
                                <AlertDialogDescription>
                                  Your Premium subscription will remain active until{' '}
                                  {formatDate(subscription?.current_period_end || null)}.
                                  After that, your account will revert to the Free tier with
                                  limited features.
                                </AlertDialogDescription>
                              </AlertDialogHeader>
                              <AlertDialogFooter>
                                <AlertDialogCancel>Keep Premium</AlertDialogCancel>
                                <AlertDialogAction
                                  onClick={handleCancelSubscription}
                                  className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                                >
                                  {cancelSubscription.isPending ? (
                                    <>
                                      <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                                      Canceling...
                                    </>
                                  ) : (
                                    'Yes, Cancel'
                                  )}
                                </AlertDialogAction>
                              </AlertDialogFooter>
                            </AlertDialogContent>
                          </AlertDialog>
                        )}
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* Notifications Tab */}
          <TabsContent value="notifications" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Mail className="h-5 w-5" />
                  Email Notifications
                </CardTitle>
                <CardDescription>
                  Configure how you want to receive reminder notifications
                </CardDescription>
              </CardHeader>
              <CardContent>
                <NotificationPreferences />
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Bell className="h-5 w-5" />
                  In-App Notifications
                </CardTitle>
                <CardDescription>
                  Manage your in-app notification preferences
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="space-y-0.5">
                      <div className="text-sm font-medium">Show notification badge</div>
                      <div className="text-sm text-muted-foreground">
                        Display unread count on the bell icon
                      </div>
                    </div>
                    <div className="text-sm text-muted-foreground">Always on</div>
                  </div>
                  <div className="flex items-center justify-between">
                    <div className="space-y-0.5">
                      <div className="text-sm font-medium">Notification panel</div>
                      <div className="text-sm text-muted-foreground">
                        Show triggered reminders in dropdown panel
                      </div>
                    </div>
                    <div className="text-sm text-muted-foreground">Always on</div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Account Tab */}
          <TabsContent value="account" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Account Information</CardTitle>
                <CardDescription>
                  Your Reddit account details
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="text-sm font-medium text-muted-foreground">Username</div>
                  <div className="sm:col-span-2 text-sm">{user?.username}</div>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="text-sm font-medium text-muted-foreground">Reddit ID</div>
                  <div className="sm:col-span-2 text-xs font-mono">{user?.reddit_id}</div>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="text-sm font-medium text-muted-foreground">
                    Email
                  </div>
                  <div className="sm:col-span-2 text-sm">
                    <div className="flex items-center gap-2">
                      {user?.email || (
                        <span className="text-muted-foreground italic">Not configured</span>
                      )}
                      {user?.email_verified ? (
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-green-800">
                          Verified
                        </span>
                      ) : user?.email ? (
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-yellow-100 text-yellow-800">
                          Unverified
                        </span>
                      ) : null}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Connected Accounts</CardTitle>
                <CardDescription>
                  Manage your connected social accounts
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-full bg-orange-500 flex items-center justify-center">
                      <span className="text-white font-bold">R</span>
                    </div>
                    <div>
                      <div className="text-sm font-medium">Reddit</div>
                      <div className="text-sm text-muted-foreground">Connected as u/{user?.username}</div>
                    </div>
                  </div>
                  <div className="px-3 py-1 rounded-full bg-green-100 text-green-700 text-xs font-medium">
                    Connected
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="border-destructive/50">
              <CardHeader>
                <CardTitle className="text-destructive">Danger Zone</CardTitle>
                <CardDescription>
                  Irreversible actions that affect your account
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div className="space-y-0.5">
                    <div className="text-sm font-medium">Delete all data</div>
                    <div className="text-sm text-muted-foreground">
                      Permanently delete all saved posts, reminders, and tags
                    </div>
                  </div>
                  <Button variant="destructive" size="sm" disabled>
                    Delete All
                  </Button>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </main>
    </div>
  );
};

export default Settings;
