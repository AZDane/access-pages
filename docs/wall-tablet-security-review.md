# Wall Tablet Preview source and runtime review

Reviewed 2026-12-21 against stable 0.1.189. Publication is Preview only.

## Authority boundaries

- The owner creates a 10-minute, single-use pairing secret. Only its SHA-256
  digest is kept in the owner registry. The fragment is removed from browser
  history before explicit pairing; it is never sent in the HTTP URL.
- The broker atomically consumes pairing and stores only the hash of a distinct
  random 256-bit tablet session. The HttpOnly/Secure/SameSite=Strict cookie is
  scoped to that page/tablet path. Registry presence and page/local-mode gates
  are checked on every tablet read/action. A display parameter grants nothing.
- Pairing metadata, Wi-Fi settings and the short-lived current-visit projection
  use the existing protected owner-page directory and atomic 0640 writes. The
  unprivileged guest service cannot read them. Broker session storage stays 0600
  in its existing private session directory. The broker cannot create schedules,
  invitations or enrollments; it can consume an owner-issued pairing.
- Calendar minting remains in the owner scheduler. Tablet delivery retains the
  visit invitation in protected storage for restart recovery. The displayed QR
  contains that invitation, not the persistent tablet authorization. Phone reads
  still use the explicit ordinary-guest response projection and independent
  browser sessions. No Wi-Fi fields or tablet QR resources are added there.
- Existing per-page capabilities still select transport and page. New `/t/`
  paths stay on the same local TLS endpoint, Go process and Unix sockets. The
  broker requires local transport AND current local-only mode, current DNS/TLS
  readiness, page opt-in and a valid registry/session. No LayerV listener is added.
- Tablet actions reuse the existing late authorization and entity/action checks,
  proximity rules, rate limits and action deadline. They must name the current
  visit. The current visit is checked again after HA reads and before returning
  QR content. Existing shared/exclusive authorization locking covers revocation.
- Owner page/schedule mutation locks serialize overlap validation with scheduler
  updates. Overlaps are evaluated using existing occurrence/DST rules; uncertain
  unbounded cross-zone combinations are rejected rather than accepted.
- Frontend freshness is capped at 15 seconds and visit end, subtracting request
  elapsed time. Visibility/offline/error handling clears QR content. Server-side
  checks remain authoritative even if an OS suspends the screen.
- The Wi-Fi payload escapes backslash, semicolon, comma, colon and quote. QR
  generation uses the existing vendored QR library in the browser. Credentials
  are not returned in owner readback or ordinary guest/Preview responses. Preview
  uses placeholders. QR SVG markup is assembled locally; no server markup is
  inserted into the DOM. No external QR service is used.
- Mode changes, page disable/delete and backup rollback revoke enrollment.
  Normal restarts retain it. Clearing browser data requires new owner pairing.

## Runtime evidence

The installed Python source inventory was collected from the final local amd64
image and compared file-by-file and by parsed imports/calls with the checkout.
Only application source changed; library/configuration, Python TLS, Expat,
qURL binary/function inventory, glibc provenance and command inventory are
identical to the previously reviewed runtime. New code uses existing standard
library patterns (JSON, SQLite, hashing, constant-time comparison, filesystem,
HTTP/Unix sockets and calendar operations). No XML parser, dynamic evaluation,
external process launcher, TLS implementation or native library dependency was
introduced. Existing advisory conditions and review expiry are unchanged.

The native amd64 inventory differs only in the statically linked guest endpoint
binary hash. Its dynamic dependency/undefined-symbol inventories remain empty.
The same reviewed Go source was cross-built for arm64 with the pinned Go image;
that static binary's hash is the sole expected arm64 native change. The local
machine does not execute arm64 binaries. ARM runtime expectations reuse the
previously reviewed architecture-specific evidence plus the identical reviewed
application inventory. These are expectations, not claimed arm64 execution.
CI must collect and match fresh evidence from BOTH actual final architecture
images, run packaged isolation checks and pass all existing advisory gates
before the Preview workflow can push images.

Expected evidence hashes:

| Architecture | runtime.json | native.json |
| --- | --- | --- |
| amd64 | `58facb462ca60c2be665323d754931dadab7662a8bcfb942136f0822d7e1733b` | `1e05b2e508ef42950d5eec15a875c385e806f9930f5a2082bc0bad8d04763b4a` |
| arm64 | `cbf709cefc49f94b906e8ca21bc13928a87c23a74e1fe1b7aa6a0e84c8c4fc05` | `24ba33a2f7b2264921a38cf6191a4b064e1eca39a706a5155c4242d97bfa010d` |

No advisory entry, package pin, collector, fail-closed rule, branch protection or
security gate is removed or relaxed. See the owner guide for existing calendar
limits and the remaining physical-tablet acceptance checks.

CodeQL path follow-up: the store now validates the original page-ID string
with an inline anchored allowlist and verifies the resolved parent directory.
Traversal and symlink escape tests pass. Fresh amd64 evidence differs only in
this module; native evidence is unchanged. No finding is suppressed.

Storage filenames now use a fixed prefix and the SHA-256 hexadecimal digest of
the validated page ID, eliminating request characters from filesystem paths.
This is an identifier mapping, not a credential or new authentication scheme.
Resolved-parent containment and traversal/symlink tests remain in force.

Final calendar review: delivery history now explicitly identifies the invitation
channel and rejects email replacement of a tablet invitation before any state
mutation. The new regression test verifies its existing accepted grant survives
the rejected request. Fresh runtime evidence changes only `schedules.py`; native
evidence remains identical. Calendar UI now describes tablet QR availability and
revocation accurately, including pages without SMTP.

CI follow-up for 0.1.190: actual native amd64 and ARM64 collection matched the
runtime/native hashes reviewed for that version. The first gate run correctly rejected the old
Dockerfile control fingerprint. The complete Dockerfile diff was reviewed: its
only change adds `wall_tablet.py` to the existing application COPY instruction.
The fingerprint now records that exact file. Both retained CI evidence sets
pass the unchanged applicability verifier, including all 20 publisher advisory
records per architecture. No decision, threshold or verification code changed.

## Multi-day calendar update (Preview 0.1.191)

Reviewed changes in schedules.py, schedule_routes.py, invitations.py,
layerv_broker.py and wall_tablet.py. Visit duration now uses the owner's existing
configured qURL lifetime (at most 30 days). Advance creation still counts against
the same absolute horizon, with a scheduler-side guard for Local-only as well as
LayerV and a separate broker guard. Provider session admission remains capped at
86400 seconds, including advance invitations. No credential, authority, TLS,
listener, expiry or revocation boundaries changed. The admin API alone exposes
the configured limit to its calendar form. Persisted end-day offsets preserve
legacy overnight definitions and remain bounded integers. Wall Tablet overlap
checks cover multi-day, weekly self-overlap and already-issued visits, including
edits to the same schedule. Back-to-back windows remain allowed.

Fresh local amd64 evidence differs only in those five reviewed Python modules.
Native inventories and every other runtime entry remain byte-identical to
0.1.190. Architecture-specific ARM expectations were updated only for the same
reviewed application modules; CI must match both final images before publishing.
No applicability decision, advisory gate or control fingerprint was relaxed.
