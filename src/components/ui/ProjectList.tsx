"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { ChevronDown, RotateCcw } from "lucide-react";
import type { Capability, Domain } from "@/lib/mdx";
import taxonomy from "@/lib/project-taxonomy.json";
import { ProjectCard, type CardInfo } from "./ProjectCard";

type ProjectListProps = { projects: { slug: string; meta: CardInfo }[] };
type Selection = { capability?: Capability; domain?: Domain };

const capabilities = Object.keys(taxonomy.capabilities) as Capability[];
const domains = Object.keys(taxonomy.domains) as Domain[];

function applyFilters(capability: string, domain: string) {
  const url = new URL(window.location.href);
  for (const [key, value] of Object.entries({ capability, domain })) {
    if (value) url.searchParams.set(key, value);
    else url.searchParams.delete(key);
  }
  window.history.pushState(null, "", url);
}

function Library({ projects, capability, domain }: ProjectListProps & Selection) {
  // Each menu counts matches with only the other menu applied.
  const byDomain = projects.filter(({ meta }) => !domain || meta.domains.includes(domain));
  const byCapability = projects.filter(({ meta }) => !capability || meta.capabilities.includes(capability));
  const visible = byDomain.filter(({ meta }) => !capability || meta.capabilities.includes(capability));

  return (
    <section className="pb-16" aria-label="Project results">
      <div className="filters">
        <label>Technical capability
          <span className="filter-control">
            <select value={capability ?? ""} onChange={event => applyFilters(event.target.value, domain ?? "")}>
              <option value="">All capabilities ({byDomain.length})</option>
              {capabilities.filter(key => projects.some(p => p.meta.capabilities.includes(key))).map(key => (
                <option key={key} value={key}>
                  {taxonomy.capabilities[key]} ({byDomain.filter(p => p.meta.capabilities.includes(key)).length})
                </option>
              ))}
            </select>
            <ChevronDown size={18} aria-hidden="true" />
          </span>
        </label>
        <label>Business domain
          <span className="filter-control">
            <select value={domain ?? ""} onChange={event => applyFilters(capability ?? "", event.target.value)}>
              <option value="">All domains ({byCapability.length})</option>
              {domains.filter(key => projects.some(p => p.meta.domains.includes(key))).map(key => (
                <option key={key} value={key}>
                  {taxonomy.domains[key]} ({byCapability.filter(p => p.meta.domains.includes(key)).length})
                </option>
              ))}
            </select>
            <ChevronDown size={18} aria-hidden="true" />
          </span>
        </label>
        <div className="filter-summary">
          <span role="status">{visible.length} {visible.length === 1 ? "project" : "projects"}</span>
          <button type="button" disabled={!capability && !domain} onClick={() => applyFilters("", "")}>
            <RotateCcw size={15} aria-hidden="true" /> Reset filters
          </button>
        </div>
      </div>
      {visible.length ? (
        <div className="works">
          {visible.map(({ slug, meta }) => (
            <ProjectCard key={slug} slug={slug} meta={meta} capability={capability} domain={domain} />
          ))}
        </div>
      ) : (
        <div className="empty-results">
          <h2>No projects match both filters</h2>
          <p>Choose another capability or domain, or reset the filters to see all {projects.length} projects.</p>
        </div>
      )}
    </section>
  );
}

function FilteredLibrary({ projects }: ProjectListProps) {
  const query = useSearchParams();
  const capability = capabilities.find(key => key === query.get("capability"));
  const domain = domains.find(key => key === query.get("domain"));
  return <Library projects={projects} capability={capability} domain={domain} />;
}

export function ProjectList({ projects }: ProjectListProps) {
  // The static export includes the complete library before URL filters take effect.
  return (
    <Suspense fallback={<Library projects={projects} />}>
      <FilteredLibrary projects={projects} />
    </Suspense>
  );
}
