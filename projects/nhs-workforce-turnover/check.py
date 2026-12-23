"""Independent DuckDB SQL verification against public/data/nhs-workforce-turnover-metrics.json."""

from __future__ import annotations

import json
import tempfile
import zipfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
TURNOVER_ZIP = ROOT / "analysis_data" / "portfolio-sources" / "nhs-turnover.zip"
BENCHMARK_ZIP = ROOT / "analysis_data" / "portfolio-sources" / "nhs-benchmark.zip"
METRICS_JSON = ROOT / "public" / "data" / "nhs-workforce-turnover-metrics.json"
SQL_FILE = Path(__file__).resolve().with_name("check.sql")

T1_FILE = "Turnover 1. Staff group - NHSE region, annual, Sep-09 to Sep-26.csv"
B1_FILE = "Turnover benchmarking 1. Staff group and organisation, annual, Sep-26.csv"


def main() -> None:
    metrics = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
    statements = [s.strip() for s in SQL_FILE.read_text(encoding="utf-8").split(";") if s.strip()]
    assert len(statements) == 2

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        with zipfile.ZipFile(TURNOVER_ZIP) as zf:
            t1_path = Path(zf.extract(T1_FILE, path=tmp_dir))
        with zipfile.ZipFile(BENCHMARK_ZIP) as zf:
            b1_path = Path(zf.extract(B1_FILE, path=tmp_dir))

        con = duckdb.connect(":memory:")
        t1_sql = str(t1_path).replace("'", "''")
        b1_sql = str(b1_path).replace("'", "''")
        con.execute(f"CREATE TABLE t1_raw AS SELECT * FROM read_csv_auto('{t1_sql}', header=true)")
        con.execute(f"CREATE TABLE b1_raw AS SELECT * FROM read_csv_auto('{b1_sql}', header=true)")

        nat_rows = con.execute(statements[0]).fetchall()
        nat_by_period = {r["period"]: r for r in metrics["nationalSeries"]}
        for period, fte_mean, fte_leavers, fte_rate_pct in nat_rows:
            ref = nat_by_period[period]
            assert abs(fte_mean - ref["fteMean"]) < 0.2, (period, fte_mean, ref["fteMean"])
            assert abs(fte_leavers - ref["fteLeavers"]) < 0.2, (period, fte_leavers, ref["fteLeavers"])
            assert fte_rate_pct == ref["fteRatePct"], (period, fte_rate_pct, ref["fteRatePct"])

        cl_rows = con.execute(statements[1]).fetchall()
        cl_by_name = {r["cluster"]: r for r in metrics["providerBenchmark"]["clusters"]}
        for cl, matched_orgs, crude_pct, exp_pct, excess_pp in cl_rows:
            ref = cl_by_name[cl]
            assert matched_orgs == ref["matchedOrgs"], (cl, matched_orgs, ref["matchedOrgs"])
            assert crude_pct == ref["crudeRatePct"], (cl, crude_pct, ref["crudeRatePct"])
            assert exp_pct == ref["expectedFromMixPct"], (cl, exp_pct, ref["expectedFromMixPct"])
            assert excess_pp == ref["withinGroupExcessPp"], (cl, excess_pp, ref["withinGroupExcessPp"])

    print("DuckDB SQL verification passed: national series and 201-provider cluster decomposition match.")


if __name__ == "__main__":
    main()
