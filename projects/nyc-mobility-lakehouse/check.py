"""Independent SQL verification of published NYC Mobility Lakehouse metrics."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from config import METRICS_PATH, RAW_TAXI_PARQUET, RAW_ZONES_CSV, sql_path


def main() -> None:
    if not METRICS_PATH.exists():
        raise SystemExit(f"Missing metrics file: {METRICS_PATH}")
    if not RAW_TAXI_PARQUET.exists() or not RAW_ZONES_CSV.exists():
        raise SystemExit("Raw NYC TLC inputs not found under analysis_data/raw/.")

    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    sql_template = (HERE / "check.sql").read_text(encoding="utf-8")
    query = sql_template.format(RAW_PARQUET=sql_path(RAW_TAXI_PARQUET), RAW_ZONES=sql_path(RAW_ZONES_CSV))

    con = duckdb.connect()
    try:
        cols_desc = con.execute(query)
        cols = [d[0] for d in cols_desc.description]
        row = dict(zip(cols, cols_desc.fetchone()))
    finally:
        con.close()

    dq = metrics["data_quality"]
    cbd = metrics["cbd_rollout"]
    vendor = metrics["vendor_reconciliation"]

    comparisons = [
        ("total_rows", row["total_rows"], dq["bronze_rows"]),
        ("flex_fare_rows", row["flex_fare_rows"], dq["flex_fare_rows"]),
        ("delayed_upload_rows", row["delayed_upload_rows"], dq["delayed_upload_rows"]),
        ("out_of_month_rows", row["out_of_month_rows"], dq["out_of_month_rows"]),
        ("negative_duration_rows", row["negative_duration_rows"], dq["negative_duration_rows"]),
        ("over_24h_rows", row["over_24h_rows"], dq["over_24h_rows"]),
        ("over_200mi_rows", row["over_200mi_rows"], dq["over_200mi_rows"]),
        ("nonpositive_money_rows", row["nonpositive_money_rows"], dq["nonpositive_money_rows"]),
        ("vendor1_naive_mismatch", row["vendor1_naive_mismatch"], vendor["vendor1_naive_mismatch"]),
        ("vendor1_norm_mismatch", row["vendor1_norm_mismatch"], vendor["vendor1_norm_mismatch"]),
        ("vendor2_exact_match", row["vendor2_exact_match"], vendor["vendor2_exact_match"]),
        ("cbd_positive_rows", row["cbd_positive_rows"], cbd["positive_rows"]),
        ("cbd_reversal_rows", row["cbd_reversal_rows"], cbd["reversal_rows"]),
        ("cbd_net_revenue", float(row["cbd_net_revenue"]), float(cbd["net_revenue_usd"])),
        ("cbd_pre_launch_rows", row["cbd_pre_launch_rows"], cbd["pre_launch_rows"]),
        ("cbd_pre_launch_amount", float(row["cbd_pre_launch_amount"]), float(cbd["pre_launch_amount_usd"])),
        ("unmapped_zone_rows", row["unmapped_zone_rows"], dq["unmapped_zone_rows"]),
    ]

    errors: list[str] = []
    for name, actual, expected in comparisons:
        if isinstance(actual, float):
            if abs(actual - expected) > 0.01:
                errors.append(f"{name}: SQL={actual} vs metrics={expected}")
        elif int(actual) != int(expected):
            errors.append(f"{name}: SQL={actual} vs metrics={expected}")

    if errors:
        raise SystemExit("Verification failed:\n" + "\n".join(errors))
    print(f"NYC Mobility Lakehouse SQL check passed: {len(comparisons)} checks matched exactly.")


if __name__ == "__main__":
    main()
