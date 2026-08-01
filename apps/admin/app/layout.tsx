import type { Metadata } from "next";

import { AdminShell } from "@/components/AdminShell";

import { Providers } from "./providers";
import "./globals.css";

export const metadata: Metadata = {
  title: "Admin · Global Conflict Intelligence Globe",
  description: "Private verification and administration dashboard.",
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Providers>
          <AdminShell>{children}</AdminShell>
        </Providers>
      </body>
    </html>
  );
}
