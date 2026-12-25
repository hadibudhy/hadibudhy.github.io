import Link from "next/link";
import { ArrowRight } from "lucide-react";

export default function NotFound() {
  return (
    <div className="shell status-page">
      <p className="section-kicker section-kicker--accent">404</p>
      <h1 className="display">That page is not here.</h1>
      <p className="lead">The link may be outdated, or the case study may have moved.</p>
      <div className="hero-links">
        <Link prefetch={false} href="/projects/" className="solid-link">
          Browse case studies <ArrowRight size={16} aria-hidden="true" />
        </Link>
        <Link prefetch={false} href="/" className="outline-link">
          Back home
        </Link>
      </div>
    </div>
  );
}
