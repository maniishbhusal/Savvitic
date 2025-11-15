import { useState, ReactNode } from 'react';
import { Search, Grid3x3, List, Menu, X } from 'lucide-react';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Sheet, SheetContent, SheetTrigger } from '@/components/ui/sheet';
import { cn } from '@/lib/utils';
import { UsageIndicator } from '@/components/subscriptions/UsageIndicator';
import EmailVerificationBanner from '@/components/EmailVerificationBanner';

export type ViewMode = 'grid' | 'list';

interface DashboardLayoutProps {
  /** Sidebar content (filters, navigation) */
  sidebar?: ReactNode;
  /** Main content (posts grid/list) */
  children: ReactNode;
  /** Search query value (deprecated - use searchSlot instead) */
  searchQuery?: string;
  /** Search query change handler (deprecated - use searchSlot instead) */
  onSearchChange?: (query: string) => void;
  /** Custom search component (overrides built-in search) */
  searchSlot?: ReactNode;
  /** Current view mode */
  viewMode?: ViewMode;
  /** View mode change handler */
  onViewModeChange?: (mode: ViewMode) => void;
  /** Whether to show usage indicator in header */
  showUsageIndicator?: boolean;
  /** Custom header actions */
  headerActions?: ReactNode;
  /** Custom class name for container */
  className?: string;
}

/**
 * DashboardLayout Component
 *
 * Two-column responsive layout for posts dashboard
 * - Left: Sidebar with filters (collapsible on mobile)
 * - Right: Main content area with header
 * - Header: Search bar, view toggle, usage indicator
 *
 * @example
 * ```tsx
 * <DashboardLayout
 *   sidebar={<PostsSidebar />}
 *   searchQuery={searchQuery}
 *   onSearchChange={setSearchQuery}
 *   viewMode={viewMode}
 *   onViewModeChange={setViewMode}
 * >
 *   <PostsGrid posts={posts} />
 * </DashboardLayout>
 * ```
 */
export const DashboardLayout = ({
  sidebar,
  children,
  searchQuery = '',
  onSearchChange,
  searchSlot,
  viewMode = 'grid',
  onViewModeChange,
  showUsageIndicator = true,
  headerActions,
  className,
}: DashboardLayoutProps) => {
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);

  return (
    <div className={cn('flex h-screen bg-background', className)}>
      {/* Desktop Sidebar */}
      {sidebar && (
        <aside className="hidden lg:flex lg:flex-col lg:w-64 xl:w-72 border-r bg-muted/10">
          <div className="flex-1 overflow-y-auto p-4">
            {sidebar}
          </div>
          {showUsageIndicator && (
            <div className="p-4 border-t">
              <UsageIndicator />
            </div>
          )}
        </aside>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <header className="border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
          <div className="flex items-center gap-4 p-4">
            {/* Mobile Menu Button */}
            {sidebar && (
              <Sheet open={isMobileSidebarOpen} onOpenChange={setIsMobileSidebarOpen}>
                <SheetTrigger asChild>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="lg:hidden"
                    aria-label="Toggle menu"
                  >
                    <Menu className="h-5 w-5" />
                  </Button>
                </SheetTrigger>
                <SheetContent side="left" className="w-80 p-0">
                  <div className="flex flex-col h-full">
                    <div className="flex items-center justify-between p-4 border-b">
                      <h2 className="text-lg font-semibold">Filters</h2>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => setIsMobileSidebarOpen(false)}
                        aria-label="Close menu"
                      >
                        <X className="h-4 w-4" />
                      </Button>
                    </div>
                    <div className="flex-1 overflow-y-auto p-4">
                      {sidebar}
                    </div>
                    {showUsageIndicator && (
                      <div className="p-4 border-t">
                        <UsageIndicator />
                      </div>
                    )}
                  </div>
                </SheetContent>
              </Sheet>
            )}

            {/* Search Bar */}
            {searchSlot ? (
              <div className="flex-1 max-w-md">
                {searchSlot}
              </div>
            ) : onSearchChange !== undefined ? (
              <div className="flex-1 max-w-md">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                  <Input
                    type="search"
                    placeholder="Search posts..."
                    value={searchQuery}
                    onChange={(e) => onSearchChange(e.target.value)}
                    className="pl-9"
                  />
                </div>
              </div>
            ) : null}

            {/* Spacer */}
            <div className="flex-1" />

            {/* View Toggle */}
            {onViewModeChange && (
              <div className="hidden sm:flex items-center gap-1 rounded-lg border p-1">
                <Button
                  variant={viewMode === 'grid' ? 'secondary' : 'ghost'}
                  size="sm"
                  onClick={() => onViewModeChange('grid')}
                  className="h-8 w-8 p-0"
                  aria-label="Grid view"
                >
                  <Grid3x3 className="h-4 w-4" />
                </Button>
                <Button
                  variant={viewMode === 'list' ? 'secondary' : 'ghost'}
                  size="sm"
                  onClick={() => onViewModeChange('list')}
                  className="h-8 w-8 p-0"
                  aria-label="List view"
                >
                  <List className="h-4 w-4" />
                </Button>
              </div>
            )}

            {/* Custom Header Actions */}
            {headerActions}

            {/* Mobile Usage Indicator */}
            {showUsageIndicator && (
              <div className="lg:hidden">
                <Sheet>
                  <SheetTrigger asChild>
                    <Button variant="outline" size="sm">
                      Usage
                    </Button>
                  </SheetTrigger>
                  <SheetContent side="right">
                    <div className="mt-8">
                      <UsageIndicator />
                    </div>
                  </SheetContent>
                </Sheet>
              </div>
            )}
          </div>
        </header>

        {/* Email Verification Banner */}
        <EmailVerificationBanner />

        {/* Main Content */}
        <main className="flex-1 overflow-y-auto">
          <div className="container max-w-7xl mx-auto p-4 md:p-6 lg:p-8">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
};

/**
 * DashboardHeader - Standalone header component for custom layouts
 */
interface DashboardHeaderProps {
  searchQuery?: string;
  onSearchChange?: (query: string) => void;
  viewMode?: ViewMode;
  onViewModeChange?: (mode: ViewMode) => void;
  actions?: ReactNode;
  className?: string;
}

export const DashboardHeader = ({
  searchQuery = '',
  onSearchChange,
  viewMode = 'grid',
  onViewModeChange,
  actions,
  className,
}: DashboardHeaderProps) => {
  return (
    <header className={cn('border-b bg-background p-4', className)}>
      <div className="flex items-center gap-4">
        {/* Search */}
        {onSearchChange && (
          <div className="flex-1 max-w-md">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                type="search"
                placeholder="Search posts..."
                value={searchQuery}
                onChange={(e) => onSearchChange(e.target.value)}
                className="pl-9"
              />
            </div>
          </div>
        )}

        <div className="flex-1" />

        {/* View Toggle */}
        {onViewModeChange && (
          <div className="flex items-center gap-1 rounded-lg border p-1">
            <Button
              variant={viewMode === 'grid' ? 'secondary' : 'ghost'}
              size="sm"
              onClick={() => onViewModeChange('grid')}
              className="h-8 w-8 p-0"
            >
              <Grid3x3 className="h-4 w-4" />
            </Button>
            <Button
              variant={viewMode === 'list' ? 'secondary' : 'ghost'}
              size="sm"
              onClick={() => onViewModeChange('list')}
              className="h-8 w-8 p-0"
            >
              <List className="h-4 w-4" />
            </Button>
          </div>
        )}

        {actions}
      </div>
    </header>
  );
};

/**
 * DashboardContent - Standalone content wrapper
 */
interface DashboardContentProps {
  children: ReactNode;
  className?: string;
}

export const DashboardContent = ({ children, className }: DashboardContentProps) => {
  return (
    <main className={cn('flex-1 overflow-y-auto', className)}>
      <div className="container max-w-7xl mx-auto p-4 md:p-6 lg:p-8">
        {children}
      </div>
    </main>
  );
};
