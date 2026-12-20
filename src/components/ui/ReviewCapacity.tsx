"use client";

import { useState } from "react";
import { final } from "../../../public/data/fresh-retail-metrics.json";

const budgets = ["2500", "5000", "10000"] as const;
const number = new Intl.NumberFormat("en-US");
const coverage = (hours: number) => (hours / final.targetHours * 100).toFixed(2);

export function ReviewCapacity() {
  const [budget, setBudget] = useState<(typeof budgets)[number]>("5000");
  const [local, setLocal] = useState(true);
  const row = final.capacities[budget];
  const rule = local ? row.quota : row.partial28;
  const model = local ? row.localModel : row.model;
  const entries = [
    ["28-day rule", rule],
    ["Boosted model", model],
  ] as const;
  const places = Number(budget);
  return (
    <section className="case-tool fresh-tool" aria-labelledby="review-capacity">
      <h2 id="review-capacity">How far can a weekly review list reach?</h2>
      <p>Each review checks one product at one store. The rule ranks pairs by stockout flags on partially affected days over the past 28 days. The model predicts those flags for next week. Choose a budget out of 50,000 pairs.</p>
      <div className="capacity" role="group" aria-label="Weekly reviews">
        {budgets.map(value => (
          <button key={value} type="button" aria-pressed={value === budget} onClick={() => setBudget(value)}>
            {number.format(Number(value))}
          </button>
        ))}
      </div>
      <label className="quota-toggle">
        <input type="checkbox" checked={local} onChange={event => setLocal(event.target.checked)} />
        Allocate reviews by store assortment size
      </label>
      <div aria-live="polite" aria-atomic="true">
        <div className="coverage-scale" aria-hidden="true"><span>Share of flagged hours</span><span>0 – 100%</span></div>
        {entries.map(([name, entry]) => (
          <div key={name} className="coverage-method">
            <div><strong>{name}</strong><strong>{coverage(entry.hours)}%</strong></div>
            <div className="coverage-track" aria-hidden="true">
              <span style={{width: `${coverage(entry.hours)}%`}} />
            </div>
            <div><span>{number.format(entry.hours)} flagged hours</span><span>{entry.stores} stores</span></div>
          </div>
        ))}
        <p className="coverage-tradeoff">
          {local
            ? <>Compared with one central list, local quotas let the 28-day rule reach <strong>{rule.stores - row.partial28.stores} more stores</strong> while covering <strong>{number.format(row.partial28.hours - rule.hours)} fewer flagged hours</strong>.</>
            : <>With {number.format(places)} reviews, random selection would cover {100 * places / 50000}% on average. Even knowing the outcome in advance, the most a central list could cover was <strong>{coverage(row.ceiling.hours)}%</strong>.</>}
        </p>
      </div>
      <p className="tool-source">26 June – 2 July 2024 · Coverage counts the week’s {number.format(final.targetHours)} stockout flags on days with 1–15 of 16 daytime slots flagged. The comparison measures where flags occurred, not how many a review could prevent.</p>
    </section>
  );
}
