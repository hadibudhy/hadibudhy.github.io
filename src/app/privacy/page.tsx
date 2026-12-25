export const metadata = {
  alternates: { canonical: "/privacy/" },
  title: "Privacy Policy",
  description: "Privacy information for Hadi Budhy’s portfolio website.",
};

export default function PrivacyPage() {
  return (
    <article className="shell legal-page">
      <p className="section-kicker section-kicker--accent">Legal</p>
      <h1 className="display">Privacy Policy</h1>
      <div className="legal-body">
        <p>
          This portfolio is a static website. It does not require an account and does not
          intentionally collect sensitive personal information.
        </p>
        <h2>Contact links</h2>
        <p>
          If you choose to email Hadi Budhy, your message and contact details are handled by your
          email provider. The portfolio does not store or sell those details.
        </p>
        <h2>Analytics and hosting</h2>
        <p>
          The site is hosted on GitHub Pages. GitHub may process technical request data under its
          own policies. No advertising or behavioral tracking is intentionally embedded in this
          portfolio.
        </p>
        <h2>Updates</h2>
        <p>
          This policy may change when the site’s data practices change. The current version is
          published on this page.
        </p>
      </div>
    </article>
  );
}
