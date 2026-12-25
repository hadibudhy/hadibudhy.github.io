"""Typed environment configuration, secret redaction, and path guards."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_TAXI_PARQUET = REPO_ROOT / "analysis_data" / "raw" / "nyc_taxi_january_2025.parquet"
RAW_ZONES_CSV = REPO_ROOT / "analysis_data" / "raw" / "nyc_taxi_zones.csv"
EXPECTED_TAXI_SHA256 = "9af277e4c0d3f9deb30644da822981e1e7df6af58313170fd3aa8a474485488a"
EXPECTED_ZONES_SHA256 = "1a99e105092230f8620f301edcca7f80d3080642ff404d28ed957d3fa222c8ed"
METRICS_PATH = REPO_ROOT / "public" / "data" / "nyc-mobility-lakehouse-metrics.json"
MANIFEST_PATH = REPO_ROOT / "public" / "data" / "evidence" / "nyc-mobility-lakehouse.json"

_SECRET_KEY_RE = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|AUTH)", re.IGNORECASE)
_BEARER_VALUE_RE = re.compile(r"(Bearer\s+|sk-[A-Za-z0-9_-]{6,})[A-Za-z0-9._-]+", re.IGNORECASE)


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    base_delay_seconds: float = 0.25
    backoff_multiplier: float = 2.0
    max_delay_seconds: float = 2.0
    jitter_seconds: float = 0.05


@dataclass(frozen=True)
class SLAConfig:
    max_pipeline_seconds: float = 60.0
    max_freshness_lag_days: int = 2
    volume_z_threshold: float = 3.5
    reconciliation_tolerance_usd: float = 0.02
    max_quarantine_rate: float = 0.01


@dataclass(frozen=True)
class PlatformConfig:
    env: str = "dev"
    lakehouse_root: Path = field(
        default_factory=lambda: REPO_ROOT / "analysis_data" / "nyc_mobility_lakehouse"
    )
    raw_parquet: Path = RAW_TAXI_PARQUET
    raw_zones_csv: Path = RAW_ZONES_CSV
    parquet_compression: str = "zstd"
    log_level: str = "INFO"
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    sla: SLAConfig = field(default_factory=SLAConfig)
    expected_taxi_sha256: str = EXPECTED_TAXI_SHA256
    expected_zones_sha256: str = EXPECTED_ZONES_SHA256
    cbd_launch_date: str = "2025-01-05"
    reporting_month_start: str = "2025-01-01"
    reporting_month_end: str = "2025-01-31"

    @property
    def bronze_dir(self) -> Path:
        return self.lakehouse_root / "bronze"

    @property
    def silver_dir(self) -> Path:
        return self.lakehouse_root / "silver"

    @property
    def quarantine_dir(self) -> Path:
        return self.lakehouse_root / "quarantine"

    @property
    def gold_dir(self) -> Path:
        return self.lakehouse_root / "gold"

    @property
    def state_dir(self) -> Path:
        return self.lakehouse_root / "state"

    @property
    def log_path(self) -> Path:
        return self.state_dir / "pipeline_events.jsonl"

    @property
    def watermark_path(self) -> Path:
        return self.state_dir / "watermarks.json"

    @property
    def ledger_path(self) -> Path:
        return self.state_dir / "run_ledger.json"

    def ensure_dirs(self) -> None:
        for path in (
            self.bronze_dir,
            self.silver_dir,
            self.quarantine_dir,
            self.gold_dir,
            self.state_dir,
        ):
            ensure_within_root(path, self.lakehouse_root)
            path.mkdir(parents=True, exist_ok=True)


def load_config(
    env: str | None = None,
    lakehouse_root: Path | None = None,
    raw_parquet: Path | None = None,
    raw_zones_csv: Path | None = None,
) -> PlatformConfig:
    """Resolve platform config from explicit overrides, env vars, and preset."""
    resolved_env = (env or os.environ.get("LAKEHOUSE_ENV") or "dev").lower()
    if resolved_env not in {"dev", "ci", "prod"}:
        raise ValueError(f"Unsupported LAKEHOUSE_ENV: {resolved_env!r}")

    env_root = os.environ.get("LAKEHOUSE_ROOT")
    resolved_root = Path(lakehouse_root or env_root or (REPO_ROOT / "analysis_data" / "nyc_mobility_lakehouse"))
    log_level = os.environ.get("LAKEHOUSE_LOG_LEVEL", "INFO").upper()

    if resolved_env == "ci":
        retry = RetryPolicy(max_attempts=3, base_delay_seconds=0.01, backoff_multiplier=2.0, max_delay_seconds=0.05, jitter_seconds=0.0)
        sla = SLAConfig(max_pipeline_seconds=30.0, max_freshness_lag_days=30, max_quarantine_rate=0.25)
    elif resolved_env == "prod":
        retry = RetryPolicy(max_attempts=4, base_delay_seconds=0.5, backoff_multiplier=2.0, max_delay_seconds=8.0, jitter_seconds=0.1)
        sla = SLAConfig(max_pipeline_seconds=300.0, max_freshness_lag_days=2, max_quarantine_rate=0.01)
    else:
        retry = RetryPolicy()
        sla = SLAConfig()

    return PlatformConfig(
        env=resolved_env,
        lakehouse_root=resolved_root.resolve(),
        raw_parquet=(raw_parquet or RAW_TAXI_PARQUET).resolve(),
        raw_zones_csv=(raw_zones_csv or RAW_ZONES_CSV).resolve(),
        log_level=log_level,
        retry=retry,
        sla=sla,
    )


def ensure_within_root(target: Path, root: Path) -> Path:
    """Guard filesystem writes so artifacts cannot escape the configured root."""
    resolved_root = root.resolve()
    resolved_target = target.resolve()
    try:
        resolved_target.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(f"Refusing path outside lakehouse root: {resolved_target} not in {resolved_root}") from exc
    return resolved_target


def redact_secrets(value: Any) -> Any:
    """Recursively mask sensitive keys and bearer/API token patterns."""
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for k, v in value.items():
            if _SECRET_KEY_RE.search(str(k)):
                sanitized[k] = "***REDACTED***"
            else:
                sanitized[k] = redact_secrets(v)
        return sanitized
    if isinstance(value, list):
        return [redact_secrets(item) for item in value]
    if isinstance(value, str):
        return _BEARER_VALUE_RE.sub(r"\1***REDACTED***", value)
    return value


def sql_path(path: Path) -> str:
    """Return a POSIX-style escaped path literal safe for DuckDB SQL on Windows."""
    return str(path.resolve()).replace("\\", "/").replace("'", "''")
