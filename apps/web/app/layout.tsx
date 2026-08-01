import type { Metadata } from "next";

import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";

import { Providers } from "./providers";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Global Conflict Intelligence Globe",
    template: "%s | Global Conflict Intelligence Globe",
  },
  description:
    "Public-source conflict and security events on an interactive 3D globe, with confidence, source independence and location uncertainty shown for every event.",
  robots: { index: true, follow: true },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    // lang/dir are updated on the client when the locale changes; English LTR
    // is the server-rendered default so hydration matches.
    <html lang="en" dir="ltr">
      <body className="flex min-h-screen flex-col">
        <Providers>
          <a href="#main" className="skip-link">
            Skip to main content
          </a>
          <SiteHeader />
          <main id="main" className="flex-1">
            {children}
          </main>
          <SiteFooter />
        </Providers>
      </body>
    </html>
  );
}
