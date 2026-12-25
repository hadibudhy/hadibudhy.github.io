"use client";

export default function Error({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="shell status-page">
      <p className="section-kicker section-kicker--accent">Something went wrong</p>
      <h1 className="display">The case studies could not load.</h1>
      <p className="lead">Please try again. If the problem continues, return to the homepage.</p>
      <div className="hero-links">
        <button type="button" onClick={() => reset()} className="solid-link">
          Try again
        </button>
      </div>
    </div>
  );
}
