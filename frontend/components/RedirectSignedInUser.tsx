"use client";

import { useEffect, useSyncExternalStore, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";

import LoadingScreen from "@/components/LoadingScreen";
import { useAppSelector } from "@/reduxStore/hooks";

const subscribe = () => () => {};
const getClientSnapshot = () => true;
const getServerSnapshot = () => false;

/**
 * Global auth check rendered from the root layout.
 *
 * - Waits for the initial refresh-cookie check to finish.
 * - Sends signed-in users away from public pages (landing, auth, etc.) to
 *   the dashboard.
 * - Leaves dashboard routes alone so their own guards can handle access.
 */
export default function RedirectSignedInUser({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const hydrated = useSyncExternalStore(subscribe, getClientSnapshot, getServerSnapshot);
  const session = useAppSelector((state) => state.auth.session);
  const sessionChecked = useAppSelector((state) => state.auth.sessionChecked);

  const isDashboardRoute =
    pathname === "/dashboard" || pathname.startsWith("/dashboard/");
  const shouldRedirect = sessionChecked && session !== null && !isDashboardRoute;

  useEffect(() => {
    if (shouldRedirect) router.replace("/dashboard");
  }, [router, shouldRedirect]);

  if (!hydrated || !sessionChecked || shouldRedirect) return <LoadingScreen />;

  return children;
}
