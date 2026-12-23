"""Independent DuckDB SQL verification against public/data/zambia-pricing-metrics.json."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
PHASE1_CSV = ROOT / "analysis_data" / "portfolio-sources" / "zambia-phase1.csv"
PHASE2_CSV = ROOT / "analysis_data" / "portfolio-sources" / "zambia-phase2.csv"
METRICS_JSON = ROOT / "public" / "data" / "zambia-pricing-metrics.json"
SQL_FILE = Path(__file__).resolve().with_name("check.sql")


def main() -> None:
    metrics = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
    statements = [s.strip() for s in SQL_FILE.read_text(encoding="utf-8").split(";") if s.strip()]
    assert len(statements) == 4

    con = duckdb.connect(":memory:")
    p1_sql = str(PHASE1_CSV).replace("'", "''")
    p2_sql = str(PHASE2_CSV).replace("'", "''")
    con.execute(f"CREATE TABLE phase1_raw AS SELECT * FROM read_csv_auto('{p1_sql}', header=true, all_varchar=true)")
    con.execute(f"CREATE TABLE phase2_raw AS SELECT * FROM read_csv_auto('{p2_sql}', header=true, all_varchar=true)")

    arm_rows = con.execute(statements[0]).fetchall()
    by_arm = {r["discount"]: r for r in metrics["phase2Arms"]}
    for discount, households, purchased, uptake_pct, min_eff, max_eff in arm_rows:
        ref = by_arm[discount]
        assert households == ref["households"]
        assert purchased == ref["purchased"]
        assert uptake_pct == ref["uptakePct"]
        assert min_eff == max_eff == ref["effectivePriceZmw"]

    miss_wtp, miss_buyers, eq_eff, gt_eff, lt_eff = con.execute(statements[1]).fetchone()
    audit = metrics["statedWtpAudit"]
    assert miss_wtp == audit["missingCount"]
    assert miss_buyers == audit["missingAmongBuyers"]
    assert eq_eff == audit["nonBuyersStatedEqEffectivePrice"]
    assert gt_eff == audit["nonBuyersStatedGtEffectivePrice"]
    assert lt_eff == audit["buyersStatedLtEffectivePrice"]

    comm_rows = con.execute(statements[2]).fetchall()
    by_comm_arm = {(r["community"], r["discount"]): r for r in metrics["communitySubgroups"]["arms"]}
    for comm, discount, households, purchased, uptake_pct in comm_rows:
        ref = by_comm_arm[(comm, discount)]
        assert households == ref["households"]
        assert purchased == ref["purchased"]
        assert uptake_pct == ref["uptakePct"]

    p1_rows = con.execute(statements[3]).fetchall()
    by_p1 = {r["discount"]: r for r in metrics["phase1Context"]["arms"]}
    for discount, households, purchased, uptake_pct in p1_rows:
        ref = by_p1[discount]
        assert households == ref["households"]
        assert purchased == ref["purchased"]
        assert uptake_pct == ref["uptakePct"]

    print("DuckDB SQL verification passed: Phase 2 arms, WTP audit, communities, and Phase 1 match.")


if __name__ == "__main__":
    main()
