"""Durable guest transport selection and native cold-backup generation check."""

from __future__ import annotations

from contextlib import contextmanager
import fcntl
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import secrets
import socket
import ssl
import threading
import time


MODES = frozenset({"layerv", "local", "transition"})


def validate_local_config(raw: object) -> dict:
    if not isinstance(raw, dict) or set(raw) != {"hostname", "private_ip", "host_port", "source_networks", "acme_email", "accept_lets_encrypt_terms"}:
        raise ValueError("Local guest configuration is incomplete")
    hostname = raw["hostname"]
    if (not isinstance(hostname, str) or len(hostname) > 253
            or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.duckdns\.org", hostname)):
        raise ValueError("Use one dedicated DuckDNS hostname")
    try:
        address = ipaddress.IPv4Address(raw["private_ip"])
        port = raw["host_port"]
        networks = [ipaddress.ip_network(item, strict=True) for item in raw["source_networks"]]
    except (ValueError, TypeError, KeyError) as error:
        raise ValueError("Invalid local network configuration") from error
    rfc1918 = (
        ipaddress.ip_network("10.0.0.0/8"),
        ipaddress.ip_network("172.16.0.0/12"),
        ipaddress.ip_network("192.168.0.0/16"),
    )
    if not any(address in block for block in rfc1918):
        raise ValueError("The DuckDNS address must be a private IPv4 address")
    email = raw["acme_email"]
    if not isinstance(email, str) or len(email) > 254 or email.count("@") != 1:
        raise ValueError("A valid ACME contact email is required")
    local_part, domain = email.split("@")
    if (not local_part or not domain or any(char.isspace() for char in email)
            or any(not label for label in domain.split(".")) or "." not in domain):
        raise ValueError("A valid ACME contact email is required")
    if raw["accept_lets_encrypt_terms"] is not True:
        raise ValueError("Accept the Let's Encrypt terms before certificate issuance")
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("Invalid HTTPS host port")
    if (not isinstance(raw["source_networks"], list) or not networks or len(networks) > 16
            or any(network.version != 4 or not any(network.subnet_of(block) for block in rfc1918)
                   for network in networks)):
        raise ValueError("Allowed source networks must be private IPv4 CIDRs")
    return {"hostname": hostname, "private_ip": str(address), "host_port": port,
            "source_networks": [str(network) for network in networks],
            "acme_email": email, "accept_lets_encrypt_terms": True}


def _sync_directory(directory: Path) -> None:
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def durable_write(path: Path, content: bytes, mode: int = 0o640) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{secrets.token_hex(8)}")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    try:
        os.fchmod(descriptor, mode)
        with os.fdopen(descriptor, "wb") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
        _sync_directory(path.parent)
    finally:
        temporary.unlink(missing_ok=True)


class GuestAccessState:
    """The admin writes the mode; the HA broker reads it under the same lock."""

    def __init__(self, pages_dir: Path):
        self.pages_dir = Path(pages_dir)
        self.mode_file = self.pages_dir / ".guest-access-mode.json"
        self.config_file = self.pages_dir / ".local-guest-config.json"
        self.lock_file = self.pages_dir / ".guest-access.lock"

    @contextmanager
    def locked(self, exclusive: bool = False):
        # The admin owns the lock file; the broker has read-only group access.
        descriptor = os.open(
            self.lock_file,
            (os.O_RDWR if exclusive else os.O_RDONLY) | os.O_CREAT | os.O_NOFOLLOW,
            0o640,
        )
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
            yield
        finally:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
            os.close(descriptor)

    def mode(self) -> str:
        try:
            data = json.loads(self.mode_file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return "layerv"  # Legacy installations and fresh installs.
        except (OSError, ValueError) as error:
            raise ValueError("Invalid guest access mode state") from error
        mode = data.get("mode") if isinstance(data, dict) else None
        if mode not in MODES:
            raise ValueError("Invalid guest access mode state")
        return mode

    def set_mode(self, mode: str) -> None:
        if mode not in MODES:
            raise ValueError("Invalid guest access mode")
        durable_write(
            self.mode_file,
            json.dumps({"version": 1, "mode": mode}, separators=(",", ":")).encode() + b"\n",
        )

    def local_config(self) -> dict:
        return validate_local_config(json.loads(self.config_file.read_text(encoding="utf-8")))

    def set_local_config(self, config: dict) -> None:
        durable_write(self.config_file, json.dumps(validate_local_config(config),
                                                  separators=(",", ":")).encode() + b"\n")


class BackupGeneration:
    """One included and one excluded marker, rotated at every cold start.

    This detects rollback by native HA cold-backup restore after the feature
    has initialized. It cannot detect a snapshot of both files together.
    """

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.included = self.data_dir / "authorization-generation"
        self.excluded = self.data_dir / "authorization-live-generation"

    @staticmethod
    def _read(path: Path) -> str | None:
        try:
            value = path.read_text(encoding="ascii").strip()
        except FileNotFoundError:
            return None
        if len(value) != 64 or any(character not in "0123456789abcdef" for character in value):
            raise ValueError("Invalid authorization generation marker")
        return value

    def rotate(self) -> None:
        value = secrets.token_hex(32).encode("ascii") + b"\n"
        # Excluded first: an interrupted rotation can only deny access.
        durable_write(self.excluded, value, 0o600)
        durable_write(self.included, value, 0o600)

    def check(self, *, initialized: bool) -> str:
        """Return legacy, current, or rollback; caller revokes before rotate."""
        try:
            included = self._read(self.included)
            excluded = self._read(self.excluded)
        except (OSError, ValueError):
            return "rollback"
        if included is None and excluded is None and not initialized:
            return "legacy"
        if included is not None and included == excluded:
            return "current"
        return "rollback"


def local_dns_allowed(path: Path, hostname: str, private_ip: str) -> bool:
    """A confirmed mismatch revokes access; an outage has a 24-hour grace."""
    try:
        state = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(state, dict) or state.get("hostname") != hostname or state.get("private_ip") != private_ip:
            return False
        if state.get("state") != "good":
            return False
        checked_at = float(state["verified_at"])
        return 0 <= time.time() - checked_at <= 24 * 3600
    except (OSError, ValueError, TypeError, KeyError):
        return False


def local_certificate_allowed(path: Path, hostname: str, private_ip: str) -> bool:
    """A provisioner-validated certificate must remain valid at dispatch."""
    try:
        state = json.loads(Path(path).read_text(encoding="utf-8"))
        if (not isinstance(state, dict) or state.get("hostname") != hostname
                or state.get("private_ip") != private_ip):
            return False
        expires_at = float(state["expires_at"])
        return math.isfinite(expires_at) and time.time() < expires_at
    except (OSError, ValueError, TypeError, KeyError):
        return False


def certificate_expiry(cert: Path, key: Path, hostname: str) -> float:
    """Verify the private key, public CA trust, hostname, and validity."""
    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_context.minimum_version = ssl.TLSVersion.TLSv1_2
    server_context.load_cert_chain(str(cert), str(key))
    left, right = socket.socketpair()
    left.settimeout(5)
    right.settimeout(5)
    errors = []

    def serve():
        try:
            with server_context.wrap_socket(left, server_side=True):
                pass
        except (OSError, ssl.SSLError) as error:
            errors.append(error)

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    try:
        client_context = ssl.create_default_context()
        client_context.minimum_version = ssl.TLSVersion.TLSv1_2
        with client_context.wrap_socket(right, server_hostname=hostname) as client:
            certificate = client.getpeercert()
            expiry = ssl.cert_time_to_seconds(certificate["notAfter"])
    finally:
        thread.join(timeout=6)
        left.close()
        right.close()
    if errors or expiry <= time.time():
        raise ssl.SSLError("Certificate is not currently valid")
    return expiry
