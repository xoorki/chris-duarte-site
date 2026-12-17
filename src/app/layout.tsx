import type { Metadata, Viewport } from "next";
import { JetBrains_Mono, Plus_Jakarta_Sans } from "next/font/google";

import { MotionProvider } from "@/components/site/motion-provider";
import { SmoothScroll } from "@/components/site/smooth-scroll";
import "./globals.css";

// next/font downloads these at build time and serves them from this site,
// so visitors' browsers never contact Google.
const jakarta = Plus_Jakarta_Sans({
  variable: "--font-jakarta",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
});

const jetbrains = JetBrains_Mono({
  variable: "--font-jetbrains",
  subsets: ["latin"],
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  metadataBase: new URL("https://chris-duarte.com"),
  title: "Chris Duarte",
  description: "Chris Duarte: Computer Science student, PC builder, and tinkerer.",
  alternates: { canonical: "/" },
  icons: { icon: "/favicon.svg" },
  referrer: "strict-origin-when-cross-origin",
  openGraph: {
    type: "website",
    url: "https://chris-duarte.com/",
    title: "Chris Duarte",
    description: "Computer Science student, PC builder, and tinkerer.",
  },
  twitter: {
    card: "summary",
    title: "Chris Duarte",
    description: "Computer Science student, PC builder, and tinkerer.",
  },
};

export const viewport: Viewport = {
  themeColor: "#050505",
  colorScheme: "dark",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${jakarta.variable} ${jetbrains.variable}`}>
      <body className="min-h-dvh">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-[100] focus:rounded-full focus:bg-primary focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-primary-foreground"
        >
          Skip to content
        </a>
        <SmoothScroll />
        <MotionProvider>{children}</MotionProvider>
      </body>
    </html>
  );
}
