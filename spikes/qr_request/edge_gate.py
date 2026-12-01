"""Design-only Local Only QR admission model; never imported by the app."""

from dataclasses import dataclass
import re


QR_PATH = re.compile(r"^/r/([A-Za-z0-9_-]{32,64})$")


@dataclass(frozen=True)
class QRRoute:
    page_id: str
    generation: str
    expires_at: float
    enabled: bool = True
    page_mode: str = "local"


class LocalQREdgeGate:
    """An atomic, enabled-only listener snapshot before any guest proxy call.

    A production listener would receive this state from a separately verified,
    fail-closed registry. The model intentionally has no page store or backend.
    """

    def __init__(self, routes: dict[str, QRRoute], *, listener_mode="local",
                 origin="https://guest.example"):
        self.listener_mode = listener_mode
        self.origin = origin
        self.routes = {
            identifier: route for identifier, route in routes.items()
            if route.enabled and route.page_mode == "local"
        } if listener_mode == "local" else {}

    def admit(self, method: str, path: str, *, now: float, origin: str | None = None,
              current_mode="local"):
        # The disabled default exits before path parsing, page lookup, storage,
        # notifications, or existing grant-shaped guest infrastructure.
        if not self.routes:
            return None
        # A mode switch can happen before the App runner stops this listener.
        # The edge must consult current mode, not just its startup snapshot.
        if self.listener_mode != "local" or current_mode != "local":
            return None
        match = QR_PATH.fullmatch(path)
        if match is None or method not in {"GET", "POST"}:
            return None
        route = self.routes.get(match.group(1))
        if route is None or route.expires_at <= now:
            return None
        if method == "POST" and origin != self.origin:
            return None
        return route.page_id
