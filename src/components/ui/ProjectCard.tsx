import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import type { ProjectMeta } from "@/lib/mdx";

export type CardInfo = Pick<ProjectMeta, "title" | "artifactLabel" | "tags" | "result" | "decision">;

export function ProjectCard({ slug, meta }: { slug: string; meta: CardInfo }) {
  return (
    <article className="project-card">
      <div className="flex items-center justify-between gap-3">
        <p className="section-kicker">{meta.artifactLabel}</p>
        <ArrowUpRight className="card-arrow" size={22} aria-hidden="true" />
      </div>
      <h3><Link prefetch={false} href={`/projects/${slug}/`}>{meta.title}</Link></h3>
      <p className="card-result">{meta.result}</p>
      <p className="card-decision"><strong>Recommendation</strong> {meta.decision}</p>
      <p className="card-tools">{meta.tags.join("  ·  ")}</p>
    </article>
  );
}
