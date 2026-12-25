"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import months from "../../../public/data/retail-monthly.json";

const metrics = ["Sales", "Orders", "Customers"] as const;
const keys = ["sales", "orders", "customers"] as const;
const dates = months.map(({ month }) =>
  new Date(month + "-01T00:00:00Z").toLocaleString("en-GB", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }),
);
const numbers = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 0 });
const x = (i: number) => (100 * i) / (months.length - 1);

export function RetailChart() {
  const [metric, setMetric] = useState(0);
  const [index, setIndex] = useState(months.length - 1);
  const current = months[index];
  const previous = months[index - 1];
  const values = months.map(row => row[keys[metric]]);
  const step = [300000, 750, 500][metric];
  const y = (value: number) => 100 - (100 * value) / (step * 4);
  const points = values.map((value, i) => `${x(i)},${y(value)}`).join(" ");
  const label = (value: number) => (metric === 0 ? "£" : "") + numbers.format(value);
  const description = `${dates[index]}, ${metrics[metric].toLowerCase()} ${label(values[index])}`;
  const change = index && (values[index] / values[index - 1] - 1) * 100;

  const trend = (ratio: number) =>
    `${ratio >= 1 ? "up" : "down"} ${Math.abs(100 * (ratio - 1)).toFixed(1)}%`;

  return (
    <section className="retail-chart" aria-label="Explore monthly online retail results">
      <div className="chart-head">
        <div>
          <p className="chart-eyebrow">Live specimen · 12-month invoice ledger</p>
          <h2 className="chart-title">Online retail</h2>
        </div>
        <div className="chart-switch" role="group" aria-label="Retail measure">
          {metrics.map((name, i) => (
            <button
              type="button"
              key={name}
              aria-pressed={metric === i}
              onClick={() => setMetric(i)}
            >
              {name}
            </button>
          ))}
        </div>
      </div>

      <div className="chart-value" aria-live="polite" aria-atomic="true">
        <span className="sr-only">{metrics[metric]}</span>
        <strong>{label(values[index])}</strong>
        <span className="chart-delta">
          {dates[index]}
          {index > 0 && (
            <span className="block">
              {change > 0 ? "+" : ""}
              {change.toFixed(1)}% vs prior month
            </span>
          )}
        </span>
      </div>

      <div className="plot">
        <div aria-hidden="true">
          {[0, 1, 2, 3, 4].map(n => (
            <div key={n} className="grid-line" style={{ top: `${25 * n}%` }}>
              <span>
                {metric === 0 && n === 0
                  ? "£1.2m"
                  : metric === 0 && n !== 4
                    ? `£${((4 - n) * step) / 1000}k`
                    : label((4 - n) * step)}
              </span>
            </div>
          ))}
          <svg viewBox="0 0 100 100" preserveAspectRatio="none">
            <defs>
              <linearGradient id="sales-fill" x1="0" y1="0" x2="0" y2="1">
                <stop stopColor="#7EC4DC" stopOpacity=".22" />
                <stop offset="1" stopColor="#7EC4DC" stopOpacity="0" />
              </linearGradient>
            </defs>
            <polygon points={`0,100 ${points} 100,100`} fill="url(#sales-fill)" />
            <polyline
              points={points}
              fill="none"
              stroke="#7EC4DC"
              strokeWidth="2.2"
              strokeLinejoin="round"
              vectorEffect="non-scaling-stroke"
            />
          </svg>
          <div className="marker" style={{ left: `${x(index)}%`, top: `${y(values[index])}%` }} />
          {months.map(({ month }, i) => (
            <div
              key={month}
              className={i === index ? "point active" : "point"}
              style={{ left: `${x(i)}%`, top: `${y(values[i])}%` }}
            />
          ))}
          <div className="x-labels">
            {[0, 3, 6, 9, 11].map(i => (
              <span key={i} style={{ left: `${x(i)}%` }}>
                {dates[i].slice(0, 3)}
              </span>
            ))}
          </div>
        </div>
        <input
          aria-label="Select month"
          type="range"
          min={0}
          max={months.length - 1}
          value={index}
          aria-valuetext={description}
          onChange={e => setIndex(Number(e.currentTarget.value))}
          onPointerMove={e => {
            if (e.pointerType !== "mouse") return;
            const rect = e.currentTarget.getBoundingClientRect();
            setIndex(
              Math.round(
                Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width)) *
                  (months.length - 1),
              ),
            );
          }}
        />
      </div>

      <p className="chart-explanation">
        {previous ? (
          <>
            Orders {trend(current.orders / previous.orders)} · Sales per order{" "}
            {trend(current.sales / current.orders / (previous.sales / previous.orders))}
          </>
        ) : (
          "First month in the file. Select a later month to compare."
        )}
      </p>

      <div className="chart-source">
        <span>
          UCI · Dec 2010 – Nov 2011
          <span className="block">Positive sales with a customer ID</span>
        </span>
        <Link prefetch={false} href="/projects/2026-08-15-online-retail-customer-growth/">
          Read study <ArrowUpRight size={15} aria-hidden="true" />
        </Link>
      </div>
    </section>
  );
}
