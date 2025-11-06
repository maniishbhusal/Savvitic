import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Crown, Check } from 'lucide-react';

interface UpgradePromptProps {
  onUpgrade?: () => void;
}

export const UpgradePrompt = ({ onUpgrade }: UpgradePromptProps) => {
  const handleUpgrade = () => {
    if (onUpgrade) {
      onUpgrade();
    } else {
      // Default behavior: placeholder for Phase 6
      console.log('Upgrade to Premium - DodoPayments integration in Phase 6');
    }
  };

  return (
    <Card className="border-purple-200 dark:border-purple-900 bg-gradient-to-br from-purple-50 to-white dark:from-purple-950/20 dark:to-background">
      <CardHeader>
        <div className="flex items-center gap-2">
          <div className="p-2 bg-purple-600 rounded-lg">
            <Crown className="h-5 w-5 text-white" />
          </div>
          <div>
            <CardTitle className="text-lg">Upgrade to Premium</CardTitle>
            <CardDescription>Unlock unlimited access</CardDescription>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <ul className="space-y-2">
          <li className="flex items-center gap-2 text-sm">
            <Check className="h-4 w-4 text-purple-600" />
            <span>Unlimited Reddit post imports</span>
          </li>
          <li className="flex items-center gap-2 text-sm">
            <Check className="h-4 w-4 text-purple-600" />
            <span>Unlimited reminders</span>
          </li>
          <li className="flex items-center gap-2 text-sm">
            <Check className="h-4 w-4 text-purple-600" />
            <span>Priority support</span>
          </li>
          <li className="flex items-center gap-2 text-sm">
            <Check className="h-4 w-4 text-purple-600" />
            <span>Early access to new features</span>
          </li>
        </ul>

        <Button
          onClick={handleUpgrade}
          className="w-full bg-purple-600 hover:bg-purple-700"
        >
          <Crown className="mr-2 h-4 w-4" />
          Upgrade Now
        </Button>

        <p className="text-xs text-center text-muted-foreground">
          Payment integration coming in Phase 6
        </p>
      </CardContent>
    </Card>
  );
};
