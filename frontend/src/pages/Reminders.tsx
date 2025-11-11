import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Bell, Plus, ArrowLeft, AlertCircle, Loader2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  RemindersList,
  EmailCollectionModal,
  shouldShowEmailPrompt,
} from '@/components/reminders';
import { useReminders, useHasReminders } from '@/hooks/useReminders';
import type { ReminderFilter } from '@/lib/api';

/**
 * Reminders Page
 *
 * Full-page view for managing all reminders
 * - Header with "Your Reminders" title and "Create Reminder" button
 * - Usage indicator for FREE tier users
 * - Tabs for filtering: Upcoming / Triggered / All
 * - RemindersList component displaying reminders
 * - Empty state when no reminders exist
 * - Progressive email collection modal
 */
const Reminders = () => {
  const [activeTab, setActiveTab] = useState<ReminderFilter>('upcoming');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [emailModalOpen, setEmailModalOpen] = useState(false);

  const { hasReminders, isLoading: isCheckingReminders } = useHasReminders();
  const { data: remindersData, isLoading, error } = useReminders(activeTab, 100, 0);

  const reminders = remindersData?.results || [];
  const totalCount = remindersData?.count || 0;

  const handleCreateReminder = () => {
    // Check if we should show email collection modal
    if (shouldShowEmailPrompt() && hasReminders) {
      setEmailModalOpen(true);
    }
    setCreateDialogOpen(true);
  };

  const handleEditReminder = (reminderId: number) => {
    // TODO: Implement edit functionality
    // For now, this is handled within RemindersList component
    console.log('Edit reminder:', reminderId);
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 sticky top-0 z-10">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <Link to="/dashboard">
                <Button variant="ghost" size="icon">
                  <ArrowLeft className="h-5 w-5" />
                </Button>
              </Link>
              <div>
                <h1 className="text-2xl font-bold flex items-center gap-2">
                  <Bell className="h-6 w-6" />
                  Your Reminders
                </h1>
                <p className="text-sm text-muted-foreground">
                  Manage reminders for your saved posts
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              {/* Create Reminder Button */}
              <Button onClick={handleCreateReminder} disabled={!hasReminders && isCheckingReminders}>
                <Plus className="mr-2 h-4 w-4" />
                <span className="hidden sm:inline">Create Reminder</span>
                <span className="sm:hidden">Create</span>
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        {/* Error State */}
        {error && (
          <Alert variant="destructive" className="mb-6">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              Failed to load reminders. Please try refreshing the page.
            </AlertDescription>
          </Alert>
        )}

        {/* Loading State */}
        {isLoading && !error && (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            <span className="ml-3 text-muted-foreground">Loading reminders...</span>
          </div>
        )}

        {/* Empty State - No Reminders Yet */}
        {!isLoading && !error && !hasReminders && (
          <div className="flex flex-col items-center justify-center py-12 text-center">
            <div className="rounded-full bg-muted p-6 mb-4">
              <Bell className="h-12 w-12 text-muted-foreground" />
            </div>
            <h2 className="text-2xl font-semibold mb-2">No reminders yet</h2>
            <p className="text-muted-foreground mb-6 max-w-md">
              Create reminders for your saved posts to get notified at the perfect time.
              Never miss important content again!
            </p>
            <Button onClick={handleCreateReminder} size="lg">
              <Plus className="mr-2 h-5 w-5" />
              Create Your First Reminder
            </Button>
          </div>
        )}

        {/* Reminders List with Tabs */}
        {!isLoading && !error && hasReminders && (
          <Tabs value={activeTab} onValueChange={(value) => setActiveTab(value as ReminderFilter)}>
            <TabsList className="mb-6">
              <TabsTrigger value="upcoming">
                Upcoming
                {activeTab === 'upcoming' && totalCount > 0 && (
                  <span className="ml-2 rounded-full bg-primary/20 px-2 py-0.5 text-xs">
                    {totalCount}
                  </span>
                )}
              </TabsTrigger>
              <TabsTrigger value="triggered">
                Triggered
                {activeTab === 'triggered' && totalCount > 0 && (
                  <span className="ml-2 rounded-full bg-primary/20 px-2 py-0.5 text-xs">
                    {totalCount}
                  </span>
                )}
              </TabsTrigger>
              <TabsTrigger value="all">
                All
                {activeTab === 'all' && totalCount > 0 && (
                  <span className="ml-2 rounded-full bg-primary/20 px-2 py-0.5 text-xs">
                    {totalCount}
                  </span>
                )}
              </TabsTrigger>
            </TabsList>

            <TabsContent value={activeTab}>
              {reminders.length > 0 ? (
                <RemindersList onEditReminder={handleEditReminder} />
              ) : (
                <div className="flex flex-col items-center justify-center py-12 text-center">
                  <div className="rounded-full bg-muted p-6 mb-4">
                    <Bell className="h-12 w-12 text-muted-foreground" />
                  </div>
                  <h3 className="text-xl font-semibold mb-2">
                    No {activeTab} reminders
                  </h3>
                  <p className="text-muted-foreground mb-6 max-w-md">
                    {activeTab === 'upcoming' && "You don't have any upcoming reminders."}
                    {activeTab === 'triggered' && "No reminders have been triggered yet."}
                    {activeTab === 'all' && "You haven't created any reminders yet."}
                  </p>
                  {activeTab !== 'triggered' && (
                    <Button onClick={handleCreateReminder}>
                      <Plus className="mr-2 h-4 w-4" />
                      Create Reminder
                    </Button>
                  )}
                </div>
              )}
            </TabsContent>
          </Tabs>
        )}
      </main>

      {/* Create Reminder Dialog - Note: Requires post selection */}
      {/* This dialog is shown from PostDetail component, not standalone */}
      {/* TODO: Add functionality to create reminders from existing posts */}

      {/* Email Collection Modal */}
      <EmailCollectionModal
        open={emailModalOpen}
        onOpenChange={setEmailModalOpen}
        triggerAfterFirstReminder={true}
      />
    </div>
  );
};

export default Reminders;
