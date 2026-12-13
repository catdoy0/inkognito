"use client";

import { Suspense, type ReactNode } from "react";
import { GoogleOAuthProvider } from "@react-oauth/google";

import { ThemeProvider } from "@/context/ThemeContext";
import { GOOGLE_CLIENT_ID } from "@/api/config";
import LoadingScreen from "@/components/LoadingScreen";
import ReduxProvider from "@/reduxStore/ReduxProvider";

export default function AppProviders({ children }: { children: ReactNode }) {
  const clientId = GOOGLE_CLIENT_ID;
  const providers = (
    <ThemeProvider>
      <Suspense fallback={<LoadingScreen />}>
        <ReduxProvider>{children}</ReduxProvider>
      </Suspense>
    </ThemeProvider>
  );

  return clientId
    ? <GoogleOAuthProvider clientId={clientId}>{providers}</GoogleOAuthProvider>
    : providers;
}
