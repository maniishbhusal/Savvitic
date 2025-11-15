import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import Index from "./pages/Index";
import NotFound from "./pages/NotFound";
import AuthCallback from "./pages/AuthCallback";
import EmailCollection from "./pages/EmailCollection";
import EmailVerificationHandler from "./pages/EmailVerificationHandler";
import EmailVerificationSuccess from "./pages/EmailVerificationSuccess";
import EmailVerificationError from "./pages/EmailVerificationError";
import ProtectedRoute from "./components/ProtectedRoute";
import Dashboard from "./pages/Dashboard";
import Reminders from "./pages/Reminders";
import Settings from "./pages/Settings";
import PostDetailPage from "./pages/PostDetailPage";
import CheckoutSuccess from "./pages/CheckoutSuccess";
import { AuthProvider } from "./contexts/AuthContext";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5, // 5 minutes
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const App = () => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <Toaster />
      <Sonner />
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<Index />} />
            <Route path="/auth/callback" element={<AuthCallback />} />
            <Route path="/email-collection" element={<EmailCollection />} />
            {/* Email Verification Routes (Public) */}
            <Route path="/verify-email/:token" element={<EmailVerificationHandler />} />
            <Route path="/verify-email-success" element={<EmailVerificationSuccess />} />
            <Route path="/verify-email-error" element={<EmailVerificationError />} />
            {/* Protected Routes */}
            <Route element={<ProtectedRoute />}>
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/dashboard/posts/:id" element={<PostDetailPage />} />
              <Route path="/reminders" element={<Reminders />} />
              <Route path="/settings" element={<Settings />} />
              <Route path="/checkout/success" element={<CheckoutSuccess />} />
            </Route>
            {/* ADD ALL CUSTOM ROUTES ABOVE THE CATCH-ALL "*" ROUTE */}
            <Route path="*" element={<NotFound />} />
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </TooltipProvider>
  </QueryClientProvider>
);

export default App;
