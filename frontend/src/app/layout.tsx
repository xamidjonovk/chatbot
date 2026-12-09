import type { Metadata, Viewport } from "next";
import Script from "next/script";
import type { ReactNode } from "react";
import "@fontsource-variable/bricolage-grotesque";
import "@fontsource-variable/figtree";
import "./globals.css";

const title = "Artel · Maishiy texnika katalogi";
const description = "Artel va hamkor brendlar mahsulotlarini ko‘ring. Qurilmangiz haqida Artel yordamchisidan so‘rang.";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.SITE_URL ?? "http://127.0.0.1:3000"),
  title,
  description,
  other: { "page-type": "product", "site-kind": "other" },
  icons: { icon: "/media/artel-logo.svg" },
  openGraph: { title, description, type: "website", locale: "uz_UZ", images: ["/media/home.webp"] },
};

export const viewport: Viewport = {
  themeColor: "#f7f7f0",
  interactiveWidget: "resizes-content",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="uz" data-type="product" data-radius="soft" data-buttons="arrow" data-motion="live" suppressHydrationWarning>
      <head>
        {/* The skill's entrance uses a synchronous, pre-paint class with a fallback. */}
        <script dangerouslySetInnerHTML={{ __html: "document.documentElement.classList.add('m-enter');setTimeout(()=>document.documentElement.classList.add('m-enter-done'),700)" }} />
        {/* eslint-disable-next-line @next/next/no-css-tags -- Load the design kit's standalone motion layer. */}
        <link rel="stylesheet" href="/assets/motion/motion.css" />
      </head>
      <body>
        {children}
        <Script type="module" strategy="afterInteractive" src="/assets/motion/motion.js" />
        <Script type="module" strategy="afterInteractive" src="/assets/moments/moments.js" />
      </body>
    </html>
  );
}
