"use client";

import { useState } from "react";
import { channels } from "../../../public/data/olist-revops-metrics.json";

const sources = [
  ["organic_search", "Organic search"],
  ["paid_search", "Paid search"],
  ["social", "Social"],
] as const;
const windows = ["d14", "d30", "d60"] as const;
const count = new Intl.NumberFormat("en-US");

export function SellerFunnel() {
  const [windowKey, setWindowKey] = useState<typeof windows[number]>("d30");
  const [adjusted, setAdjusted] = useState(false);
  return (
    <section className="case-tool" aria-labelledby="seller-window">
      <h2 id="seller-window">Does the leading channel change?</h2>
      <p>Keep the first 30 days to close a deal fixed. Change how long each seller has to record a purchase that was eventually delivered.</p>
      <div className="capacity" role="group" aria-label="Days after winning">
        {windows.map(key => (
          <button type="button" key={key} aria-pressed={windowKey === key}
            onClick={() => setWindowKey(key)}>{key.slice(1)} days</button>
        ))}
      </div>
      <label className="quota-toggle"><input type="checkbox" checked={adjusted}
        onChange={event => setAdjusted(event.target.checked)} />Use the same monthly lead mix for every channel</label>
      <div aria-live="polite" aria-atomic="true">
        <div className="coverage-scale"><span>{adjusted ? "Adjusted" : "Observed"} activation per lead</span><span>0 – 5%</span></div>
        {sources.map(([key, label]) => {
          const row = channels[key];
          const active = row[windowKey].active;
          const percent = 100 * (adjusted ? row.adjusted[windowKey] : active / row.leads);
          return (
            <div className="coverage-method" key={key}>
              <div><strong>{label}</strong><strong>{percent.toFixed(2)}%</strong></div>
              <div className="coverage-track" aria-hidden="true"><span style={{width: `${percent * 20}%`}} /></div>
              <div><span>{count.format(row.leads)} leads · {row.wins} wins</span><span>{active} linked sellers</span></div>
            </div>
          );
        })}
      </div>
      <p className="tool-source">Counts always show the original sample. Adjusted rates weight each contact month by its share of all 3,968 leads across these channels. An unmatched seller may still have sold elsewhere or outside the observed records.</p>
    </section>
  );
}
