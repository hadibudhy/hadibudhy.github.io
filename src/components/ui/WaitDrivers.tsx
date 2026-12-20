"use client";

import { useState } from "react";
import { drivers, years } from "../../../public/data/emergency-care-metrics.json";

const thresholds = [
  { hours: 4, field: "NumberOver4HoursEpisode", index: 2 },
  { hours: 8, field: "NumberOver8HoursEpisode", index: 3 },
  { hours: 12, field: "NumberOver12HoursEpisode", index: 4 },
] as const;
const number = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 0 });

export function WaitDrivers() {
  const [threshold, setThreshold] = useState<typeof thresholds[number]>(thresholds[0]);
  const row = drivers[threshold.field];
  const share = 100 * row.rate / row.change;
  return (
    <section className="case-tool wait-tool" aria-labelledby="wait-drivers">
      <h2 id="wait-drivers">What changed across 30 emergency departments?</h2>
      <p>Choose a threshold to compare two consecutive 52-week periods. A longer visit also counts at each shorter threshold.</p>
      <div role="group" className="capacity" aria-label="Visit duration">
        {thresholds.map(t => (
          <button type="button" key={t.hours} aria-pressed={threshold.hours === t.hours}
            onClick={() => setThreshold(t)}>Over {t.hours}h</button>
        ))}
      </div>
      <div aria-live="polite" aria-atomic="true">
        {years.map(y => (
          <div className="wait-year" key={y.lastWeek}>
            <span>To {y.lastWeek.slice(0,4)}</span>
            <strong>{number.format(y.totals[threshold.index])} visits</strong>
            <span>{(100*y.totals[threshold.index]/y.totals[0]).toFixed(1)}%</span>
          </div>
        ))}
        <p>There were <strong>{number.format(row.change)} more visits over {threshold.hours} hours</strong>. Changes in the delay rate within sites accounted for {share.toFixed(1)}% of the increase.</p>
        <div className="wait-split" aria-hidden="true"><span style={{width: `${share}%`}} /></div>
        <div className="wait-key"><span>Rate · {number.format(row.rate)}</span><span>Volume · {number.format(row.volume)}</span></div>
      </div>
      <p className="tool-source">Unplanned attendances · Years ending 7 Dec 2025 and 6 Dec 2026. The split is an accounting estimate, not a measure of preventable delays.</p>
    </section>
  );
}
