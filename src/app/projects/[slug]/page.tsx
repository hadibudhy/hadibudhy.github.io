import Link from "next/link";
import { notFound } from "next/navigation";
import { isValidElement, type ComponentProps } from "react";
import { ArrowLeft, ArrowRight, ArrowUpRight, Maximize2 } from "lucide-react";
import { MDXRemote } from "next-mdx-remote/rsc";
import remarkGfm from "remark-gfm";
import { getProjectBySlug, getAllProjects } from "@/lib/mdx";
import taxonomy from "@/lib/project-taxonomy.json";
import { codeBase, interviewLink } from "@/lib/profile";
import { SellerFunnel } from "@/components/ui/SellerFunnel";
import { WaitDrivers } from "@/components/ui/WaitDrivers";
import { ReviewCapacity } from "@/components/ui/ReviewCapacity";
import { CampaignScenario } from "@/components/ui/CampaignScenario";
import { AccountComparison } from "@/components/ui/AccountComparison";

interface Props {
  params: Promise<{ slug: string }>;
}

export function generateStaticParams() {
  return getAllProjects().map(({ slug }) => ({ slug }));
}

export async function generateMetadata({ params }: Props) {
  const project = getProjectBySlug((await params).slug);
  if (!project) return {};
  const { title, excerpt: description, teaser } = project.meta;
  const url = `/projects/${project.slug}/`;
  const images = [teaser ?? "/images/profile-illustration.jpg"];
  return {
    title,
    description,
    alternates: { canonical: url },
    openGraph: { title, description, url, images, type: "article", siteName: "Hadi Budhy" },
    twitter: { title, description, images, card: "summary_large_image" },
  };
}

const components = {
  h2: ({ children }: ComponentProps<"h2">) => (
    <h2 id={children === "Recommendation" ? "decision" : undefined}>{children}</h2>
  ),
  p: ({ children }: ComponentProps<"p">) =>
    isValidElement<{ src?: string }>(children) && children.props.src ? children : <p>{children}</p>,
  img: ({ src, alt }: ComponentProps<"img">) =>
    typeof src === "string" && (
      <figure>
        {/* Static, locally generated data graphics. The caption supplies the equivalent text. */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={src} alt="" decoding="async" />
        <figcaption>
          {alt}{" "}
          <a href={src} aria-label={`Open full chart. ${alt}`}>
            Full chart <Maximize2 size={13} aria-hidden="true" />
          </a>
        </figcaption>
      </figure>
    ),
  pre: (props: ComponentProps<"pre">) => <pre tabIndex={0} {...props} />,
  table: (props: ComponentProps<"table">) => (
    <div className="table-region" role="region" aria-label="Results table" tabIndex={0}>
      <table {...props} />
    </div>
  ),
};

function Body({ source }: { source: string }) {
  return (
    <MDXRemote
      source={source}
      components={components}
      options={{ mdxOptions: { remarkPlugins: [remarkGfm] } }}
    />
  );
}

export default async function ProjectPage({ params }: Props) {
  const project = getProjectBySlug((await params).slug);
  if (!project) notFound();
  const { meta, content } = project;
  const [body, appendix] = content.split(/^## Technical (?:appendix|design|notes)\s*$/im);
  const date = meta.date.toLocaleString("en-US", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });

  return (
    <article className="shell case">
      <Link prefetch={false} className="text-link" href="/projects/">
        <ArrowLeft size={16} aria-hidden="true" />
        All projects
      </Link>
      <header className="case-head">
        <p className="section-kicker section-kicker--accent">
          {meta.kind === "flagship" ? "Flagship study" : "Case study"} · {date}
        </p>
        <h1 className="display">{meta.title}</h1>
        <p className="lead">{meta.problem}</p>
        <dl className="case-meta-strip">
          <div className="case-meta-item">
            <dt>Primary capability</dt>
            <dd>{taxonomy.capabilities[meta.capabilities[0]]}</dd>
          </div>
          <div className="case-meta-item">
            <dt>Domain</dt>
            <dd>{taxonomy.domains[meta.domains[0]]}</dd>
          </div>
          <div className="case-meta-item">
            <dt>Published</dt>
            <dd>{date}</dd>
          </div>
          <div className="case-meta-item">
            <dt>Artifacts</dt>
            <dd className="case-meta-links">
              <a href={`${codeBase}/${meta.codePath}`}>
                Source code <ArrowUpRight size={13} aria-hidden="true" />
              </a>
              <a href={meta.evidenceManifest}>
                Evidence JSON <ArrowUpRight size={13} aria-hidden="true" />
              </a>
            </dd>
          </div>
        </dl>
      </header>

      <div className="case-layout">
        <nav aria-label="Case study" className="case-nav">
          <span className="case-nav-label">On this page</span>
          <a href="#finding">Key finding</a>
          {meta.caseId === "emergency-care" && <a href="#wait-drivers">Compare wait thresholds</a>}
          {meta.caseId === "olist-revops" && <a href="#seller-window">Compare sales channels</a>}
          <a href="#decision">Recommendation</a>
          {meta.caseId === "fresh-retail" && <a href="#review-capacity">Compare review lists</a>}
          {meta.caseId === "customer-retention" && (
            <a href="#comparison-title">Compare account lists</a>
          )}
          {meta.caseId === "experiment-metrics" && (
            <a href="#scenario-title">Check break-even spend</a>
          )}
          {appendix && <a href="#technical-notes">Technical notes</a>}
          <a href={`${codeBase}/${meta.codePath}`} className="text-link">
            View code <ArrowUpRight size={14} aria-hidden="true" />
          </a>
          <a href={meta.evidenceManifest} className="text-link">
            Evidence (JSON) <ArrowUpRight size={14} aria-hidden="true" />
          </a>
          <p>{meta.tags.join(" · ")}</p>
        </nav>

        <div className="case-body">
          <div id="finding" className="case-result">
            <div className="case-result-grid">
              <div>
                <span className="section-kicker">Key finding</span>
                <p>{meta.result}</p>
              </div>
              <div className="case-result-divider">
                <span className="section-kicker section-kicker--accent">My recommendation</span>
                <p>{meta.decision}</p>
              </div>
            </div>
          </div>

          <nav className="case-topics" aria-label="Find related projects">
            <div>
              <span>Capabilities</span>
              {meta.capabilities.map(key => (
                <Link key={key} prefetch={false} href={`/projects/?capability=${key}`}>
                  {taxonomy.capabilities[key]}
                </Link>
              ))}
            </div>
            <div>
              <span>Domains</span>
              {meta.domains.map(key => (
                <Link key={key} prefetch={false} href={`/projects/?domain=${key}`}>
                  {taxonomy.domains[key]}
                </Link>
              ))}
            </div>
          </nav>

          {meta.caseId === "customer-retention" && <AccountComparison />}
          {meta.caseId === "fresh-retail" && <ReviewCapacity />}
          {meta.caseId === "emergency-care" && <WaitDrivers />}
          {meta.caseId === "olist-revops" && <SellerFunnel />}
          <Body source={body} />
          {meta.caseId === "experiment-metrics" && <CampaignScenario />}
          {appendix && (
            <details id="technical-notes">
              <summary>Technical notes and reproduction</summary>
              <div>
                <Body source={appendix} />
              </div>
            </details>
          )}
          <div className="case-actions print:hidden">
            <Link prefetch={false} className="text-link" href="/projects/">
              Browse all studies <ArrowRight size={16} aria-hidden="true" />
            </Link>
            <a className="text-link" href={interviewLink}>
              Discuss an interview <ArrowUpRight size={16} aria-hidden="true" />
            </a>
          </div>
        </div>
      </div>
    </article>
  );
}
