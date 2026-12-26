import type { Metadata } from "next";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import AppProviders from "@/components/AppProviders";
import RedirectSignedInUser from "@/components/RedirectSignedInUser";
import "./globals.css";

export const metadata: Metadata = {
  title: "Inkognito",
  description: "Self-service printing with a scan of a QR.",
  icons: {
    icon: "/favicon.ico",
  }
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${GeistSans.variable} ${GeistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <AppProviders>
          <RedirectSignedInUser>{children}</RedirectSignedInUser>
        </AppProviders>
      </body>
    </html>
  );
}
