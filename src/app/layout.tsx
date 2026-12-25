import type { Metadata, Viewport } from "next";
import { Newsreader } from "next/font/google";
import "./globals.css";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { cn } from "@/lib/utils";
import { githubProfile, portfolioTitle, positioning } from "@/lib/profile";

const newsreader = Newsreader({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  style: ["normal", "italic"],
  variable: "--font-newsreader",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://hadibudhy.github.io"),
  title: {
    default: portfolioTitle,
    template: "%s | Hadi Budhy"
  },
  description: positioning,
  keywords: ["Data engineering", "Data analytics", "Data science", "Data automation", "Analytics engineering", "Product analytics", "SQL", "Python", "dbt", "DuckDB"],
  authors: [{ name: "Hadi Budhy" }],
  creator: "Hadi Budhy",
  alternates: {
    canonical: "/",
  },
  openGraph: {
    type: "website",
    url: "https://hadibudhy.github.io",
    title: portfolioTitle,
    description: positioning,
    siteName: "Hadi Budhy",
    locale: "en_US",
    images: [{ url: "/images/profile-illustration.jpg", alt: "Illustrated profile portrait of Hadi Budhy" }],
  },
  twitter: {
    card: "summary",
    title: portfolioTitle,
    description: positioning,
    images: ["/images/profile-illustration.jpg"],
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={cn("h-full antialiased", newsreader.variable)}>
      <body className="min-h-full flex flex-col bg-background text-foreground">
        <a href="#main-content" className="skip-link">Skip to content</a>
        <Navbar />
        <main id="main-content" tabIndex={-1} className="flex-1 scroll-mt-20">
          {children}
        </main>
        <Footer />
        <script id="person-jsonld" type="application/ld+json">
          {JSON.stringify({
              "@context": "https://schema.org",
              "@type": "Person",
              name: "Hadi Budhy",
              url: "https://hadibudhy.github.io",
              description: positioning,
              knowsAbout: ["Data engineering", "Analytics engineering", "Business intelligence", "Product analytics", "Statistics", "Data science", "Machine learning", "Data automation", "Experimentation", "Data reliability"],
              sameAs: [githubProfile],
            })}
        </script>
      </body>
    </html>
  );
}
