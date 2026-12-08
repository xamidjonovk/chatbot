import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@fontsource-variable/dm-sans";
import "./globals.css";

export const metadata: Metadata = {
  title: "Artel servis yordamchisi",
  description:
    "Artel qurilmalari bo‘yicha Excel jadvalidagi javob va rasmiy manbani toping.",
  other: { "page-type": "software", "site-kind": "software" },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="uz" data-type="software">
      <body>{children}</body>
    </html>
  );
}
