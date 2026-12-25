"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowUpRight } from "lucide-react";
import { interviewLink } from "@/lib/profile";

const links = [
  ["Home", "/"],
  ["Projects", "/projects/"],
  ["About", "/about/"],
] as const;

export function Navbar() {
  const path = usePathname();
  return (
    <header className="masthead print:hidden">
      <div className="shell masthead-inner">
        <Link prefetch={false} href="/" aria-label="Hadi Budhy home" className="wordmark">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <rect x="1" y="13" width="5" height="9" rx="0.5" />
            <rect x="9.5" y="7.5" width="5" height="14.5" rx="0.5" />
            <rect x="18" y="2" width="5" height="20" rx="0.5" />
          </svg>
          <span>Hadi Budhy</span>
        </Link>
        <nav className="primary-nav" aria-label="Main">
          {links.map(([label, href]) => {
            const active = href === "/" ? path === "/" : path.startsWith(href.replace(/\/$/, ""));
            return (
              <Link prefetch={false} key={href} href={href} aria-current={active ? "page" : undefined}>
                {label}
              </Link>
            );
          })}
          <a className="contact-link" href={interviewLink}>
            <span>Email Hadi</span>
            <ArrowUpRight size={15} aria-hidden="true" />
          </a>
        </nav>
      </div>
    </header>
  );
}
