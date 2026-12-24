import io
import json
import socket
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from complaintflow.api import app
from complaintflow.provider import (
    JsonGatewayProvider,
    ProviderError,
    _NoRedirectHandler,
    validate_gateway_endpoint,
)
from complaintflow.schemas import Complaint


def test_rejects_non_https_scheme():
    with pytest.raises(ProviderError, match="https"):
        validate_gateway_endpoint("http://gateway.example.com/triage", ("gateway.example.com",))
    with pytest.raises(ProviderError, match="https"):
        validate_gateway_endpoint("file:///etc/passwd", ("gateway.example.com",))


def test_rejects_empty_allowlist_and_unlisted_host():
    with pytest.raises(ProviderError, match="allowlist is empty"):
        validate_gateway_endpoint("https://gateway.example.com/triage", ())
    with pytest.raises(ProviderError, match="not in allowlist"):
        validate_gateway_endpoint("https://evil.example.com/triage", ("gateway.example.com",))


def test_rejects_userinfo_in_url():
    with pytest.raises(ProviderError, match="invalid host or userinfo"):
        validate_gateway_endpoint("https://user:pass@gateway.example.com/triage", ("gateway.example.com",))


@pytest.mark.parametrize(
    "endpoint,host",
    [
        ("https://localhost/triage", "localhost"),
        ("https://127.0.0.1/triage", "127.0.0.1"),
        ("https://169.254.169.254/latest/meta-data/", "169.254.169.254"),
        ("https://10.0.0.1/triage", "10.0.0.1"),
        ("https://172.16.0.1/triage", "172.16.0.1"),
        ("https://192.168.1.1/triage", "192.168.1.1"),
        ("https://[::1]/triage", "::1"),
    ],
)
def test_rejects_forbidden_hosts_and_ips(endpoint, host):
    with pytest.raises(ProviderError):
        validate_gateway_endpoint(endpoint, (host,))


def test_rejects_dns_resolving_to_private_or_metadata_ip():
    fake_dns = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", 443))]
    with patch("complaintflow.provider.socket.getaddrinfo", return_value=fake_dns):
        with pytest.raises(ProviderError, match="forbidden IP"):
            validate_gateway_endpoint("https://gateway.example.com/triage", ("gateway.example.com",))


def test_redirects_are_disabled():
    handler = _NoRedirectHandler()
    with pytest.raises(ProviderError, match="redirects are disabled"):
        handler.redirect_request(None, None, 302, "Found", {}, "https://169.254.169.254/")


def test_response_size_limit_is_enforced():
    provider = JsonGatewayProvider(
        endpoint="https://gateway.example.com/triage",
        api_key="dummy-key",
        allowed_hosts=("gateway.example.com",),
        max_response_bytes=64,
    )
    fake_dns = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]

    class FakeResp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    oversized = FakeResp(json.dumps({"queue": "banking", "summary": "x" * 200, "confidence": 0.9}).encode())

    class FakeOpener:
        def open(self, req, timeout):
            return oversized

    with (
        patch("complaintflow.provider.socket.getaddrinfo", return_value=fake_dns),
        patch("complaintflow.provider.build_opener", return_value=FakeOpener()),
    ):
        with pytest.raises(ProviderError, match="maximum size"):
            provider.triage(Complaint("c1", "bank account frozen"), [])


def test_rejects_invalid_timeout():
    provider = JsonGatewayProvider(
        endpoint="https://gateway.example.com/triage",
        api_key="dummy-key",
        allowed_hosts=("gateway.example.com",),
        timeout_seconds=120.0,
    )
    with pytest.raises(ProviderError, match="timeout"):
        provider.triage(Complaint("c1", "bank account"), [])


def test_api_token_enforced_when_configured(monkeypatch):
    monkeypatch.setenv("COMPLAINTFLOW_API_TOKEN", "test-secret-token-with-enough-length")
    client = TestClient(app)

    assert client.get("/health").status_code == 200
    assert client.post("/triage", json={"complaint_id": "t1", "text": "bank account"}).status_code == 401
    assert (
        client.post(
            "/triage",
            json={"complaint_id": "t1", "text": "bank account"},
            headers={"Authorization": "Bearer wrong-token"},
        ).status_code
        == 401
    )
    ok = client.post(
        "/triage",
        json={"complaint_id": "t1", "text": "My bank checking account transfer is missing."},
        headers={"Authorization": "Bearer test-secret-token-with-enough-length"},
    )
    assert ok.status_code == 200
    assert ok.json()["queue"] == "banking"


def test_validate_gateway_returns_pinned_ip():
    fake_dns = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
    with patch("complaintflow.provider.socket.getaddrinfo", return_value=fake_dns):
        url, host, port, pinned_ip = validate_gateway_endpoint(
            "https://gateway.example.com/triage", ("gateway.example.com",)
        )
    assert url == "https://gateway.example.com/triage"
    assert host == "gateway.example.com"
    assert port == 443
    assert pinned_ip == "93.184.216.34"


def test_dns_rebinding_blocked_via_pinned_connection():
    from complaintflow.provider import _PinnedHTTPSConnection

    calls = {"dns": 0, "connect": []}

    def rebinding_dns(*args, **kwargs):
        calls["dns"] += 1
        ip = "93.184.216.34" if calls["dns"] == 1 else "169.254.169.254"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443))]

    class FakeSock:
        def close(self):
            pass

    class FakeContext:
        verify_mode = 2
        check_hostname = True

        def wrap_socket(self, sock, server_hostname=None):
            calls["sni"] = server_hostname
            return sock

    def fake_create_connection(address, timeout, source_address):
        calls["connect"].append(address)
        return FakeSock()

    with patch("complaintflow.provider.socket.getaddrinfo", side_effect=rebinding_dns):
        _url, host, port, pinned_ip = validate_gateway_endpoint(
            "https://gateway.example.com/triage", ("gateway.example.com",)
        )
        conn = _PinnedHTTPSConnection(host, port, pinned_ip, timeout=5.0, context=FakeContext())
        with patch("complaintflow.provider.socket.create_connection", side_effect=fake_create_connection):
            conn.connect()

    assert calls["dns"] == 1
    assert calls["connect"] == [("93.184.216.34", 443)]
    assert calls["sni"] == "gateway.example.com"
