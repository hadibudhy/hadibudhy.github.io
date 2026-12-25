"""Independent DuckDB SQL check against public/data/bank-telemarketing-metrics.json."""

from __future__ import annotations

import json
import tempfile
import zipfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
ZIP_PATH = ROOT / "analysis_data" / "raw" / "bank_marketing.zip"
INNER_ZIP = "bank-additional.zip"
INNER_CSV = "bank-additional/bank-additional-full.csv"
METRICS_JSON = ROOT / "public" / "data" / "bank-telemarketing-metrics.json"
SQL_FILE = Path(__file__).resolve().with_name("check.sql")


def main() -> None:
    metrics = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
    statements = [s.strip() for s in SQL_FILE.read_text(encoding="utf-8").split(";") if s.strip()]
    assert len(statements) == 5, f"Expected 5 SQL statements, got {len(statements)}"

    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = Path(tmpdir) / "bank-additional-full.csv"
        with zipfile.ZipFile(ZIP_PATH) as outer:
            with zipfile.ZipFile(outer.open(INNER_ZIP)) as inner:
                csv_path.write_bytes(inner.read(INNER_CSV))

        con = duckdb.connect(":memory:")
        csv_sql = str(csv_path).replace("'", "''")
        con.execute(f"CREATE TABLE bank_raw AS SELECT * FROM read_csv_auto('{csv_sql}', delim=';', header=true)")

        # 1. Raw counts & sentinels
        raw_rows, exact_dups, subs, conv_pct, pdays_999, dur_zero, dur_zero_subs = con.execute(statements[0]).fetchone()
        src = metrics["source"]
        assert raw_rows == src["rawRows"]
        assert exact_dups == src["exactDuplicateRows"]
        assert subs == src["subscriptions"]
        assert abs(conv_pct - src["conversionRatePct"]) <= 0.02
        assert pdays_999 == src["pdaysSentinel999Rows"]
        assert dur_zero == src["zeroDurationRows"]
        assert dur_zero_subs == src["zeroDurationSubs"]

        # 2. Yearly regime summary
        yr_rows = con.execute(statements[1]).fetchall()
        by_yr = {r["year"]: r for r in metrics["yearlyRegime"]}
        for yr, calls, y_subs, y_conv, avg_eur, avg_emp in yr_rows:
            ref = by_yr[yr]
            assert calls == ref["calls"]
            assert y_subs == ref["subscriptions"]
            assert abs(y_conv - ref["conversionRatePct"]) <= 0.02
            assert abs(avg_eur - ref["avgEuribor3m"]) <= 0.002
            assert abs(avg_emp - ref["avgNrEmployed"]) <= 0.2

        # 3. Previous outcome
        po_rows = con.execute(statements[2]).fetchall()
        by_po = {r["value"]: r for r in metrics["segmentBreakdown"]["poutcome"]}
        for po, calls, p_subs, p_conv in po_rows:
            ref = by_po[po]
            assert calls == ref["calls"]
            assert p_subs == ref["subscriptions"]
            assert abs(p_conv - ref["conversionRatePct"]) <= 0.02

        # 4. Campaign band x year (Simpson's paradox)
        cb_rows = con.execute(statements[3]).fetchall()
        for yr, band, calls, c_subs, c_conv in cb_rows:
            ref = next(r for r in metrics["campaignSimpson"]["byYear"][str(yr)] if r["campBand"] == band)
            assert calls == ref["calls"]
            assert c_subs == ref["subscriptions"]
            assert abs(c_conv - ref["conversionRatePct"]) <= 0.02

        # 5. Walk-forward evaluation window
        ev_m, ev_calls, ev_subs, ev_conv = con.execute(statements[4]).fetchone()
        wf = metrics["walkForwardBacktest"]
        assert ev_m == wf["evalMonths"]
        assert ev_calls == wf["evalRows"]
        assert ev_subs == wf["evalSubscriptions"]
        assert abs(ev_conv - wf["evalConversionRatePct"]) <= 0.02

    print("DuckDB SQL check passed: raw counts, yearly regime, poutcome, Simpson's paradox, and walk-forward window match.")


if __name__ == "__main__":
    main()
