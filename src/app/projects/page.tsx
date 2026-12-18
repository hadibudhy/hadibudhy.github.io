import { ProjectList } from "@/components/ui/ProjectList";
import { getAllProjects } from "@/lib/mdx";

export const metadata = {
  title: "Data projects and case studies",
  description: "Explore Hadi Budhy’s work in product analytics, BI, data engineering and applied AI, with code and reproducible checks.",
  alternates: { canonical: "/projects/" },
  openGraph: { title: "Data projects | Hadi Budhy", url: "/projects/" },
};

export default function ProjectsPage() {
  const projects = getAllProjects().map(({ slug, meta: { title, artifactLabel, tags, result } }) =>
    ({ slug, meta: { title, artifactLabel, tags, result } }));
  return (
    <div className="shell">
      <header className="page-intro">
        <h1 className="display">Project library</h1>
        <p className="lead">Independent studies using public data and synthetic examples. Choose a discipline to explore the findings, methods and source code.</p>
      </header>
      <ProjectList projects={projects} />
    </div>
  );
}
