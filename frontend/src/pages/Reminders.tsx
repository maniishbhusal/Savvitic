import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Bell, Plus, ArrowLeft, AlertCircle, Loader2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  RemindersList,
  EmailCollectionModal,
  CreateReminderFromList,
  CreateReminderDialog,
} from '@/components/reminders';
import { useReminders, useHasReminders } from '@/hooks/useReminders';
import { useAuth } from '@/contexts/AuthContext';
import type { ReminderFilter, Reminder } from '@/lib/api';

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
  const [emailModalOpen, setEmailModalOpen] = useState(false);
  const [createReminderOpen, setCreateReminderOpen] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [editingReminder, setEditingReminder] = useState<Reminder | null>(null);

  const { user } = useAuth();
  const { hasReminders, isLoading: isCheckingReminders } = useHasReminders();
  const { data: remindersData, isLoading, error } = useReminders(activeTab, 100, 0);

  const totalCount = remindersData?.count || 0;

  const handleCreateReminder = () => {
    // Open the create reminder dialog (will show post selection)
    setCreateReminderOpen(true);
  };

  const handleEditReminder = (reminder: Reminder) => {
    setEditingReminder(reminder);
    setEditDialogOpen(true);
  };

  const handleReminderCreated = () => {
    // Show email collection modal if user doesn't have email configured
    if (hasReminders && !user?.notification_email) {
      setEmailModalOpen(true);
    }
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
              <RemindersList
                filter={activeTab}
                onEditReminder={handleEditReminder}
              />
            </TabsContent>
          </Tabs>
        )}
      </main>

      {/* Create Reminder Dialog */}
      <CreateReminderFromList
        open={createReminderOpen}
        onOpenChange={setCreateReminderOpen}
      />

      {/* Edit Reminder Dialog */}
      {editingReminder && (
        <CreateReminderDialog
          open={editDialogOpen}
          onOpenChange={(open) => {
            setEditDialogOpen(open);
            // Reset editing reminder when dialog closes
            if (!open) {
              setEditingReminder(null);
            }
          }}
          postId={editingReminder.post.id}
          postTitle={editingReminder.post.title}
          reminder={editingReminder}
          isEditing={true}
        />
      )}

      {/* Email Collection Modal - Shows if user doesn't have email configured */}
      <EmailCollectionModal
        open={emailModalOpen}
        onOpenChange={setEmailModalOpen}
        onSuccess={handleReminderCreated}
      />
    </div>
  );
};

export default Reminders;
