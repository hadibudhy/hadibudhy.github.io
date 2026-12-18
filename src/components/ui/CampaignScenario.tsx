"use client";

import { useState } from "react";
import { metrics } from "../../../public/data/evidence/experiment-metrics.json";

const { treatment_users: assigned, control_users: control } = metrics.visit_itt;
const a = metrics.treatment_conversions / assigned;
const b = metrics.control_conversions / control;
const lift = a - b;
const halfWidth = 1.96 * Math.sqrt(a * (1 - a) / assigned + b * (1 - b) / control);
const money = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2, minimumFractionDigits: 2 });

export function CampaignScenario() {
  const [margin, setMargin] = useState("");
  const [spend, setSpend] = useState("");
  const validMargin = Number(margin) > 0 && Number.isFinite(Number(margin));
  const validSpend = spend !== "" && Number(spend) >= 0 && Number.isFinite(Number(spend));
  const contribution = Number(margin) * 100000;
  const low = contribution * (lift - halfWidth);
  const high = contribution * (lift + halfWidth);
  const cost = Number(spend);

  return (
    <section className="case-tool" aria-labelledby="scenario-title">
      <h2 id="scenario-title">Would the extra conversions cover the spend?</h2>
      <p>Enter your own assumptions for 100,000 ad assignments. Use the same currency for both amounts. The benchmark contains no cost data.</p>
      <div className="scenario-inputs">
        <label>Contribution per conversion
          <input type="number" inputMode="decimal" min="0" step="any" value={margin}
            onChange={e => setMargin(e.target.value)} aria-describedby="contribution-help" />
          <span id="contribution-help">After variable costs, before ad spend</span>
        </label>
        <label>Total extra ad spend
          <input type="number" inputMode="decimal" min="0" step="any" value={spend}
            onChange={e => setSpend(e.target.value)} aria-describedby="spend-help" />
          <span id="spend-help">For all 100,000 assignments</span>
        </label>
      </div>
      <div className="scenario-result" role="status" aria-atomic="true">
        {!validMargin || !Number.isFinite(contribution) ?
          <p>Enter a positive contribution to calculate break-even spend.</p> :
          <>
            <p>Break-even spend at the estimated lift is <strong>{money.format(lift * contribution)}</strong>. At the endpoints of the 95% lift interval, it ranges from {money.format(low)} to {money.format(high)}.</p>
            {validSpend ? <p>Net contribution at the estimate is <strong>{money.format(lift * contribution - cost)}</strong>. {cost < low
              ? "Even the lower lift estimate covers this spend."
              : cost > high ? "Even the upper lift estimate falls short."
                : "Break-even falls within the interval. The evidence leaves the decision open."}</p>
              : <p>Enter a nonnegative spend to see net contribution.</p>}
          </>}
      </div>
      <p className="tool-source">Scenario only. The interval varies lift while holding costs and contribution fixed. Inputs stay in this browser.</p>
    </section>
  );
}
