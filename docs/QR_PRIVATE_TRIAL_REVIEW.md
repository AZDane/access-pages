# Private Local Only request QR trial

This branch is for a disposable Home Assistant Demo instance. It is not a release. The owner first turns on the off-by-default **Guest request QR codes** Home Assistant App option, then enables a permanent request QR on one Local Only page. Scanning opens a generic form that collects an unverified name and email address. It never opens guest controls. The owner reviews the request in the existing Guests view, chooses a lifetime in the guest form, and explicitly creates one new PageStore grant. The existing invitation email template carries that grant's private link.

## Owner review

1. The administrator receives an email containing the visitor's claimed name and email, marked unverified. Its link opens the authenticated Home Assistant Access Pages panel at that pending request when Ingress preserves the navigation query. If it does not, the owner selects the request under **Guests > Pending requests**. The link contains only the page and opaque request IDs; it cannot approve or grant access.
2. The review dialog displays the original claimed details separately from the editable **Guest name** and **Invitation email** fields. The claimed values are starting suggestions, not trusted identity or proof of email ownership. The owner can correct either field, chooses the access duration, and confirms the reviewed details before pressing **Create guest and email invitation**.
3. The server validates the owner-selected recipient and saves it with the reserved grant ID before grant creation. If the invitation fails or delivery is uncertain, an explicit retry sends to that same saved recipient for the same active grant. It never creates a new grant. A repeated approval with different recipient, duration, or guest name reports the already created guest instead of silently accepting the new details. Changing the recipient after reservation requires a new request; it cannot silently retarget an existing grant.

The App-wide option is an additional admission gate, separate from each page's QR switch. With it off, the Local Only listener returns 404 for `/request/<identifier>` before QR registry lookup, request body parsing, rate-limit accounting, request storage, or notification. Restarting with the option off retires all QR identifiers and pending requests, while retaining approved guests. Turning it on again does not restore old codes; the owner must enable a new code on a Local Only page. LayerV never starts this listener.

## Isolation and authority

- The Local Only TLS listener checks the App-wide option and its enabled-only opaque-ID registry before reading a QR request body, allocating a request slot, or contacting a backend. With no enabled IDs, every request path is rejected there. Guest `/g/` routes keep their existing header allowlist and admission checks.
- The only forwarded QR path is `POST /api/qr/requests/<opaque-id>` to the loopback admin process. It carries a separate randomly generated listener token, the exact Local Only Origin, and only two bounded form fields. Neither cookies nor guest action headers are forwarded. The admin process repeats the token, mode, identifier, page, and Origin checks before storing a request.
- LayerV starts no Local Only listener and has no QR request store or listener token. The new backend route rejects before body parsing in LayerV.
- The request SQLite database records owner intent and request-to-grant association only. PageStore remains the sole grant authority. QR approval reserves a stable grant ID before writing PageStore; concurrent or repeated approval cannot insert a second grant. Startup and periodic recovery only reconcile records with PageStore. They never create access or send email.
- The administrator link in a notice is the same-origin HA panel route the owner was viewing when they enabled the QR, with page and request IDs as navigation hints. The path is limited to this App's installed Supervisor slug and the current or legacy HA panel route. It is a navigation link, with no approval credential or action.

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

The earlier passing image evidence is Security run `46802348680` at `41d149d`.
Recomputing its application source observations with precisely those four
changed files yields the `runtime.json` SHA-256 values printed by the current
candidate Security run `46824863693`: `b38974f2e678fba3b5106c3413957d2730bd1cf24a5c8d2b71211d78650a71ac`
for amd64 and `2627fbf0a1b6db0ea8c4818929cb75c51666fa6f51faf26b5cc817b5781c5f26`
for arm64. All other runtime fields in that comparison remain the last passing
observations. The candidate's native inventory hashes also match the last
passing evidence on both architectures. The policy now pins the new runtime
and reviewed AppArmor/probe hashes; its review dates and vulnerability
dispositions are unchanged. Security run `46827804408` subsequently collected
and validated fresh amd64 and arm64 evidence from the exact candidate images;
the required checks, including container image validation, passed.

The later owner-review and App-wide opt-in changes require a new exact-image
review. Run `46935888590` retained both architecture images' observations;
their native inventories and non-application runtime fields match the prior
passing PR #131 evidence. The only runtime changes are in five reviewed Python
application files. The policy pins the newly calculated runtime hashes after
the final lint correction, and the next CI image run must validate them before
the PR can be considered ready.

## Private Demo validation

The trial App is installed separately on the disposable HAOS Demo VM. Its
installed Supervisor slug and authenticated panel navigation link were checked
there. Its dedicated hostname, Local Only HTTPS listener, certificate, and
SMTP test account were configured through the App UI. No credentials or visitor
contact details are stored in this repository.

An iPhone Camera/Safari scan reached the generic request form. The owner
confirmed that submission worked after the same-origin Safari fallback fix.
The private listener returned 404 for both GET and POST with a random invalid
QR identifier from an admitted LAN source. Request and grant counts were
unchanged. The installed trial database recorded accepted SMTP invitation
attempts and ended grants; SMTP acceptance does not prove inbox delivery.
Automated tests cover disabled or regenerated codes, no enabled codes, LayerV,
deleted pages, origin rejection, rate limits, concurrent approval, interrupted
delivery, revocation, and recovery. The user's primary Home Assistant and
Companion App were not connected to the Demo.

The Demo evidence does not establish that every failure and recovery path was
exercised manually on HAOS. The automated negative and crash tests are the
security evidence for those paths. Reviewers should inspect those tests and
the listener, request store, and grant association before approving a merge.
No release is part of this trial.

Product follow-up: replacing a successfully delivered link after the guest
deletes the email remains a separate owner action. This trial supports manual
sharing of the active saved link and retries of failed or uncertain delivery;
it does not create a second grant from the same request. The design spike in
#123 specifies rotation of the Local Only bootstrap credential for the same
grant. That action needs its own implementation and security review before a
general release.
