import Link from "next/link";
import { ShieldCheck, Lock, Mail, ArrowRight } from "lucide-react";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export default function LoginPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-4">
      <div className="w-full max-w-md space-y-6">
        <div className="flex flex-col items-center space-y-2 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-md">
            <ShieldCheck className="h-7 w-7" />
          </div>
          <h1 className="text-xl font-bold tracking-tight text-foreground">
            AMR Sentinel
          </h1>
          <p className="text-xs text-muted-foreground">
            Antimicrobial Resistance Surveillance &amp; Early-Warning System
          </p>
        </div>

        <Card className="border-border shadow-sm">
          <CardHeader className="space-y-1">
            <div className="flex items-center justify-between">
              <CardTitle className="text-base font-semibold">Authentication</CardTitle>
              <Badge variant="outline" className="font-mono text-[10px]">
                Milestone 10.2
              </Badge>
            </div>
            <CardDescription className="text-xs">
              Enter your laboratory credentials to access surveillance monitoring.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-foreground" htmlFor="email">
                Institutional Email
              </label>
              <div className="relative">
                <Mail className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  id="email"
                  type="email"
                  placeholder="analyst@hospital-lab.org"
                  className="pl-9 text-xs"
                  disabled
                />
              </div>
            </div>
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <label className="text-xs font-medium text-foreground" htmlFor="password">
                  Password
                </label>
              </div>
              <div className="relative">
                <Lock className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  id="password"
                  type="password"
                  placeholder="••••••••••••"
                  className="pl-9 text-xs"
                  disabled
                />
              </div>
            </div>
          </CardContent>
          <CardFooter className="flex flex-col gap-3">
            <Button className="w-full text-xs gap-2" disabled>
              Sign In (Milestone 10.2 Ready)
              <ArrowRight className="h-3.5 w-3.5" />
            </Button>
            <div className="text-center text-[11px] text-muted-foreground">
              <Link href="/" className="hover:text-primary transition-colors underline underline-offset-4">
                Return to Overview Dashboard
              </Link>
            </div>
          </CardFooter>
        </Card>

        <p className="text-center text-[11px] text-muted-foreground">
          Protected research network. Unauthorized access is strictly prohibited.
        </p>
      </div>
    </div>
  );
}

