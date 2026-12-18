import { ProjectList } from "@/components/ui/ProjectList";
import { getAllProjects } from "@/lib/mdx";

export const metadata = {
  title: "Data projects and case studies",
  description: "Explore Hadi Budhy’s work in product analytics, BI, data engineering and applied AI, with code and reproducible checks.",
  alternates: { canonical: "/projects/" },
  openGraph: { title: "Data projects | Hadi Budhy", url: "/projects/" },
};

export default function ProjectsPage() {
  const projects = getAllProjects().map(({ slug, meta: { title, artifactLabel, tags, result, decision } }) =>
    ({ slug, meta: { title, artifactLabel, tags, result, decision } }));
  return (
    <div className="shell">
      <header className="page-intro">
        <h1 className="display">Project library</h1>
        <p className="lead">Start with customer selection, funnel measurement or campaign lift. These independent cases use public data or synthetic examples and include the underlying code.</p>
      </header>
      <ProjectList projects={projects} />
    </div>
  );
}
