import Image from "next/image";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import type { Capability, Domain, ProjectMeta } from "@/lib/mdx";
import taxonomy from "@/lib/project-taxonomy.json";

export type CardInfo = Pick<ProjectMeta, "title" | "capabilities" | "domains" | "tags" | "result" | "decision">;

interface ProjectCardProps {
  slug: string;
  meta: CardInfo;
  capability?: Capability;
  domain?: Domain;
  cover?: string;
}

export function ProjectCard({ slug, meta, capability, domain, cover }: ProjectCardProps) {
  return (
    <article className={cover ? "project-card lead-project" : "project-card"}>
      <div className="flex items-start justify-between gap-3">
        <div className="card-topics">
          <span className="section-kicker">{taxonomy.capabilities[capability ?? meta.capabilities[0]]}</span>
          <span className="card-domain">{taxonomy.domains[domain ?? meta.domains[0]]}</span>
        </div>
        <ArrowUpRight className="card-arrow shrink-0" size={22} aria-hidden="true" />
      </div>
      <h3><Link prefetch={false} href={`/projects/${slug}/`}>{meta.title}</Link></h3>
      <p className="card-result">{meta.result}</p>
      <p className="card-decision"><strong>Recommendation</strong> {meta.decision}</p>
      <p className="card-tools">{meta.tags.join("  ·  ")}</p>
      {cover && <Image src={cover} width={960} height={540} alt="" />}
    </article>
  );
}
