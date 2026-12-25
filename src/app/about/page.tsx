import Link from "next/link";
import Image from "next/image";
import { ArrowUpRight } from "lucide-react";
import { codeBase, contactEmail, githubProfile, interviewLink, positioning } from "@/lib/profile";

export const metadata = {
  title: "About me",
  description: positioning,
  alternates: { canonical: "/about/" },
  openGraph: { title: "About Hadi Budhy", description: positioning, url: "/about/" },
};

const modelCode = `${codeBase}/blob/master/projects/fake-job-detection/fake_job_ml_v2.py`;
const practiceAreas = [
  {
    index: "01",
    title: "Data & analytics engineering",
    text: "Warehouse pipelines, dbt SQL models, automated alerts, partitioned Parquet storage, and replay tests that protect buyer attribution and period alignment.",
  },
  {
    index: "02",
    title: "Business intelligence & KPI systems",
    text: "Shared metric definitions, mix-adjusted comparisons, reporting-coverage diagnostics, and executive summaries built to withstand follow-up questions.",
  },
  {
    index: "03",
    title: "Customer analytics, stats & ML",
    text: "Churn and retention analysis, randomized experiment evaluation, leakage-free validation, and thresholded fraud or risk models sized to human review capacity.",
  },
] as const;

const steps = [
  {
    title: "Validate the source",
    lines: "L45-L50",
    text: "I checked the file hash and label counts. Only 866 of 17,880 job posts were fraudulent. A model that missed every scam could still reach 95.2% accuracy.",
  },
  {
    title: "Build the features",
    lines: "L52-L107",
    text: "I combined the job text with signals such as missing profile fields. I separated training, validation and test posts before fitting the encoders.",
  },
  {
    title: "Compare the models",
    lines: "L113-L143",
    text: "I trained a text-only logistic regression and a LightGBM model that also used profile features. I compared how many scams each caught and how many posts a reviewer would need to inspect.",
  },
  {
    title: "Set the review threshold",
    lines: "L149-L161",
    text: "I chose the LightGBM threshold on validation data. On the historical test set, it flagged 130 posts and caught 126 scams. The text model caught 26 more but required 84 more reviews.",
  },
];

export default function AboutPage() {
  return (
    <div className="shell profile">
      <header className="profile-header">
        <div>
          <p className="section-kicker section-kicker--accent">
            Data engineering, analytics &amp; data science
          </p>
          <h1 className="display">Hadi Budhy</h1>
          <p className="lead">
            I have 5+ years in business intelligence, customer analytics and automation. I’ve built
            warehouse pipelines and alerts, defined shared KPIs and analyzed customer churn.
          </p>
          <p className="lead">
            In my independent projects, I take a business question from raw data through analysis
            and model evaluation. I use SQL, dbt and DuckDB for data modeling, and Python for
            statistics and machine learning.
          </p>
          <div className="hero-links">
            <a className="solid-link" href={interviewLink}>
              Discuss an interview <ArrowUpRight size={16} aria-hidden="true" />
            </a>
            <Link prefetch={false} className="outline-link" href="/projects/">
              Browse all case studies
            </Link>
          </div>
          <div className="profile-links">
            <a href={`mailto:${contactEmail}`}>{contactEmail}</a>
            <a href={githubProfile}>GitHub</a>
          </div>
        </div>
        <div className="profile-portrait-frame">
          <Image
            width={320}
            height={425}
            priority
            src="/images/profile-illustration.jpg"
            alt="Illustration of Hadi Budhy on a coastal trail"
          />
        </div>
      </header>

      <section className="section-rule" aria-labelledby="practice-areas">
        <p className="section-kicker section-kicker--accent">Core focus</p>
        <h2 className="section-title mt-2" id="practice-areas">
          How I contribute across the data stack
        </h2>
        <div className="practice-grid">
          {practiceAreas.map(area => (
            <article className="practice-cell" key={area.index}>
              <span className="flagship-num">{area.index}</span>
              <h3>{area.title}</h3>
              <p>{area.text}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="section-rule independent" aria-labelledby="workflow">
        <p className="section-kicker section-kicker--accent mb-2">End-to-end case study</p>
        <h2 className="section-title" id="workflow">
          From job postings to a fraud review queue
        </h2>
        <p className="lead">
          How many suspicious posts can a team catch with limited review time? Each step links to
          the code behind my analysis.
        </p>
        <ol>
          {steps.map(({ title, lines, text }) => (
            <li className="project-example" key={title}>
              <a className="text-link" href={`${modelCode}#${lines}`}>
                {title}
                <ArrowUpRight size={16} aria-hidden="true" />
              </a>
              <p>{text}</p>
            </li>
          ))}
        </ol>
        <Link prefetch={false} className="text-link" href="/projects/2026-05-10-fake-job-detection/">
          Read the fraud screening study <ArrowUpRight size={16} aria-hidden="true" />
        </Link>
      </section>

      <section className="section-rule">
        <p className="section-kicker section-kicker--accent mb-2">Engineering proof</p>
        <h2 className="section-title">Pipelines and reporting</h2>
        <p className="lead">
          One change to an event file can leave the purchase count unchanged while crediting the
          wrong customer. My dbt test checks the buyer, price and funnel steps after a refresh.
        </p>
        <div className="profile-links">
          <Link prefetch={false} href="/projects/2026-09-05-product-event-foundation/">
            Event pipeline
          </Link>
          <Link prefetch={false} href="/projects/2026-08-15-online-retail-customer-growth/">
            Retail analysis
          </Link>
          <a className="inline-flex items-center gap-1" href={`${codeBase}/tree/master/analytics/models`}>
            SQL models <ArrowUpRight size={13} aria-hidden="true" />
          </a>
          <a className="inline-flex items-center gap-1" href={`${codeBase}/blob/master/scripts/check_event_replay.py`}>
            Replay test <ArrowUpRight size={13} aria-hidden="true" />
          </a>
          <a className="inline-flex items-center gap-1" href={`${codeBase}/blob/master/scripts/recheck_sources.py`}>
            Source checks <ArrowUpRight size={13} aria-hidden="true" />
          </a>
          <a className="inline-flex items-center gap-1" href={`${codeBase}/blob/master/.github/workflows/nextjs.yml`}>
            Build workflow <ArrowUpRight size={13} aria-hidden="true" />
          </a>
        </div>
      </section>
    </div>
  );
}
