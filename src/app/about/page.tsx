import Link from "next/link";
import Image from "next/image";
import { ArrowUpRight } from "lucide-react";
import { codeBase, howIveWorked } from "@/lib/profile";

export const metadata = {
  title: "About and experience",
  description: howIveWorked,
  alternates: { canonical: "/about/" },
  openGraph: { title: "About Hadi Budhy", description: howIveWorked, url: "/about/" },
};

const methods = [
  ["Product analytics", "I check what a product event means before I count it. In the REES46 data, different users sometimes shared a session ID. I tested how the funnel changed when all three steps had to involve the same item.", "Explore the funnel", "/projects/2026-09-05-product-event-foundation/"],
  ["Business intelligence", "A dashboard can double-count revenue when several filings repeat the same period. I keep the filing reference and reconcile annual figures before I calculate margin.", "See the finance model", "/projects/2026-09-05-financial-metrics/"],
  ["Experimentation", "I separate assignment from exposure. In the advertising study I estimate the additional conversions per 100,000 assignments and identify the cost data a growth team would need.", "Review the holdout", "/projects/campaign-incrementality/"],
  ["Applied AI", "I compare automation with a simple baseline. In ComplaintFlow I test routing, citations, escalation and what happens when a provider fails.", "Inspect ComplaintFlow", "/projects/2026-08-23-complaintflow-ai-triage/"],
];

export default function AboutPage() {
  return (
    <div className="shell">
      <section className="grid items-center gap-8 py-12 md:grid-cols-[1.65fr_1fr] md:py-20">
        <div>
          <p className="section-kicker">About me</p>
          <h1 className="display mt-4">I’m Hadi Budhy.</h1>
          <p className="lead">{howIveWorked}</p>
          <p className="lead">The work here is independent. I use public sources and synthetic cases so you can examine the data, the code and the decisions I’d recommend.</p>
          <div className="hero-links">
            <a className="solid-link" href="mailto:hadi.budhy@gmail.com">hadi.budhy@gmail.com <ArrowUpRight size={18} aria-hidden="true" /></a>
            <a className="text-link" href="https://github.com/hadibudhy">GitHub <ArrowUpRight size={17} aria-hidden="true" /></a>
          </div>
        </div>
        <Image className="w-full max-w-80 justify-self-center rounded-xl" width={420} height={500} src="/images/profile-illustration.jpg" alt="Illustration of Hadi Budhy on a coastal trail" />
      </section>
      <section className="section-rule">
        <h2 className="section-title">How I work</h2>
        <div className="mt-9 grid gap-x-16 gap-y-10 md:grid-cols-2">
          {methods.map(([label, text, action, href]) => (
            <div key={href}>
              <h3 className="text-xl font-semibold">{label}</h3>
              <p className="my-3 text-[1.07rem] leading-7 text-muted-foreground">{text}</p>
              <Link prefetch={false} className="text-link" href={href}>{action} <ArrowUpRight size={17} aria-hidden="true" /></Link>
            </div>
          ))}
        </div>
      </section>
      <section className="section-rule">
        <h2 className="section-title">From source to publication</h2>
        <ol className="mt-8 grid gap-8 leading-7 text-muted-foreground md:grid-cols-3">
          {[
            ["01  /  Model", "Python loaders read source snapshots into DuckDB. SQL and dbt models turn events and filing facts into reporting tables.", "tree/master/analytics/models", "SQL models"],
            ["02  /  Check", "I run analyses on local snapshots. Separate scripts produce charts. Each study links to a record of its sources, checks and evidence limits.", "blob/master/scripts/verify_published_evidence.py", "Evidence checks"],
            ["03  /  Publish", "GitHub Actions tests loaders with fixtures and dbt models with small seeds. It checks published artifacts before exporting to GitHub Pages.", "blob/master/.github/workflows/nextjs.yml", "Build workflow"],
          ].map(([label, text, path, action]) => (
            <li key={path}><h3 className="section-kicker">{label}</h3><p className="my-3">{text}</p>
              <a href={`${codeBase}/${path}`} className="text-link">{action} <ArrowUpRight size={16} aria-hidden="true" /></a></li>
          ))}
        </ol>
      </section>
    </div>
  );
}
