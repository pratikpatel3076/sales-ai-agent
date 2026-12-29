"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { ErrorState } from "@/components/states/state-panel";
import { ApiError, authApi, clearAccessToken, coreApi, getAccessToken } from "@/lib/api/client";

export function AuthGate({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const health = useQuery({
    queryKey: ["auth", "configuration"],
    queryFn: coreApi.health,
    staleTime: 60_000,
    retry: 1,
  });
  const authRequired = health.data?.data?.auth_required === true;
  const hasToken = Boolean(getAccessToken());
  const identity = useQuery({
    queryKey: ["auth", "me"],
    queryFn: authApi.me,
    enabled: authRequired && hasToken,
    retry: false,
  });

  // Only a 401 means the session is bad. Any other error means the server couldn't check it.
  const sessionRejected = identity.error instanceof ApiError && identity.error.status === 401;
  const needsLogin = authRequired && (!hasToken || sessionRejected);

  useEffect(() => {
    if (!needsLogin) return;
    clearAccessToken();
    router.replace("/login");
  }, [needsLogin, router]);

  const failedCheck = health.isLoadingError ? health : identity.isLoadingError && !needsLogin ? identity : null;
  if (failedCheck) {
    return (
      <main className="grid min-h-screen place-items-center bg-slate-50 p-5 dark:bg-slate-950">
        <ErrorState title="Can't reach the server" description="We couldn't check your access. Try again in a moment." retry={() => void failedCheck.refetch()} />
      </main>
    );
  }

  if (health.isPending || needsLogin || (authRequired && !identity.data)) {
    return (
      <div className="grid min-h-screen place-items-center bg-slate-50 text-slate-500 dark:bg-slate-950">
        <Loader2 className="size-6 animate-spin" aria-label="Checking workspace access" />
      </div>
    );
  }

  return children;
}
