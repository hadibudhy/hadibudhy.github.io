import Link from "next/link";
import Image from "next/image";
import { ArrowUpRight } from "lucide-react";
import { codeBase, interviewLink, positioning } from "@/lib/profile";
import { getAllProjects } from "@/lib/mdx";

export const metadata = {
  title: "About me",
  description: positioning,
  alternates: { canonical: "/about/" },
  openGraph: { title: "About Hadi Budhy", description: positioning, url: "/about/" },
};

export default function AboutPage() {
  const examples = getAllProjects().filter(({ meta }) => meta.featured).slice(0, 3);
  return (
    <div className="shell profile">
      <header className="profile-header">
        <div>
          <p className="section-kicker">Product &amp; customer analytics</p>
          <h1 className="display">Hadi Budhy</h1>
          <p className="lead">I’m a data analyst with 5+ years in business intelligence, customer analytics and automation. I focus on how teams define customer activity, measure retention and decide whether a change is worth testing.</p>
          <div className="hero-links">
            <a className="solid-link" href={interviewLink}>Discuss an interview <ArrowUpRight size={18} aria-hidden="true" /></a>
          </div>
          <div className="profile-links">
            <a href="mailto:hadi.budhy@gmail.com">hadi.budhy@gmail.com</a>
            <a href="https://github.com/hadibudhy">GitHub</a>
          </div>
        </div>
        <Image width={320} height={425} priority src="/images/profile-illustration.jpg" alt="Illustration of Hadi Budhy on a coastal trail" />
      </header>
      <section className="section-rule independent">
        <h2 className="section-title">Independent projects</h2>
        <p className="lead">These studies use public data. I used SQL, Python, DuckDB and dbt to check the underlying measures and test alternative explanations.</p>
        {examples.map(({ meta, slug }) => (
          <div className="project-example" key={slug}>
            <Link prefetch={false} className="text-link" href={`/projects/${slug}/`}>{meta.title}<ArrowUpRight size={17} aria-hidden="true" /></Link>
            <p>{meta.result}</p>
          </div>
        ))}
        <div className="profile-links print:hidden">
          <a href={`${codeBase}/tree/master/analytics/models`}>SQL models</a>
          <a href={`${codeBase}/blob/master/scripts/recheck_sources.py`}>Source checks</a>
          <a href={`${codeBase}/blob/master/.github/workflows/nextjs.yml`}>Build workflow</a>
        </div>
      </section>
    </div>
  );
}
