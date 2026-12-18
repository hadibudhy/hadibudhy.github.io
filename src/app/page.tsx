import Image from "next/image";
import Link from "next/link";
import { ArrowDown, ArrowRight, ArrowUpRight } from "lucide-react";
import { RetailChart } from "@/components/ui/RetailChart";
import { ProjectCard } from "@/components/ui/ProjectCard";
import { getAllProjects } from "@/lib/mdx";
import { codeBase } from "@/lib/profile";

export default function Home() {
  const projects = getAllProjects();
  return (
    <div className="shell">
      <section className="hero">
        <div>
          <div className="introduction">
            <Image src="/images/profile-illustration.jpg" width={56} height={56} alt="" priority />
            Hi, I’m Hadi Budhy.
          </div>
          <h1 className="display">Data analyst &amp;<br /><em>analytics engineer.</em></h1>
          <p className="lead">I have 5+ years in business intelligence and customer analytics. I use SQL and Python to build pipelines, measure product funnels and evaluate experiments.</p>
          <div className="hero-links">
            <a className="solid-link" href="#proof">Explore my work <ArrowDown size={18} aria-hidden="true" /></a>
            <a className="text-link" href={codeBase}>View GitHub <ArrowUpRight size={17} aria-hidden="true" /></a>
          </div>
        </div>
        <RetailChart />
      </section>

      <section id="proof" className="section-rule">
        <div className="section-header">
          <h2 className="section-title">Selected work</h2>
          <Link prefetch={false} className="text-link" href="/projects/">All {projects.length} projects <ArrowRight size={18} aria-hidden="true" /></Link>
        </div>
        <div className="works">
          {projects.filter(p => p.meta.featured).map(({ slug, meta }) => <ProjectCard key={slug} slug={slug} meta={meta} />)}
        </div>
      </section>

      <section className="section-rule invitation">
        <div>
          <h2 className="section-title">How I work</h2>
          <p className="lead">These independent projects use public data and synthetic test cases. Each one links to the code, the checks and the limits of the result.</p>
        </div>
        <Link prefetch={false} className="text-link" href="/about/">Experience &amp; methods <ArrowRight size={18} aria-hidden="true" /></Link>
      </section>
    </div>
  );
}
