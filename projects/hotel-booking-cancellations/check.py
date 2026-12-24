"""Independent DuckDB SQL verification against public/data/hotel-cancellations-metrics.json."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
HOTELS_CSV = ROOT / "analysis_data" / "portfolio-sources" / "hotels.csv"
METRICS_JSON = ROOT / "public" / "data" / "hotel-cancellations-metrics.json"
SQL_FILE = Path(__file__).resolve().with_name("check.sql")


def main() -> None:
    metrics = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
    statements = [s.strip() for s in SQL_FILE.read_text(encoding="utf-8").split(";") if s.strip()]
    assert len(statements) == 5, f"Expected 5 SQL statements, got {len(statements)}"

    con = duckdb.connect(":memory:")
    csv_sql = str(HOTELS_CSV).replace("'", "''")
    con.execute(f"CREATE TABLE hotels_raw AS SELECT * FROM read_csv_auto('{csv_sql}', header=true, nullstr=['NA', 'NULL', ''])")

    # 1. Headline & exclusions
    raw_rows, valid_rows, adr_le0, adr_gt1k, zero_n, zero_g, booked_rev, canceled_rev, late_rev = con.execute(statements[0]).fetchone()
    assert raw_rows == metrics["source"]["rawRows"]
    assert valid_rows == metrics["source"]["validCommercialRows"]
    ex = metrics["source"]["exclusionBreakdown"]
    assert adr_le0 == ex["adrLeZero"]
    assert adr_gt1k == ex["adrGt1000"]
    assert zero_n == ex["zeroNights"]
    assert zero_g == ex["zeroGuests"]
    assert abs(booked_rev - metrics["headline"]["totalBookedRevEur"]) <= 0.05
    assert abs(canceled_rev - metrics["headline"]["canceledBookedRevEur"]) <= 0.05
    assert abs(late_rev - metrics["headline"]["lateCancelRevEur"]) <= 0.05

    # 2. Non Refund audit
    nr_rows, nr_canceled, nr_dups, nr_prt, nr_go = con.execute(statements[1]).fetchone()
    nr = metrics["nonRefundAudit"]
    assert nr_rows == nr["rawRows"]
    assert nr_canceled == nr["rawCanceled"]
    assert nr_dups == nr["exactDuplicateRows"]
    assert nr_prt == nr["prtCountryRows"]
    assert nr_go == nr["groupsAndOfflineTaRows"]

    # 3. Segment exposure
    seg_rows = con.execute(statements[2]).fetchall()
    by_seg = {r["segment"]: r for r in metrics["segmentExposure"]}
    for seg, bookings, nights, b_rev, c_rev, l_rev, c_pct in seg_rows:
        ref = by_seg[seg]
        assert bookings == ref["bookings"]
        assert nights == ref["nights"]
        assert abs(b_rev - ref["bookedRevEur"]) <= 0.05
        assert abs(c_rev - ref["canceledRevEur"]) <= 0.05
        assert abs(l_rev - ref["lateCancelRevEur"]) <= 0.05
        assert abs(c_pct - ref["cancelRatePct"]) <= 0.02

    # 4. Lead-time bands (No Deposit)
    lead_rows = con.execute(statements[3]).fetchall()
    by_band = {r["leadBand"]: r for r in metrics["leadTimeBands"]}
    for band, bookings, c_pct, c_rev in lead_rows:
        ref = by_band[band]
        assert bookings == ref["bookings"]
        assert abs(c_pct - ref["cancelRatePct"]) <= 0.02
        assert abs(c_rev - ref["canceledRevEur"]) <= 0.05

    # 5. Temporal split & leakage audit
    tr_n, tr_pct, te_n, te_pct, rc_n, rc_pct, bc_n, bc_pct = con.execute(statements[4]).fetchone()
    bt = metrics["temporalBacktest"]
    la = metrics["leakageAudit"]
    assert tr_n == bt["trainRows"]
    assert abs(tr_pct - bt["trainCancelRatePct"]) <= 0.02
    assert te_n == bt["testRows"]
    assert abs(te_pct - bt["testCancelRatePct"]) <= 0.02
    assert rc_n == la["roomChanged"]["rows"]
    assert abs(rc_pct - la["roomChanged"]["cancelRatePct"]) <= 0.02
    assert bc_n == la["bookingChangesPositive"]["rows"]
    assert abs(bc_pct - la["bookingChangesPositive"]["cancelRatePct"]) <= 0.02

    print("DuckDB SQL verification passed: headline, Non Refund audit, segments, lead bands, split, and leakage match.")


if __name__ == "__main__":
    main()
