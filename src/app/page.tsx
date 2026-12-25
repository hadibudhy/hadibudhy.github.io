import Image from "next/image";
import Link from "next/link";
import { ArrowDown, ArrowRight, ArrowUpRight } from "lucide-react";
import { RetailChart } from "@/components/ui/RetailChart";
import { getAllProjects, type Capability, type Project } from "@/lib/mdx";
import taxonomy from "@/lib/project-taxonomy.json";
import { contactEmail, githubProfile, interviewLink } from "@/lib/profile";

const LEAD_CASE_ID = "nyc-mobility-lakehouse";
const VISUAL_FLAGSHIP_IDS = [
  "antisocial-punishment-cooperation",
  "hotel-booking-cancellations",
  "bank-telemarketing-targeting",
  "emergency-care",
  "fresh-retail",
  "zambia-pricing-experiment",
] as const;

const capabilityDetails: Record<Capability, { scope: string; tools: string }> = {
  "data-engineering": {
    scope: "Partitioned Parquet lakehouses, idempotent ingestion pipelines, checkpointed refreshes, and replay-tested schema contracts.",
    tools: "DuckDB · Python · Parquet · ZSTD",
  },
  "analytics-engineering": {
    scope: "Dimensional modeling, ordered funnel definitions, period-aligned financial marts, and automated SQL quality tests.",
    tools: "dbt · SQL · Data contracts",
  },
  "business-intelligence": {
    scope: "Shared KPI definitions, mix-adjusted executive reporting, cohort retention tracking, and transparent reporting-coverage tables.",
    tools: "SQL · KPI design · Mix adjustment",
  },
  "data-analytics": {
    scope: "Structured decomposition of rate versus volume shifts, anomaly audits, capacity trade-offs, and decision-ready case memos.",
    tools: "Python · SQL · Causal diagnostics",
  },
  "data-science": {
    scope: "Time-aware validation, leakage checks, randomized experiment analysis, threshold tuning, and benchmarking ML against simple rules.",
    tools: "LightGBM · scikit-learn · Bootstrap CI",
  },
  "applied-ai": {
    scope: "Auditable routing prototypes, playbook retrieval with explicit citations, deterministic fallbacks, and human-in-the-loop escalation.",
    tools: "FastAPI · Evaluation slices · Guardrails",
  },
};

const standards = [
  {
    index: "01",
    title: "Frame the decision before touching data",
    text: "Every analysis opens with the real trade-off, the decision owner, and what evidence would actually change the recommendation.",
  },
  {
    index: "02",
    title: "Audit denominators, joins, and refresh contracts",
    text: "Row counts hide bugs. I test event ordering, filing periods, vendor fees, and replay integrity so headline totals cannot drift silently.",
  },
  {
    index: "03",
    title: "Benchmark against simple, honest baselines",
    text: "When a 3-field rule outperforms a macro-aware ML model across 19 future months, the right engineering call is to ship the rule.",
  },
  {
    index: "04",
    title: "Ship reproducible evidence alongside prose",
    text: "Published studies link directly to source code, hash-checked chart manifests (JSON), interactive tools, and clear analytical limitations.",
  },
] as const;

function Brief({ project }: { project: Project }) {
  const { meta } = project;
  return (
    <div className="flagship-brief">
      {meta.problem && (
        <div className="brief-row">
          <span className="brief-label">Problem</span>
          <p className="brief-text">{meta.problem}</p>
        </div>
      )}
      <div className="brief-row">
        <span className="brief-label brief-label--finding">Discovery</span>
        <p className="brief-text brief-text--strong">{meta.result}</p>
      </div>
      <div className="brief-row">
        <span className="brief-label brief-label--decision">Decision</span>
        <p className="brief-text">{meta.decision}</p>
      </div>
    </div>
  );
}

export default function Home() {
  const projects = getAllProjects();
  const featured = projects.filter(p => p.meta.featured);
  const byCaseId = new Map(featured.map(p => [p.meta.caseId, p]));

  const lead = byCaseId.get(LEAD_CASE_ID) ?? featured[0];
  const gridFlagships = VISUAL_FLAGSHIP_IDS.map(id => byCaseId.get(id)).filter(
    (p): p is Project => Boolean(p),
  );
  const shownIds = new Set([lead?.meta.caseId, ...gridFlagships.map(p => p.meta.caseId)]);
  const indexFlagships = featured.filter(p => !shownIds.has(p.meta.caseId));
  const capabilityKeys = Object.keys(taxonomy.capabilities) as Capability[];

  return (
    <div className="shell">
      <section className="hero">
        <div className="hero-copy">
          <div className="hero-eyebrow">
            <Image
              className="hero-avatar"
              src="/images/profile-illustration.jpg"
              width={44}
              height={44}
              alt=""
              priority
            />
            <span className="hero-eyebrow-text">
              <strong className="hero-eyebrow-name">Hadi Budhy</strong> · Data Engineering, Analytics &amp; Data Science
            </span>
          </div>
          <h1 className="display">
            Turning messy data into <em>defensible decisions.</em>
          </h1>
          <p className="lead">
            I bring 5+ years of experience across business intelligence, customer analytics, and
            automation—building reliable SQL and dbt pipelines, defining shared KPIs, and testing
            statistical and ML models against operational trade-offs.
          </p>
          <div className="hero-links">
            <a className="solid-link" href="#proof">
              Selected work <ArrowDown size={16} aria-hidden="true" />
            </a>
            <Link prefetch={false} className="outline-link" href="/projects/">
              All {projects.length} studies <ArrowRight size={16} aria-hidden="true" />
            </Link>
            <Link prefetch={false} className="text-link" href="/about/">
              About me <ArrowRight size={15} aria-hidden="true" />
            </Link>
          </div>
          <div className="proof-strip" aria-label="Portfolio scope summary">
            <div className="proof-stat">
              <strong>5+ yrs</strong>
              <span>BI, customer analytics &amp; automation</span>
            </div>
            <div className="proof-stat">
              <strong>{projects.length} studies</strong>
              <span>Reproducible code &amp; JSON manifests</span>
            </div>
            <div className="proof-stat">
              <strong>{capabilityKeys.length} disciplines</strong>
              <span>Lakehouse engineering to causal testing</span>
            </div>
          </div>
        </div>
        <RetailChart />
      </section>

      <section id="proof" className="section-rule">
        <div className="section-header">
          <div className="section-heading">
            <span className="section-kicker section-kicker--accent">01 · Selected work</span>
            <h2 className="section-title">Flagship studies</h2>
          </div>
          <Link prefetch={false} className="text-link" href="/projects/">
            All {projects.length} projects <ArrowRight size={16} aria-hidden="true" />
          </Link>
        </div>
        <p className="work-intro">
          Each study starts with a real operational trade-off, tests competing explanations against
          public records, and ends with a concrete decision.
        </p>

        {lead && (
          <article className="flagship-lead">
            {lead.meta.teaser && (
              <div className="flagship-media">
                <Image
                  src={lead.meta.teaser}
                  width={960}
                  height={540}
                  alt=""
                  priority
                />
              </div>
            )}
            <div className="flagship-lead-body">
              <div className="flagship-lead-head">
                <div className="flagship-meta">
                  <div className="flagship-meta-left">
                    <span className="flagship-num">01</span>
                    <span className="section-kicker">{taxonomy.capabilities[lead.meta.capabilities[0]]}</span>
                    <span className="card-domain">{taxonomy.domains[lead.meta.domains[0]]}</span>
                  </div>
                  <ArrowUpRight className="card-arrow shrink-0" size={20} aria-hidden="true" />
                </div>
                <h3 className="flagship-title">
                  <Link prefetch={false} href={`/projects/${lead.slug}/`}>
                    {lead.meta.title}
                  </Link>
                </h3>
                <div className="flagship-foot">
                  <span className="mono-tools">{lead.meta.tags.slice(0, 4).join(" · ")}</span>
                  <span className="read-cta" aria-hidden="true">
                    Read case study <ArrowRight size={14} />
                  </span>
                </div>
              </div>
              <div className="flagship-lead-brief">
                <Brief project={lead} />
              </div>
            </div>
          </article>
        )}

        <div className="flagship-grid">
          {gridFlagships.map((project, idx) => (
            <article className="flagship-card" key={project.slug}>
              {project.meta.teaser && (
                <div className="flagship-card-media">
                  <Image src={project.meta.teaser} width={960} height={540} alt="" />
                </div>
              )}
              <div className="flagship-content">
                <div className="flagship-meta">
                  <div className="flagship-meta-left">
                    <span className="flagship-num">{String(idx + 2).padStart(2, "0")}</span>
                    <span className="section-kicker">
                      {taxonomy.capabilities[project.meta.capabilities[0]]}
                    </span>
                    <span className="card-domain">
                      {taxonomy.domains[project.meta.domains[0]]}
                    </span>
                  </div>
                  <ArrowUpRight className="card-arrow shrink-0" size={18} aria-hidden="true" />
                </div>
                <h3 className="flagship-title">
                  <Link prefetch={false} href={`/projects/${project.slug}/`}>
                    {project.meta.title}
                  </Link>
                </h3>
                <Brief project={project} />
                <div className="flagship-foot">
                  <span className="mono-tools">{project.meta.tags.slice(0, 3).join(" · ")}</span>
                  <span className="read-cta" aria-hidden="true">
                    Study <ArrowRight size={13} />
                  </span>
                </div>
              </div>
            </article>
          ))}
        </div>

        {indexFlagships.length > 0 && (
          <div className="flagship-index-wrap">
            <div className="flagship-index-head">
              <span className="section-kicker">Additional flagship studies</span>
              <span className="card-domain">
                {String(gridFlagships.length + 2).padStart(2, "0")}–
                {String(featured.length).padStart(2, "0")} of {featured.length} featured
              </span>
            </div>
            <ol className="flagship-index">
              {indexFlagships.map((project, idx) => (
                <li className="ledger-row" key={project.slug}>
                  <span className="flagship-num">
                    {String(gridFlagships.length + 2 + idx).padStart(2, "0")}
                  </span>
                  <div className="ledger-row-title">
                    <Link prefetch={false} href={`/projects/${project.slug}/`}>
                      {project.meta.title}
                    </Link>
                    <span className="ledger-row-meta">
                      {taxonomy.capabilities[project.meta.capabilities[0]]} ·{" "}
                      {taxonomy.domains[project.meta.domains[0]]}
                    </span>
                  </div>
                  <p className="ledger-row-result">{project.meta.result}</p>
                  <ArrowUpRight className="ledger-row-arrow" size={17} aria-hidden="true" />
                </li>
              ))}
            </ol>
          </div>
        )}
      </section>

      <section id="capabilities" className="section-rule">
        <div className="capabilities-layout">
          <div className="capabilities-intro">
            <span className="section-kicker section-kicker--accent">02 · Capabilities</span>
            <h2 className="section-title">End-to-end analytical scope</h2>
            <p className="lead">
              From raw ingestion contracts to executive recommendations and thresholded models—filter
              the library by the capability a role needs most. Studies may span more than one
              capability.
            </p>
          </div>
          <div className="capability-grid">
            {capabilityKeys.map((key, idx) => {
              const count = projects.filter(p => p.meta.capabilities.includes(key)).length;
              const info = capabilityDetails[key];
              return (
                <article className="capability-cell" key={key}>
                  <div className="capability-cell-top">
                    <span className="flagship-num">{String(idx + 1).padStart(2, "0")}</span>
                    <span className="mono-tools">{info.tools}</span>
                  </div>
                  <h3>
                    <Link prefetch={false} href={`/projects/?capability=${key}`}>
                      {taxonomy.capabilities[key]}
                    </Link>
                  </h3>
                  <p>{info.scope}</p>
                  <span className="capability-count" aria-hidden="true">
                    {count} {count === 1 ? "study" : "studies"} <ArrowRight size={13} />
                  </span>
                </article>
              );
            })}
          </div>
        </div>
      </section>

      <section id="profile" className="section-rule">
        <div className="philosophy-layout">
          <div className="philosophy-copy">
            <span className="section-kicker section-kicker--accent">03 · Approach &amp; background</span>
            <h2 className="section-title">Built for scrutiny, written for decision-makers</h2>
            <p className="lead">
              Across 5+ years in business intelligence, customer analytics, and automation, I’ve built
              warehouse pipelines and alerts, defined shared KPIs, and analyzed customer churn.
            </p>
            <p className="lead">
              This portfolio pairs that operational background with independent public-data studies
              structured so recruiters get the decision immediately and technical reviewers can trace
              every number to SQL, Python, and verified JSON manifests.
            </p>
            <Link prefetch={false} className="text-link" href="/about/">
              Read profile &amp; code walkthrough <ArrowRight size={16} aria-hidden="true" />
            </Link>
          </div>
          <ol className="standards-list">
            {standards.map(item => (
              <li className="standard-row" key={item.index}>
                <span className="flagship-num">{item.index}</span>
                <div>
                  <h3>{item.title}</h3>
                  <p>{item.text}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section id="contact" className="contact-band-wrap" aria-labelledby="contact-heading">
        <div className="contact-band">
          <div>
            <p className="section-kicker">04 · Contact</p>
            <h2 id="contact-heading">Let’s discuss a role or walk through the work.</h2>
            <p className="contact-lead">
              I’d be happy to step through a data pipeline, a reporting model, or an experiment—how
              it was tested, what broke, and why I made the final recommendation.
            </p>
          </div>
          <div className="contact-actions">
            <a className="solid-link solid-link--light" href={interviewLink}>
              Email me about an interview <ArrowUpRight size={16} aria-hidden="true" />
            </a>
            <div className="contact-links-list">
              <span>
                Email: <a href={`mailto:${contactEmail}`}>{contactEmail}</a>
              </span>
              <span>
                GitHub:{" "}
                <a href={githubProfile}>
                  github.com/hadibudhy <ArrowUpRight size={13} aria-hidden="true" />
                </a>
              </span>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
