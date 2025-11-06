import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Crown, AlertCircle } from 'lucide-react';

interface LimitReachedModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  limitType: 'posts' | 'reminders';
  onUpgrade?: () => void;
}

export const LimitReachedModal = ({
  open,
  onOpenChange,
  limitType,
  onUpgrade,
}: LimitReachedModalProps) => {
  const handleUpgrade = () => {
    if (onUpgrade) {
      onUpgrade();
    } else {
      // Default behavior: placeholder for Phase 6
      console.log('Upgrade to Premium - DodoPayments integration in Phase 6');
    }
    onOpenChange(false);
  };

  const content = {
    posts: {
      title: 'Post Import Limit Reached',
      description: 'You\'ve reached your limit of 100 imported posts on the Free plan.',
      action: 'Upgrade to import unlimited posts',
    },
    reminders: {
      title: 'Reminder Limit Reached',
      description: 'You\'ve reached your limit of 1 active reminder on the Free plan.',
      action: 'Upgrade for unlimited reminders',
    },
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <div className="flex items-center gap-2 mb-2">
            <div className="p-2 bg-red-100 dark:bg-red-950 rounded-lg">
              <AlertCircle className="h-5 w-5 text-red-600 dark:text-red-400" />
            </div>
            <DialogTitle>{content[limitType].title}</DialogTitle>
          </div>
          <DialogDescription>
            {content[limitType].description}
          </DialogDescription>
        </DialogHeader>

        <div className="bg-purple-50 dark:bg-purple-950/20 rounded-lg p-4 space-y-3 my-4">
          <div className="flex items-center gap-2">
            <Crown className="h-5 w-5 text-purple-600" />
            <h3 className="font-semibold text-purple-900 dark:text-purple-100">
              Premium Benefits
            </h3>
          </div>
          <ul className="space-y-2 text-sm text-purple-800 dark:text-purple-200">
            <li className="flex items-start gap-2">
              <span className="text-purple-600">✓</span>
              <span>Unlimited Reddit post imports</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-purple-600">✓</span>
              <span>Unlimited active reminders</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-purple-600">✓</span>
              <span>Priority support</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-purple-600">✓</span>
              <span>Early access to new features</span>
            </li>
          </ul>
        </div>

        <DialogFooter className="flex-col sm:flex-row gap-2">
          <Button
            variant="outline"
            onClick={() => onOpenChange(false)}
            className="w-full sm:w-auto"
          >
            Maybe Later
          </Button>
          <Button
            onClick={handleUpgrade}
            className="w-full sm:w-auto bg-purple-600 hover:bg-purple-700"
          >
            <Crown className="mr-2 h-4 w-4" />
            {content[limitType].action}
          </Button>
        </DialogFooter>

        <p className="text-xs text-center text-muted-foreground mt-2">
          Payment integration coming in Phase 6
        </p>
      </DialogContent>
    </Dialog>
  );
};
