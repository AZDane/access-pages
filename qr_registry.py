"""Enabled-only, metadata-free projection for the Local Only listener."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import secrets


IDENTIFIER = re.compile(r"[A-Za-z0-9_-]{32,64}\Z")
MAX_IDENTIFIERS = 256
MAX_BYTES = 20_000


class QRRegistryError(ValueError):
    pass


class QRRegistry:
    """A missing or malformed projection means every request is disabled."""

    def __init__(self, path: Path):
        self.path = Path(path)

    def publish(self, identifiers: tuple[str, ...] | list[str]) -> None:
        if (not isinstance(identifiers, (tuple, list))
                or len(identifiers) > MAX_IDENTIFIERS
                or any(not isinstance(item, str) or not IDENTIFIER.fullmatch(item)
                       for item in identifiers)
                or len(set(identifiers)) != len(identifiers)):
            raise QRRegistryError("Invalid QR registry")
        content = json.dumps({"version": 1, "mode": "local",
                              "identifiers": sorted(identifiers)},
                             separators=(",", ":")).encode("ascii") + b"\n"
        if len(content) > MAX_BYTES:
            raise QRRegistryError("QR registry is too large")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(f".{self.path.name}.{secrets.token_hex(8)}")
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o640)
        try:
            os.fchmod(descriptor, 0o640)
            with os.fdopen(descriptor, "wb") as output:
                output.write(content)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, self.path)
            parent = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(parent)
            finally:
                os.close(parent)
        finally:
            temporary.unlink(missing_ok=True)

    def read(self) -> frozenset[str]:
        try:
            descriptor = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(descriptor, "rb") as handle:
                content = handle.read(MAX_BYTES + 1)
            if len(content) > MAX_BYTES:
                return frozenset()
            data = json.loads(content)
            if (not isinstance(data, dict) or set(data) != {"version", "mode", "identifiers"}
                    or type(data["version"]) is not int or data["version"] != 1
                    or data["mode"] != "local"):
                return frozenset()
            identifiers = data["identifiers"]
            if (not isinstance(identifiers, list) or len(identifiers) > MAX_IDENTIFIERS
                    or any(not isinstance(item, str) or not IDENTIFIER.fullmatch(item)
                           for item in identifiers)
                    or len(set(identifiers)) != len(identifiers)):
                return frozenset()
            return frozenset(identifiers)
        except (OSError, ValueError, TypeError, UnicodeError):
            return frozenset()

    def allows(self, identifier: str) -> bool:
        return (isinstance(identifier, str) and bool(IDENTIFIER.fullmatch(identifier))
                and identifier in self.read())
