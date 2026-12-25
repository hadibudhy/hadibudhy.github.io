import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { contactEmail, githubProfile } from "@/lib/profile";

export function Footer() {
  return (
    <footer className="site-footer print:hidden">
      <div className="shell footer-inner">
        <div className="footer-colophon">
          <p className="footer-copy">© {new Date().getFullYear()} Hadi Budhy</p>
          <p className="footer-note">Independent analytical case studies · Static export · Zero tracking</p>
        </div>
        <nav aria-label="Footer" className="footer-nav">
          <a href={`mailto:${contactEmail}`}>Email</a>
          <a href={githubProfile} className="inline-flex items-center gap-1">
            GitHub <ArrowUpRight size={14} aria-hidden="true" />
          </a>
          <Link prefetch={false} href="/projects/">Projects</Link>
          <Link prefetch={false} href="/about/">About</Link>
          <Link prefetch={false} href="/privacy/">Privacy</Link>
          <Link prefetch={false} href="/terms/">Terms</Link>
        </nav>
      </div>
    </footer>
  );
}
