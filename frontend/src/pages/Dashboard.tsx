import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { LogOut, BookMarked, Search, Calendar } from 'lucide-react';
import { UsageIndicator, UpgradePrompt } from '@/components/subscriptions';

const Dashboard = () => {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b bg-card">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <BookMarked className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-foreground">Savvitic</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-sm text-muted-foreground">
              Welcome, <span className="font-medium text-foreground">{user?.username}</span>
            </span>
            <Button variant="outline" size="sm" onClick={logout}>
              <LogOut className="w-4 h-4 mr-2" />
              Logout
            </Button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        <div className="max-w-6xl mx-auto">
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
            {/* Main Content Column */}
            <div className="lg:col-span-3 space-y-8">
              {/* Welcome Section */}
              <div className="space-y-2">
                <h2 className="text-3xl font-bold text-foreground">
                  Your Reddit Saved Posts Dashboard
                </h2>
                <p className="text-muted-foreground">
                  Search, organize, and manage all your saved Reddit posts in one place.
                </p>
              </div>

              {/* Stats Cards */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Saved Posts</CardTitle>
                <BookMarked className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">0</div>
                <p className="text-xs text-muted-foreground">
                  No posts synced yet
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Searches This Week</CardTitle>
                <Search className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">0</div>
                <p className="text-xs text-muted-foreground">
                  Start searching your saves
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Reminders Set</CardTitle>
                <Calendar className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">0</div>
                <p className="text-xs text-muted-foreground">
                  No active reminders
                </p>
              </CardContent>
            </Card>
          </div>

              {/* Quick Actions */}
              <Card>
                <CardHeader>
                  <CardTitle>Quick Actions</CardTitle>
                  <CardDescription>
                    Get started with managing your Reddit saves
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <Button className="w-full justify-start" size="lg">
                    <Search className="w-4 h-4 mr-2" />
                    Search Your Saved Posts
                  </Button>
                  <Button className="w-full justify-start" size="lg" variant="outline">
                    <BookMarked className="w-4 h-4 mr-2" />
                    Sync Reddit Saves
                  </Button>
                  <Button className="w-full justify-start" size="lg" variant="outline">
                    <Calendar className="w-4 h-4 mr-2" />
                    Set Up Reminders
                  </Button>
                </CardContent>
              </Card>
            </div>

            {/* Sidebar Column */}
            <div className="lg:col-span-1 space-y-6">
              <UsageIndicator />
              <UpgradePrompt />
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default Dashboard;