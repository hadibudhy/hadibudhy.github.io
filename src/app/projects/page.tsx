import { ProjectList } from "@/components/ui/ProjectList";
import { getAllProjects } from "@/lib/mdx";

export const metadata = {
  title: "Data projects and case studies",
  description:
    "Explore Hadi Budhy’s data projects by technical capability and business domain, with reproducible calculations, source code and recommendations.",
  alternates: { canonical: "/projects/" },
  openGraph: { title: "Data projects | Hadi Budhy", url: "/projects/" },
};

export default function ProjectsPage() {
  const projects = getAllProjects().map(
    ({ slug, meta: { title, capabilities, domains, tags, problem, result, decision, kind } }) => ({
      slug,
      meta: { title, capabilities, domains, tags, problem, result, decision, kind },
    }),
  );
  return (
    <div className="shell">
      <header className="page-intro">
        <p className="section-kicker section-kicker--accent">
          Analytical archive · {projects.length} verified studies
        </p>
        <h1 className="display">Project library</h1>
        <p className="lead">
          Filter by technical capability, business domain, or both. Every study links to its source
          code, hash-checked evidence manifest, key discovery, and concrete recommendation.
        </p>
      </header>
      <ProjectList projects={projects} />
    </div>
  );
}
