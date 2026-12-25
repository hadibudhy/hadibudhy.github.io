import Link from "next/link";
import { ArrowRight, ArrowUpRight } from "lucide-react";
import type { Capability, Domain, ProjectMeta } from "@/lib/mdx";
import taxonomy from "@/lib/project-taxonomy.json";

export type CardInfo = Pick<
  ProjectMeta,
  "title" | "capabilities" | "domains" | "tags" | "problem" | "result" | "decision" | "kind"
>;

interface ProjectCardProps {
  slug: string;
  meta: CardInfo;
  capability?: Capability;
  domain?: Domain;
}

export function ProjectCard({ slug, meta, capability, domain }: ProjectCardProps) {
  return (
    <article className="project-card">
      <div className="flex items-start justify-between gap-3">
        <div className="card-topics">
          <span className="section-kicker">
            {taxonomy.capabilities[capability ?? meta.capabilities[0]]}
          </span>
          <span className="card-domain">{taxonomy.domains[domain ?? meta.domains[0]]}</span>
          {meta.kind === "flagship" && <span className="card-kind">Flagship</span>}
        </div>
        <ArrowUpRight className="card-arrow shrink-0" size={19} aria-hidden="true" />
      </div>
      <h3>
        <Link prefetch={false} href={`/projects/${slug}/`}>
          {meta.title}
        </Link>
      </h3>
      <div className="card-brief">
        {meta.problem && (
          <p className="card-problem">
            <span className="card-field-label">Problem</span>
            {meta.problem}
          </p>
        )}
        <p className="card-result">
          <span className="card-field-label card-field-label--finding">Discovery</span>
          {meta.result}
        </p>
        <p className="card-decision">
          <span className="card-field-label card-field-label--decision">Decision</span>
          {meta.decision}
        </p>
      </div>
      <div className="card-foot">
        <p className="card-tools">{meta.tags.join(" · ")}</p>
        <span className="read-cta" aria-hidden="true">
          Study <ArrowRight size={13} />
        </span>
      </div>
    </article>
  );
}
