import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { cn } from "@/lib/utils";

const summary = "Hadi Budhy’s portfolio of business intelligence, product analytics, data engineering and applied AI projects with SQL, Python, dbt and reproducible results.";

export const metadata: Metadata = {
  metadataBase: new URL("https://hadibudhy.github.io"),
  title: {
    default: "Hadi Budhy | Data Analyst & Analytics Engineer",
    template: "%s | Hadi Budhy"
  },
  description: summary,
  keywords: ["Data engineering", "Data analytics", "Data science", "Data automation", "Analytics engineering", "Product analytics", "SQL", "Python", "dbt", "DuckDB"],
  authors: [{ name: "Hadi Budhy" }],
  creator: "Hadi Budhy",
  alternates: {
    canonical: "/",
  },
  openGraph: {
    type: "website",
    url: "https://hadibudhy.github.io",
    title: "Hadi Budhy | Data Analyst & Analytics Engineer",
    description: summary,
    siteName: "Hadi Budhy",
    locale: "en_US",
    images: [{ url: "/images/profile-illustration.jpg", alt: "Illustrated profile portrait of Hadi Budhy" }],
  },
  twitter: {
    card: "summary",
    title: "Hadi Budhy | Data Analyst & Analytics Engineer",
    description: summary,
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
    <html lang="en" className={cn("h-full antialiased")}>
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
              jobTitle: "Data analyst and analytics engineer",
              knowsAbout: ["Data engineering", "Analytics engineering", "Product analytics", "Applied data science", "Data automation", "Experimentation", "Data reliability"],
              sameAs: ["https://github.com/hadibudhy"],
            })}
        </script>
      </body>
    </html>
  );
}
