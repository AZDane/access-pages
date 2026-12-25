"""Dedicated DuckDNS/ACME worker; never handles guest or admin requests."""

from __future__ import annotations

import http.client
import ipaddress
import json
from datetime import datetime, timezone
import os
from pathlib import Path
import ssl
import subprocess  # nosec B404 - invokes only the fixed packaged lego binary
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from guest_access import certificate_expiry, durable_write, validate_local_config


ROOT = Path(os.environ.get("LOCAL_GUEST_DIR", "/data/local-guest"))
PRIVATE = ROOT / "provisioner"
TLS = ROOT / "tls"
STATUS = ROOT / "dns-status.json"
CERT_STATUS = ROOT / "certificate-status.json"
CONFIG = ROOT / "config.json"
TOKEN = PRIVATE / "duckdns-token"
LEGO = "/usr/local/bin/lego"
STAGING = "https://acme-staging-v02.api.letsencrypt.org/directory"
PRODUCTION = "https://acme-v02.api.letsencrypt.org/directory"
CHECK_INTERVAL = 15 * 60
RESOLVERS = (
    ("cloudflare", "https://cloudflare-dns.com/dns-query?"),
    ("google", "https://dns.google/resolve?"),
)


def _event(event: str, config: dict | None = None, **fields) -> None:
    """Only explicit diagnostic fields; never credentials, URLs or error text."""
    payload = {"event": event,
               "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")}
    if config:
        payload["hostname"] = config["hostname"]
    print(json.dumps({**payload, **fields}, separators=(",", ":")), flush=True)


def _observed_dns(config: dict) -> list[dict]:
    observations = []
    for name, base in RESOLVERS:
        observation = {"resolver": name}
        for kind, version in (("A", 4), ("AAAA", 6)):
            try:
                records = _resolver_records(config["hostname"], kind, base)
                addresses = [ipaddress.ip_address(value) for value in records]
                if any(address.version != version for address in addresses):
                    raise ValueError("Unexpected address family")
                observation[kind] = sorted(str(address) for address in addresses)
            except (OSError, ValueError, KeyError, TypeError):
                # Null means unavailable, not an observed empty answer.
                observation[kind] = None
        observations.append(observation)
    return observations


def _update_dns(config: dict, reason: str) -> None:
    _event("local_dns_update_started", config, reason=reason,
           observed_before=_observed_dns(config),
           intended={"A": [config["private_ip"]], "AAAA": []})
    try:
        _duckdns_update(config)
    except (OSError, ValueError, RuntimeError) as error:
        _event("local_dns_update_failed", config, reason=reason,
               error_type=type(error).__name__)
        raise
    # Provider acceptance does not establish resolver propagation.
    _event("local_dns_update_accepted", config, reason=reason,
           observed_after=_observed_dns(config))


def _status(config: dict, state: str, verified_at: float = 0) -> None:
    durable_write(STATUS, json.dumps({
        "hostname": config["hostname"], "private_ip": config["private_ip"],
        "state": state, "verified_at": verified_at,
    }, separators=(",", ":")).encode() + b"\n", 0o644)


def _duckdns_update(config: dict) -> None:
    """Clear A and AAAA together, then install the administrator's private A."""
    subdomain = config["hostname"].removesuffix(".duckdns.org")
    token = TOKEN.read_text(encoding="ascii").strip()
    if not token:
        raise RuntimeError("DuckDNS credential is missing")
    for parameters in (
        {"domains": subdomain, "token": token, "clear": "true"},
        {"domains": subdomain, "token": token, "ip": config["private_ip"],
         "verbose": "true"},
    ):
        connection = http.client.HTTPSConnection("www.duckdns.org", timeout=20)
        try:
            connection.request("GET", "/update?" + urlencode(parameters))
            response = connection.getresponse()
            body = response.read(1024)
            if response.status != 200 or not body.startswith(b"OK\n") and body.strip() != b"OK":
                raise RuntimeError("DuckDNS rejected the DNS update")
            if parameters.get("ip"):
                lines = body.decode("ascii", errors="replace").splitlines()
                if len(lines) > 2 and lines[2].strip():
                    raise RuntimeError("DuckDNS reports an unexpected IPv6 address")
        finally:
            connection.close()


def _resolver_records(hostname: str, kind: str, base: str) -> set[str]:
    request = Request(base + urlencode({"name": hostname, "type": kind}),
                      headers={"Accept": "application/dns-json"})
    with urlopen(request, timeout=12) as response:  # nosec B310 - fixed HTTPS resolver URLs
        data = json.loads(response.read(16_384))
    if not isinstance(data, dict) or data.get("Status") != 0:
        raise OSError("Public DNS response unavailable")
    record_type = 1 if kind == "A" else 28
    return {answer["data"] for answer in data.get("Answer", [])
            if isinstance(answer, dict) and answer.get("type") == record_type
            and isinstance(answer.get("data"), str)}


def verify_public_dns(config: dict) -> str:
    """Any confirmed mismatch denies; both resolvers must agree to reopen."""
    results = []
    for _name, base in RESOLVERS:
        try:
            a = _resolver_records(config["hostname"], "A", base)
            aaaa = _resolver_records(config["hostname"], "AAAA", base)
        except (OSError, ValueError, KeyError, TypeError):
            results.append("unavailable")
            continue
        results.append("good" if a == {config["private_ip"]} and not aaaa else "mismatch")
    if "mismatch" in results:
        return "mismatch"
    return "good" if results == ["good", "good"] else "unavailable"


def _lego(config: dict, server: str, destination: Path) -> None:
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    environment = {
        "PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8",
        "SSL_CERT_FILE": "/etc/ssl/certs/ca-certificates.crt",
        "DUCKDNS_TOKEN_FILE": str(TOKEN),
    }
    args = [LEGO, "run", "--server", server, "--dns", "duckdns",
            "--domains", config["hostname"], "--email", config["acme_email"],
            "--accept-tos", "--path", str(destination)]
    authority = "staging" if server == STAGING else "production"
    _event("local_certificate_operation_started", config, authority=authority)
    try:
        result = subprocess.run(args, env=environment, capture_output=True,
                                timeout=3600, check=False)  # nosec B603 - fixed CLI
        if result.returncode:
            raise RuntimeError("ACME issuance or renewal failed")
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        _event("local_certificate_operation_failed", config,
               authority=authority, error_type=type(error).__name__)
        raise
    _event("local_certificate_operation_completed", config, authority=authority)


def _install_certificate(config: dict) -> float:
    host = config["hostname"]
    production = PRIVATE / "production"
    certificate = production / "certificates" / f"{host}.crt"
    key = production / "certificates" / f"{host}.key"
    staging_marker = PRIVATE / "staging-passed.json"
    try:
        passed = json.loads(staging_marker.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        passed = None
    staging_identity = {"hostname": host, "private_ip": config["private_ip"],
                        "acme_email": config["acme_email"]}
    if passed != staging_identity:
        _lego(config, STAGING, PRIVATE / "staging")
        durable_write(staging_marker, json.dumps(staging_identity).encode(), 0o600)
    _lego(config, PRODUCTION, production)
    expiry = certificate_expiry(certificate, key, host)
    TLS.mkdir(mode=0o2750, exist_ok=True)
    for source, target in ((certificate, TLS / "certificate.pem"),
                           (key, TLS / "private-key.pem")):
        durable_write(target, source.read_bytes(), 0o640)
    durable_write(CERT_STATUS, json.dumps({
        "hostname": host, "private_ip": config["private_ip"], "expires_at": expiry,
    }, separators=(",", ":")).encode() + b"\n", 0o644)
    return expiry


def run() -> int:
    if os.getuid() != 2109 or os.getgid() != 2109:
        raise RuntimeError("Certificate provisioner requires its own identity")
    previous = None
    next_certificate = 0.0
    _event("local_provisioner_started")
    while True:
        try:
            config = validate_local_config(json.loads(CONFIG.read_text(encoding="utf-8")))
            if not TOKEN.is_file():
                time.sleep(10)
                continue
            identity = (config["hostname"], config["private_ip"])
            if previous != identity:
                _status(config, "pending")
                _update_dns(config, "startup" if previous is None else "configuration_changed")
                previous = identity
            dns = verify_public_dns(config)
            if dns == "mismatch":
                _status(config, "mismatch")
                # Attempt repair only after the denial is durable.
                _update_dns(config, "dns_mismatch")
            elif dns == "good":
                _status(config, "good", time.time())
                if time.time() >= next_certificate:
                    _install_certificate(config)
                    next_certificate = time.time() + 12 * 3600
            # On resolver outage, retain the last good timestamp for at most
            # 24 hours. On a prior mismatch, keep the explicit denial.
        except (OSError, ValueError, RuntimeError, ssl.SSLError, subprocess.TimeoutExpired) as error:
            _event("local_provisioner_error", error_type=type(error).__name__)
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    raise SystemExit(run())
