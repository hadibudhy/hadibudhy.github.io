import Image from "next/image";
import Link from "next/link";
import { ArrowDown, ArrowRight, ArrowUpRight } from "lucide-react";
import { RetailChart } from "@/components/ui/RetailChart";
import { ProjectCard } from "@/components/ui/ProjectCard";
import { getAllProjects } from "@/lib/mdx";
import { codeBase, interviewLink } from "@/lib/profile";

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
          <h1 className="display">From data engineering<br /> <em>to data science.</em></h1>
          <p className="lead">I build data pipelines, define business metrics and train machine learning models. I bring 5+ years of experience in business intelligence, customer analytics and automation.</p>
          <div className="hero-links">
            <a className="solid-link" href="#proof">View projects <ArrowDown size={18} aria-hidden="true" /></a>
            <Link prefetch={false} className="text-link" href="/about/">About me <ArrowRight size={17} aria-hidden="true" /></Link>
            <a className="text-link" href={codeBase}>GitHub <ArrowUpRight size={15} aria-hidden="true" /></a>
          </div>
        </div>
        <RetailChart />
      </section>

      <section id="proof" className="section-rule">
        <div className="section-header">
          <h2 className="section-title">Selected work</h2>
          <Link prefetch={false} className="text-link" href="/projects/">All {projects.length} projects <ArrowRight size={18} aria-hidden="true" /></Link>
        </div>
        <p className="work-intro">Explore how I connect sales leads to orders, forecast stockouts and analyze emergency care using public data.</p>
        <div className="works">
          {projects.filter(p => p.meta.featured).map(({ slug, meta }) => <ProjectCard key={slug} slug={slug} meta={meta} cover={["fresh-retail", "emergency-care", "olist-revops", "nhs-workforce-turnover", "zambia-pricing-experiment", "hotel-booking-cancellations", "bank-telemarketing-targeting", "nyc-mobility-lakehouse", "antisocial-punishment-cooperation"].includes(meta.caseId) ? meta.teaser : undefined} />)}
        </div>
      </section>

      <section className="section-rule invitation">
        <div>
          <h2 className="section-title">Discuss a role</h2>
          <p className="lead">I’d be happy to walk through a pipeline, a dashboard or a model and explain how I tested it.</p>
        </div>
        <a className="solid-link" href={interviewLink}>Email me about an interview <ArrowUpRight size={18} aria-hidden="true" /></a>
      </section>
    </div>
  );
}
