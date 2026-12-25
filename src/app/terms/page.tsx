import { contactEmail } from "@/lib/profile";

export const metadata = {
  alternates: { canonical: "/terms/" },
  title: "Terms of Service",
  description: "Terms for using Hadi Budhy’s portfolio website.",
};

export default function TermsPage() {
  return (
    <article className="shell legal-page">
      <p className="section-kicker section-kicker--accent">Legal</p>
      <h1 className="display">Terms of Service</h1>
      <div className="legal-body">
        <p>
          By using this portfolio, you agree to use its content for personal, professional, and
          informational purposes.
        </p>
        <h2>Portfolio content</h2>
        <p>
          Case studies, writing, images, and code samples are provided to describe analytical work.
          They are not financial, legal, medical, or operational advice.
        </p>
        <h2>Accuracy and availability</h2>
        <p>
          Reasonable care is taken to keep the site accurate, but content may change and the site
          may occasionally be unavailable. No guarantee is made that every page is complete or
          current.
        </p>
        <h2>Contact</h2>
        <p>
          Questions about the portfolio can be sent to{" "}
          <a href={`mailto:${contactEmail}`}>{contactEmail}</a>.
        </p>
      </div>
    </article>
  );
}
