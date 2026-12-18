import { ProjectList } from "@/components/ui/ProjectList";
import { getAllProjects } from "@/lib/mdx";

export const metadata = {
  title: "Data projects and case studies",
  description: "Explore Hadi Budhy’s data projects by technical capability and business domain, with reproducible calculations, source code and recommendations.",
  alternates: { canonical: "/projects/" },
  openGraph: { title: "Data projects | Hadi Budhy", url: "/projects/" },
};

export default function ProjectsPage() {
  const projects = getAllProjects().map(({ slug, meta: { title, capabilities, domains, tags, result, decision } }) =>
    ({ slug, meta: { title, capabilities, domains, tags, result, decision } }));
  return (
    <div className="shell">
      <header className="page-intro">
        <h1 className="display">Project library</h1>
        <p className="lead">Find a method, a business problem or both. Each independent study includes the code, the findings and the decision they support.</p>
      </header>
      <ProjectList projects={projects} />
    </div>
  );
}
