"use client";

import Link from "next/link";

export default function Error({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="shell status-page">
      <p className="section-kicker section-kicker--accent">Case study unavailable</p>
      <h1 className="display">This analysis could not load.</h1>
      <p className="lead">Try again or return to the case-study library.</p>
      <div className="hero-links">
        <button type="button" onClick={() => reset()} className="solid-link">
          Try again
        </button>
        <Link prefetch={false} href="/projects/" className="outline-link">
          View all projects
        </Link>
      </div>
    </div>
  );
}
