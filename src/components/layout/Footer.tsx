import Link from "next/link";
import { ArrowUpRight } from "lucide-react";

export function Footer() {
  return (
    <footer className="mt-auto border-t border-border print:hidden">
      <div className="shell flex flex-wrap items-center justify-between gap-6 py-9 text-sm">
        <p className="text-muted-foreground">© {new Date().getFullYear()} Hadi Budhy</p>
        <nav aria-label="Footer" className="flex flex-wrap gap-x-6 gap-y-4 font-medium">
          <a href="mailto:hadi.budhy@gmail.com">Email</a>
          <a href="https://github.com/hadibudhy" className="inline-flex items-center gap-1">GitHub <ArrowUpRight size={15} aria-hidden="true" /></a>
          <Link prefetch={false} href="/privacy">Privacy</Link>
          <Link prefetch={false} href="/terms">Terms</Link>
        </nav>
      </div>
    </footer>
  );
}
