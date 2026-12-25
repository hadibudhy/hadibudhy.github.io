"""Independent DuckDB SQL verification of published metrics."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
RAW_CSV = REPO_ROOT / "analysis_data" / "raw" / "herrmann_thoeni_gaechter_2008.csv"
METRICS_PATH = REPO_ROOT / "public" / "data" / "antisocial-punishment-cooperation-metrics.json"


def _sql_path(p: Path) -> str:
    return str(p.resolve()).replace("\\", "/").replace("'", "''")


def main() -> None:
    if not METRICS_PATH.exists():
        raise SystemExit(f"Missing metrics JSON: {METRICS_PATH}")
    if not RAW_CSV.exists():
        raise SystemExit(f"Missing raw CSV: {RAW_CSV}")

    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    sql_template = (HERE / "check.sql").read_text(encoding="utf-8")
    query = sql_template.format(RAW_CSV=_sql_path(RAW_CSV))

    con = duckdb.connect()
    try:
        cur = con.execute(query)
        cols = [d[0] for d in cur.description]
        row = dict(zip(cols, cur.fetchone()))
    finally:
        con.close()

    by_city = {c["city"]: c for c in metrics["cities"]}
    cells = {(c["role"].startswith("Cooperator"), c["punished"]): c for c in metrics["dynamic_transitions"]["cells"]}
    horizons = {h["window"]: h for h in metrics["horizon_summary"]}

    comparisons = [
        ("dyadic_rows", row["dyadic_rows"], metrics["audit"]["dyadic_rows"]),
        ("player_periods", row["player_periods"], metrics["audit"]["player_periods"]),
        ("subjects_total", row["subjects_total"], metrics["audit"]["subjects_total"]),
        ("groups", row["groups"], metrics["audit"]["groups"]),
        ("matching_groups", row["matching_groups"], metrics["audit"]["matching_groups"]),
        ("cities", row["cities"], metrics["audit"]["cities"]),
        ("n_mean_contrib", float(row["n_mean_contrib"]), float(metrics["headline"]["n_mean_contrib"])),
        ("p_mean_contrib", float(row["p_mean_contrib"]), float(metrics["headline"]["p_mean_contrib"])),
        ("n_mean_payoff", float(row["n_mean_payoff"]), float(metrics["headline"]["n_mean_payoff"])),
        ("p_mean_payoff", float(row["p_mean_payoff"]), float(metrics["headline"]["p_mean_payoff"])),
        ("cities_p_hurt_10r", row["cities_p_hurt_10r"], metrics["headline"]["cities_p_hurt_10r"]),
        ("early_p_wins", row["early_p_wins"], horizons["Early (1-5)"]["cities_p_beats_n"]),
        ("late_p_wins", row["late_p_wins"], horizons["Late (6-10)"]["cities_p_beats_n"]),
        ("total_anti_dwl_tokens", float(row["total_anti_dwl_tokens"]), float(metrics["headline"]["total_anti_dwl_tokens"])),
        ("total_pro_dwl_tokens", float(row["total_pro_dwl_tokens"]), float(metrics["headline"]["total_pro_dwl_tokens"])),
        ("n_transitions", row["n_transitions"], metrics["dynamic_transitions"]["n_transitions"]),
        ("fr_pun_dc", float(row["fr_pun_dc"]), float(cells[(False, True)]["delta_contrib"]["mean"])),
        ("coop_pun_dc", float(row["coop_pun_dc"]), float(cells[(True, True)]["delta_contrib"]["mean"])),
        ("coop_pun_next_pun", float(row["coop_pun_next_pun"]), float(cells[(True, True)]["next_pun_sent"]["mean"])),
        ("boston_gain", float(row["boston_gain"]), float(by_city["Boston"]["payoff_gain"])),
        ("muscat_gain", float(row["muscat_gain"]), float(by_city["Muscat"]["payoff_gain"])),
    ]

    errors = []
    for name, actual, expected in comparisons:
        if isinstance(actual, float):
            if abs(actual - expected) > 0.01:
                errors.append(f"{name}: SQL={actual} vs metrics={expected}")
        elif int(actual) != int(expected):
            errors.append(f"{name}: SQL={actual} vs metrics={expected}")

    if errors:
        raise SystemExit("Verification failed:\n" + "\n".join(errors))
    print(f"Antisocial punishment SQL check passed: {len(comparisons)} checks matched exactly.")


if __name__ == "__main__":
    main()
