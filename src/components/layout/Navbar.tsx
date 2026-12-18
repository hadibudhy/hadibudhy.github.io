"use client";

import Link from "next/link";
import { interviewLink } from "@/lib/profile";
import { usePathname } from "next/navigation";
import { ArrowUpRight } from "lucide-react";

const links = [["Home", "/"], ["Projects", "/projects"], ["About", "/about"]];

export function Navbar() {
  const path = usePathname();
  return (
    <header className="masthead print:hidden">
      <div className="shell flex items-center justify-between gap-3">
        <Link prefetch={false} href="/" aria-label="Hadi Budhy home" className="wordmark">
          <svg width="34" height="34" viewBox="0 0 34 34" fill="currentColor" aria-hidden="true">
            <rect x="1" y="17" width="7" height="14" rx="1.5" />
            <rect x="12" y="10" width="7" height="21" rx="1.5" />
            <rect x="23" y="3" width="7" height="28" rx="1.5" />
          </svg>
          <span>Hadi Budhy</span>
        </Link>
        <nav className="primary-nav" aria-label="Main">
          {links.map(([label, href]) => {
            const active = href === "/" ? path === "/" : path.startsWith(href);
            return <Link prefetch={false} key={href} href={href} aria-current={active ? "page" : undefined}>{label}</Link>;
          })}
          <a className="contact-link" href={interviewLink}>Email Hadi <ArrowUpRight size={17} aria-hidden="true" /></a>
        </nav>
      </div>
    </header>
  );
}
