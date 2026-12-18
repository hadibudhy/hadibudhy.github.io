"use client";

import { useState } from "react";
import { ProjectCard, type CardInfo } from "./ProjectCard";

export function ProjectList({ projects }: { projects: { slug: string; meta: CardInfo }[] }) {
  const [filter, setFilter] = useState("All");
  const labels = ["All", ...new Set(projects.map(p => p.meta.artifactLabel))];
  const visible = projects.filter(p => filter === "All" || p.meta.artifactLabel === filter);
  return (
    <section className="pb-16" aria-labelledby="list-heading">
      <h2 id="list-heading" className="sr-only">Projects by discipline</h2>
      <div role="group" aria-label="Filter by discipline" className="filters">
        {labels.map(label => <button key={label} type="button" aria-pressed={filter === label} onClick={() => setFilter(label)}>
          {label} <span>{label === "All" ? projects.length : projects.filter(p => p.meta.artifactLabel === label).length}</span>
        </button>)}
      </div>
      <p role="status" className="sr-only">{visible.length} projects shown</p>
      <div className="works">
        {visible.map(({ slug, meta }) => <ProjectCard key={slug} slug={slug} meta={meta} />)}
      </div>
    </section>
  );
}
