"use client";

import { useState } from "react";
import data from "../../../public/data/retail-account-comparison.json";

const rules = [
  ["spend", "Highest spend"],
  ["orders", "Most orders"],
  ["recency", "Latest purchase"],
] as const;

export function AccountComparison() {
  const [percent, setPercent] = useState(10);
  const choice = data.comparisons.find(row => row.percent === percent)!;
  const { scores, size } = choice;

  return (
    <section className="case-tool" aria-labelledby="comparison-title">
      <h2 id="comparison-title">Which accounts would you review?</h2>
      <p>Choose how many of the 2,718 buyers to include. Each rule uses the first six months to select the same number of accounts.</p>
      <div className="capacity" role="group" aria-label="Share of buyers to review">
        {data.comparisons.map(row => (
          <button type="button" key={row.percent} aria-pressed={percent === row.percent}
            onClick={() => setPercent(row.percent)}>{row.percent}% · {row.size}</button>
        ))}
      </div>
      <div aria-live="polite" aria-atomic="true">
        <div className="comparison-row comparison-heading" aria-hidden="true">
          <span>Selection rule</span><span>Later sales share</span><span>Returned</span>
        </div>
        {rules.map(([key, label]) => {
          const row = scores[key];
          const share = row.sales * 100 / data.laterSales;
          return (
            <div key={key} className="comparison-row">
              <span>{label}</span>
              <span className="comparison-measure">
                <span className="comparison-bar" aria-hidden="true"><span style={{ width: `${share}%` }} /></span>
                <span>{share.toFixed(1)}%<span className="sr-only"> of later sales</span></span>
              </span>
              <span>{row.returned} / {size}<span className="sr-only"> buyers returned</span></span>
            </div>
          );
        })}
        <p className="comparison-note">The two leading lists share <strong>{choice.overlapSpendOrders} accounts</strong>. The spend list covers <strong>{((scores.spend.sales - scores.orders.sales) * 100 / data.laterSales).toFixed(1)} percentage points</strong> more sales. The frequency list includes <strong>{scores.orders.returned - scores.spend.returned} more returning buyers</strong>.</p>
      </div>
      <p className="tool-source">UCI Online Retail · Ranked Dec 2010–May 2011 · Evaluated Jun–Nov 2011</p>
    </section>
  );
}
