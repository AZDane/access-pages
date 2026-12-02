# Private Local Only request QR trial

This draft branch is for a disposable Home Assistant Demo instance. It is not a release. The owner enables a permanent request QR on one Local Only page. Scanning opens a generic form that collects an unverified name and email address. It never opens guest controls. The owner reviews the request in the existing Guests view, chooses a lifetime in the guest form, and explicitly creates one new PageStore grant. The existing invitation email template carries that grant's private link.

## Isolation and authority

- The Local Only TLS listener checks its enabled-only opaque-ID registry before reading a QR request body, allocating a request slot, or contacting a backend. With no enabled IDs, every request path is rejected there. Guest `/g/` routes keep their existing header allowlist and admission checks.
- The only forwarded QR path is `POST /api/qr/requests/<opaque-id>` to the loopback admin process. It carries a separate randomly generated listener token, the exact Local Only Origin, and only two bounded form fields. Neither cookies nor guest action headers are forwarded. The admin process repeats the token, mode, identifier, page, and Origin checks before storing a request.
- LayerV starts no Local Only listener and has no QR request store or listener token. The new backend route rejects before body parsing in LayerV.
- The request SQLite database records owner intent and request-to-grant association only. PageStore remains the sole grant authority. QR approval reserves a stable grant ID before writing PageStore; concurrent or repeated approval cannot insert a second grant. Startup and periodic recovery only reconcile records with PageStore. They never create access or send email.
- The administrator link in a notice is the same-origin HA panel route the owner was viewing when they enabled the QR. The path is limited to this App's installed Supervisor slug and the current or legacy HA panel route. It is a navigation link, with no approval credential or action.

## Limits and lifecycle

- Pending lifetime: 24 hours. Maximum 10 pending per QR, 200 globally, and 5,000 stored rows. Closed rows are removed after seven days. Idle housekeeping removes expired visitor contact details without waiting for traffic.
- Request attempts: 5 per source per 10 minutes, 25 per QR per hour, 100 globally per hour. Administrator email attempts: 12 per QR and 100 globally per rolling day. A duplicate pending email for the same QR does not trigger another notice.
- Enabling requires configured SMTP and a successful test send to the configured administrator address in the last 24 hours. Once enabled, the tested settings remain valid until changed. Changing SMTP settings clears the proof; new submissions stop until the new settings pass a test. Existing codes and pending requests remain intact.
- Disabling, regenerating, deleting the page, switching to LayerV, or detecting native backup rollback invalidates the relevant QR identifiers and pending requests. Previously approved guests are not revoked by disabling or regenerating a code. The existing mode switch, page deletion, and backup rollback paths retain their own grant revocation behavior.
- A failed owner notice leaves the pending request visible with a warning. A failed or uncertain guest invitation leaves the already created grant visible and offers an explicit retry of the same active grant. Restart never repeats mail automatically. Expired or revoked grants cannot be resent. The existing guest card can be used for administrator-controlled manual sharing of an active link.

## Candidate image security evidence

The first amd64 and arm64 package jobs for this PR stopped at the pinned
applicability review because `Dockerfile.ha-app` now copies three QR modules.
Their raw image evidence was compared with the last successful `main` package
run (46737760080). On both architectures, only eight application source paths
changed: `admin.py`, `email_delivery.py`, `qr_admin.py`, `qr_registry.py`,
`qr_request_store.py`, `server.py`, `app_runner.py`, and `local_listener.py`.
The native inventory and every non-application runtime field are byte-for-byte
unchanged; the nine reported vulnerability findings per architecture have the
same target, advisory ID, and severity. The source additions use existing
standard-library facilities and introduce no new native or external package.
`packaging/minimal/applicability.json` pins the new exact-image runtime hashes
and Dockerfile hash for maintainer review. The advisory gate still verifies all
publisher records and rejects changed native or vulnerability evidence.
During this run the publisher also added fixed-version events to 39 previously
reviewed advisory records on each architecture. Comparison with `main` found
only those fixed-version events and matching status changes; affected package
identities, severities, exploit conditions, and scanner findings did not change.
Their current publisher fingerprints are pinned in the same review file. The
candidate image still contains its previously reviewed package versions; this
private test is not a claim that those packages have been patched. Upgrade to
the newly fixed base should be considered separately before a public release.

The later Demo fixes through `3595d6a` changed four packaged Python files:
`qr_admin.py`, `server.py`, `app_runner.py`, and `local_listener.py`. Their
changes are limited to QR setup readiness, same-origin Ingress link validation,
bounded and redacted rejection logging, service-directory traversal, the
visitor form, and a same-origin Referer fallback for Safari form submissions.
The only new Python imports are the standard-library `base64`, `hashlib`, and
`sys` modules in the listener. The two AppArmor profiles add only the QR
registry directory and its exact file and atomic-write pattern; the packaged
identity probe checks that the admin can publish, the listener can read, and
the guest worker cannot read this registry.

The last passing image evidence is Security run `46802348680` at `41d149d`.
Recomputing its application source observations with precisely those four
changed files yields the `runtime.json` SHA-256 values printed by the current
candidate Security run `46824863693`: `b38974f2e678fba3b5106c3413957d2730bd1cf24a5c8d2b71211d78650a71ac`
for amd64 and `2627fbf0a1b6db0ea8c4818929cb75c51666fa6f51faf26a2246696796ca7741976`
for arm64. All other runtime fields in that comparison remain the last passing
observations. The candidate's native inventory hashes also match the last
passing evidence on both architectures. The policy now pins the new runtime
and reviewed AppArmor/probe hashes; its review dates and vulnerability
dispositions are unchanged. CI must still collect and validate fresh evidence
from each exact rebuilt image before this PR is reviewable.

## Review gates before a Demo scan

1. Required PR checks and security conversations must pass. No merge or release is part of this trial.
2. Confirm the installed HAOS Supervisor slug and authenticated panel navigation link on the disposable Demo instance.
3. Configure its dedicated DuckDNS hostname, Local Only HTTPS port and certificate, and SMTP test account through the App UI. Do not send credentials through chat or store them in the repository.
4. Verify TLS, DNS, source-network admission, QR disabled and regenerated rejection, pending inbox, explicit approval, real email delivery, failed delivery, retry, revocation, and restart on that instance. Keep the App isolated from the user's main Home Assistant and Companion App.

Open product decision: replacing a successfully delivered link after the guest deletes the email remains a separate owner action. This trial supports manual sharing of the active saved link and retries of failed or uncertain delivery; it does not create a second grant from the same request.
