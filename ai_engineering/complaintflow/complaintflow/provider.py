from dataclasses import dataclass
import ipaddress
import json
import socket
import time
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .baseline import classify
from .redact import redact
from .schemas import Complaint, Playbook, Queue


class ProviderError(RuntimeError):
    pass


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ProviderError("gateway redirects are disabled")


def _is_forbidden_ip(addr: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    )


def validate_gateway_endpoint(endpoint: str, allowed_hosts: tuple[str, ...]) -> str:
    """Validate an outbound gateway URL against SSRF rules before connecting."""
    parsed = urlparse(endpoint)
    if parsed.scheme != "https":
        raise ProviderError("gateway endpoint must use https")
    if not parsed.hostname or parsed.username or parsed.password:
        raise ProviderError("gateway endpoint has an invalid host or userinfo")

    host = parsed.hostname.lower().rstrip(".")
    normalized_allowlist = {h.strip().lower().rstrip(".") for h in allowed_hosts if h.strip()}
    if not normalized_allowlist:
        raise ProviderError("gateway host allowlist is empty")
    if host not in normalized_allowlist:
        raise ProviderError("gateway host is not in allowlist")

    if host == "localhost" or host.endswith(".localhost"):
        raise ProviderError("gateway host must not be localhost")

    port = parsed.port or 443
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        try:
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except OSError as error:
            raise ProviderError("gateway DNS resolution failed") from error
        if not infos:
            raise ProviderError("gateway DNS resolution returned no addresses")
        for info in infos:
            resolved_ip = info[4][0].split("%", 1)[0]
            try:
                addr = ipaddress.ip_address(resolved_ip)
            except ValueError as error:
                raise ProviderError("gateway DNS returned an invalid address") from error
            if _is_forbidden_ip(addr):
                raise ProviderError("gateway host resolves to a forbidden IP range")
    else:
        if _is_forbidden_ip(literal):
            raise ProviderError("gateway IP is in a forbidden range")

    return endpoint


class TriageProvider(Protocol):
    name: str

    def triage(self, complaint: Complaint, playbooks: list[Playbook]) -> tuple[Queue, str, float]: ...


@dataclass
class LocalProvider:
    """Deterministic local provider used in tests and as a safe offline fallback."""

    name: str = "local"

    def triage(self, complaint: Complaint, playbooks: list[Playbook]) -> tuple[Queue, str, float]:
        result = classify(complaint)
        safe_text = redact(complaint.text).strip()
        summary = safe_text[:180] + ("…" if len(safe_text) > 180 else "")
        return result.queue, summary, result.confidence


@dataclass
class RetryingProvider:
    """Retry transient provider failures, then let the service use its baseline fallback."""

    inner: TriageProvider
    attempts: int = 2
    backoff_seconds: float = 0.01

    @property
    def name(self) -> str:
        return self.inner.name

    def triage(self, complaint: Complaint, playbooks: list[Playbook]) -> tuple[Queue, str, float]:
        last_error: Exception | None = None
        for attempt in range(self.attempts):
            try:
                return self.inner.triage(complaint, playbooks)
            except (ProviderError, TimeoutError) as error:
                last_error = error
                if attempt + 1 < self.attempts:
                    time.sleep(self.backoff_seconds * (attempt + 1))
        raise ProviderError("provider failed after retries") from last_error


@dataclass
class JsonGatewayProvider:
    """Provider adapter for an explicitly allowlisted internal HTTPS JSON/LLM gateway.

    The gateway must return: {"queue": str, "summary": str, "confidence": number}.
    Outbound URLs are strictly validated against HTTPS, an explicit host allowlist,
    non-private/non-link-local IP resolution, disabled redirects, and response size limits.
    """

    endpoint: str
    api_key: str
    allowed_hosts: tuple[str, ...] = ()
    model: str = "approved-triage-model"
    timeout_seconds: float = 8.0
    max_response_bytes: int = 1_048_576
    name: str = "json-gateway"

    def triage(self, complaint: Complaint, playbooks: list[Playbook]) -> tuple[Queue, str, float]:
        if not (0 < self.timeout_seconds <= 30.0):
            raise ProviderError("gateway timeout must be between 0 and 30 seconds")
        safe_url = validate_gateway_endpoint(self.endpoint, self.allowed_hosts)
        payload = {
            "model": self.model,
            "task": "route_complaint_with_grounded_summary",
            "complaint": {"id": complaint.complaint_id, "text": redact(complaint.text)},
            "playbooks": [{"id": book.playbook_id, "title": book.title, "steps": book.steps} for book in playbooks],
            "output_schema": {"queue": "string", "summary": "string", "confidence": "number"},
        }
        request = Request(
            safe_url,
            data=json.dumps(payload).encode(),
            method="POST",
            headers={
                "content-type": "application/json",
                "authorization": f"Bearer {self.api_key}",
            },
        )
        opener = build_opener(_NoRedirectHandler())
        try:
            with opener.open(request, timeout=self.timeout_seconds) as response:  # noqa: S310
                raw = response.read(self.max_response_bytes + 1)
                if len(raw) > self.max_response_bytes:
                    raise ProviderError("gateway response exceeded maximum size")
                result = json.loads(raw.decode("utf-8"))
        except ProviderError:
            raise
        except (HTTPError, URLError, TimeoutError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ProviderError("gateway request failed") from error
        try:
            return result["queue"], result["summary"], float(result["confidence"])
        except (KeyError, TypeError, ValueError) as error:
            raise ProviderError("gateway returned an invalid response") from error
