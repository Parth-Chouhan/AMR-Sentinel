"use client";

import * as React from "react";
import { useRouter, usePathname } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { ShieldCheck } from "lucide-react";

export function AuthGuard({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  React.useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      const redirectUrl = pathname ? `/login?redirect=${encodeURIComponent(pathname)}` : "/login";
      router.replace(redirectUrl);
    }
  }, [isLoading, isAuthenticated, router, pathname]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen w-full flex-col items-center justify-center bg-background p-6">
        <div className="flex flex-col items-center space-y-4">
          <div className="relative flex h-14 w-14 items-center justify-center rounded-2xl bg-primary/10 text-primary border border-primary/20 shadow-sm animate-pulse">
            <ShieldCheck className="h-8 w-8" />
          </div>
          <div className="space-y-1 text-center">
            <p className="text-sm font-semibold text-foreground tracking-tight">
              Verifying Institutional Authorization
            </p>
            <p className="text-xs text-muted-foreground font-mono">
              AMR Sentinel &bull; Establishing secure laboratory context
            </p>
          </div>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    // Avoid flash of content while redirecting
    return null;
  }

  return <>{children}</>;
}

