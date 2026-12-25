"""CI-safe contract and mathematical tests for antisocial-punishment-cooperation."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_DIR = REPO_ROOT / "projects" / "antisocial-punishment-cooperation"
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from analyze import (  # noqa: E402
    METRICS_PATH,
    RAW_CSV,
    assign_archetype,
    classify_dyad,
    sha256_file,
    spearman_and_pearson,
)

MANIFEST_FILE = REPO_ROOT / "public" / "data" / "evidence" / "antisocial-punishment-cooperation.json"


def test_pgg_payoff_and_equilibrium_math() -> None:
    def payoff(c_i: float, c_others: float, pun_sent: float = 0.0, pun_rec: float = 0.0) -> float:
        return 20.0 - c_i + 0.4 * (c_i + c_others) - pun_sent - 3.0 * pun_rec

    # Nash equilibrium without punishment: defection strictly dominates cooperation.
    assert payoff(0, 60) > payoff(20, 60)
    assert payoff(0, 0) == pytest.approx(20.0)
    # Social optimum strictly Pareto-dominates Nash equilibrium.
    assert payoff(20, 60) == pytest.approx(32.0)
    # Deadweight multiplier: 1 token sent destroys 1 (sender) + 3 (target) = 4 total tokens.
    loss = (payoff(20, 60, 0, 0) * 4) - (payoff(20, 60, 1, 0) + payoff(20, 60, 0, 1) + 2 * payoff(20, 60, 0, 0))
    assert loss == pytest.approx(4.0)


def test_dyad_classification_antisocial_vs_prosocial() -> None:
    assert classify_dyad(sender_contrib=10.0, other_contrib=10.0) == "antisocial"
    assert classify_dyad(sender_contrib=5.0, other_contrib=20.0) == "antisocial"
    assert classify_dyad(sender_contrib=15.0, other_contrib=5.0) == "prosocial"


def test_archetypes_partition_mece() -> None:
    samples = [
        (18.0, 0.0, 0.0, "Civic Cooperator"),
        (16.0, 0.8, 0.05, "Prosocial Enforcer"),
        (12.0, 0.5, 0.25, "Antisocial Retaliator"),
        (8.0, 0.2, 0.0, "Passive / Opportunistic"),
    ]
    for contrib, pro, anti, expected in samples:
        assert assign_archetype(contrib, pro, anti) == expected


def test_spearman_handles_missing_values() -> None:
    x = np.array([1.0, 2.0, 3.0, np.nan, 4.0])
    y = np.array([10.0, 20.0, 30.0, 99.0, 40.0])
    res = spearman_and_pearson(x, y)
    assert res["n"] == 4
    assert res["spearman_rho"] == pytest.approx(1.0)
    assert res["pearson_r"] == pytest.approx(1.0)


def test_published_metrics_and_manifest_contract() -> None:
    if not METRICS_PATH.exists() or not MANIFEST_FILE.exists():
        pytest.skip("Published artifacts not generated yet.")
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))
    assert metrics["caseId"] == "antisocial-punishment-cooperation"
    assert metrics["audit"]["dyadic_rows"] == 65880
    assert metrics["audit"]["player_periods"] == 21960
    assert metrics["archetypes"]["total_subjects"] == 1120
    assert sum(g["subjects"] for g in metrics["archetypes"]["groups"]) == 1120
    assert manifest["schemaVersion"] == 2
    assert manifest["caseId"] == "antisocial-punishment-cooperation"
    assert manifest["status"] == "verified"
    assert len(manifest["artifacts"]) == 4


def test_raw_dataset_sql_cross_check_local() -> None:
    if not RAW_CSV.is_file():
        pytest.skip("Raw dataset not present in CI.")
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    assert sha256_file(RAW_CSV) == metrics["source"]["csv_sha256"]
    proc = subprocess.run(
        [sys.executable, str(PROJECT_DIR / "check.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
