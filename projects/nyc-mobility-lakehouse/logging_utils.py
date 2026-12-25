"""Structured JSON-lines logging for pipeline observability."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import redact_secrets


class StructuredLogger:
    """Emit redacted JSON log events to an append-only JSONL file and optional stderr."""

    def __init__(
        self,
        run_id: str,
        env: str,
        log_path: Path | None = None,
        echo_stderr: bool = False,
    ) -> None:
        self.run_id = run_id
        self.env = env
        self.log_path = log_path
        self.echo_stderr = echo_stderr
        self.events: list[dict[str, Any]] = []
        if self.log_path is not None:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        stage: str,
        status: str,
        *,
        partition: str | None = None,
        row_count: int | None = None,
        duration_ms: float | None = None,
        level: str = "INFO",
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        event: dict[str, Any] = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": level,
            "run_id": self.run_id,
            "env": self.env,
            "stage": stage,
            "partition": partition,
            "status": status,
            "row_count": row_count,
            "duration_ms": round(duration_ms, 2) if duration_ms is not None else None,
            "details": redact_secrets(details or {}),
        }
        self.events.append(event)
        line = json.dumps(event, sort_keys=True)
        if self.log_path is not None:
            with self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        if self.echo_stderr:
            print(line, file=sys.stderr)
        return event
