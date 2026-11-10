import Link from "next/link";
import { ShieldAlert, ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";

export function AccessDenied({
  title = "Access Restricted",
  description = "Your laboratory account permissions do not permit access to this surveillance module.",
}: {
  title?: string;
  description?: string;
}) {
  return (
    <div className="flex flex-1 items-center justify-center p-8">
      <Card className="max-w-md border-border/80 text-center shadow-sm">
        <CardHeader className="space-y-2">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-destructive/10 text-destructive border border-destructive/20">
            <ShieldAlert className="h-6 w-6" />
          </div>
          <CardTitle className="text-base font-semibold">{title}</CardTitle>
          <CardDescription className="text-xs text-muted-foreground">{description}</CardDescription>
        </CardHeader>
        <CardContent className="text-xs text-muted-foreground leading-relaxed">
          Access control is strictly governed by institutional RBAC and laboratory memberships.
          Contact your laboratory director or network administrator to request elevated permissions.
        </CardContent>
        <CardFooter className="flex justify-center">
          <Button variant="outline" size="sm" asChild className="gap-2 text-xs">
            <Link href="/">
              <ArrowLeft className="h-3.5 w-3.5" />
              Return to Surveillance Overview
            </Link>
          </Button>
        </CardFooter>
      </Card>
    </div>
  );
}

