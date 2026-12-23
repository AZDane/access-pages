# Wall Tablet release readiness review — 23 December 2026

## Decision

**Updated after owner authorization: both operational findings are resolved.** No new unauthorized-access,
privilege-escalation or secret-disclosure path was found in the reviewed changes.
The review identified avoidable idle state writes and synchronous guest email
holding authorization/page locks; the follow-up below records their fixes.
Neither finding demonstrates a compromise path. A large frontend rewrite is not
necessary for this release.

The proposed stable version is **0.1.200**. Its version and changelog are prepared
on `codex/wall-tablet-local-preview`, draft PR #178. The owner subsequently authorized fixing both issues and publishing to Preview
and stable after validation. At the time of the original review, stable was
0.1.193 and published Preview was 0.1.199.

## Scope and evidence

Application reviewed: `29a2628af987dfb32cbc628dfeecfdda91951fb1`, compared with
stable main `cdba17e3fbadf0f6d51ae1366169fa3e29f3dada` (55 changed files before
this documentation/test update). The review traces the local listener, Go route
allowlist, guest service, broker, tablet registry/session store, schedule routes,
calendar projection, owner sharing, early-link response and browser rendering.
No production network settings, Home Assistant devices, real email recipients or
guest authorizations were changed during this review.

The original review update changed documentation, release metadata and two
regression tests without changing application behavior. The authorized follow-up
changes two runtime files as described below. The README now explains local reachability,
one tablet per page, enrollment versus guest links, calendar selection/colors,
QR controls, sharing and end-of-stay behavior. Tablet documentation headings no
longer sit accidentally under Local DNS diagnostics.

## Security findings

| Boundary | Review result |
| --- | --- |
| Owner operations | Enrollment, replacement, Wi-Fi configuration and sharing require the existing owner token. Page-scoped schedule lookup prevents sharing another page's stay. |
| Tablet enrollment | The ten-minute setup authorization is single-use, distinct from the resulting session, and stored as a digest. Its fragment is removed before confirmation. Session cookies are Secure, HttpOnly, SameSite=Strict and page/tablet scoped. Concurrent setup attempts admit exactly one session. |
| Phone/tablet separation | Guest phones retain ordinary sessions. They cannot use tablet routes with their phone credential; ordinary phone responses exclude tablet authorization and Wi-Fi data. QR sharing reuses the active invitation and does not extend dates. |
| Expiry and revocation | The broker checks local mode, page opt-in, registration, active projection and grant window. Actions recheck authorization immediately before HA dispatch. Revocation during action preparation prevents the command. Expired/offline projections deny access rather than extending a stay. |
| Network and route exposure | No additional listener or LayerV tablet access was introduced. Existing private-source filtering, hostname/TLS checks, route allowlists, pairing throttles and request bounds remain. Tablet URLs do not expose owner routes. |
| Rendering and storage | New labels use text nodes; early-link HTML is escaped. QR generation is local using the existing vendored library. Guest responses remain no-store with the existing CSP/referrer policy. Pair/session secrets are not logged; Wi-Fi and reusable invitation data stay in the protected owner store. |
| Early ordinary invitations | Only a valid local invitation discloses its start time; no session is issued and one-time access is not consumed. LayerV admission is unchanged. |

The shared guest QR is a bearer invitation: anyone who obtains it and can reach
the local endpoint can use the approved controls during the stay. This is the
explicit trusted-environment model, not individual identity verification. A
compromised owner/browser/host remains outside these authorization guarantees.
Protected Wi-Fi/invitation storage is not described as encrypted at rest.

This is a source review plus automated testing, not an independent penetration
test or a guarantee that all defects have been found. Physical Safari persistence,
AirDrop, suspended-screen behavior and real network reconnection remain acceptance
checks. An OS can briefly display a cached frame before JavaScript resumes;
server-side expiry still denies commands.

## Operational findings to address before stable

### R1 — Repeated durable writes while a tablet page is inactive

`wall_tablet.py:286` publishes a projection for every Wall Tablet page on each
five-second scheduler pass (`schedules.py:935`). `TabletStore.publish` writes even
when both the old and new projection are `None`. Each write flushes the file and
parent directory. A fixture measurement confirmed **20 durable writes in 20 idle
passes**, about **7.7 ms median per pass** on this development host.

At the nominal interval this approaches **17,280 writes per page per day**, even
with no active guest. This is unnecessary storage work, particularly on flash.
Actual daily counts depend on scheduler work and delays; this is not a measured
production wear rate. Active projections need their freshness renewal; do not
lengthen or remove the authorization lease to optimize this.

Recommended fix: skip an unchanged inactive projection, and collect pending work
once per publication pass where safe. Preserve the first transition to inactive,
atomic writes, page locking, active renewal and expiry checks. Verify restart,
revocation and visit-boundary tests after the change.

### R2 — Slow email can stall tablet refresh and owner changes

`schedule_routes.py:78–110` holds the page action lock and shared guest-access
lock while `send_email` contacts SMTP. SMTP uses a 15-second socket timeout per
operation (`email_delivery.py:379–392`); it is not a single total-send deadline.
The projection worker needs the same page lock, while its freshness lease lasts
15 seconds. A slow email can therefore block renewal long enough for tablet and
phone access to temporarily become unavailable. The global shared lock also
delays operations needing exclusive access, such as a mode transition.

This is an availability concern triggered by an authorized email operation, not
an unauthenticated privilege escalation. It is established from lock scope and
timeouts; a slow real SMTP server was not contacted.

Recommended fix: use the existing background delivery approach or release locks
around network I/O with carefully defined final authorization checks. Preserve
scheduled expiry and revocation; never mint a replacement invitation to hide a
send failure. Add a delayed-SMTP regression showing projection refresh and owner
revocation remain responsive.

## Efficiency and maintainability

Published registry manifests show the following sum of compressed layer sizes
(not installed filesystem size or a cold-download measurement):

| Architecture | Stable 0.1.193 | Preview 0.1.199 | Increase |
| --- | ---: | ---: | ---: |
| amd64 | 89,785,122 bytes | 89,818,405 bytes | 33,283 bytes |
| arm64 | 83,300,729 bytes | 83,333,504 bytes | 32,775 bytes |

Both retain 34 layers. No new runtime dependency, package manager, framework or
external QR service was introduced. The Dockerfile changes add `wall_tablet.py`.

Tracked application Python/static JavaScript grew from 22,192 to 23,813 lines
(about 7.3%; tests/security/packaging tools excluded). `static/admin.js` grew from
3,879 to 4,509 lines and from 159,641 to 206,822 raw bytes. Its gzip size would be
35,417 to 47,284 bytes; this comparison does not assert production gzip delivery.
The file's shared editor/calendar/tablet state is now the main maintenance concern.
Extract calendar and tablet administration modules in a separate behavior-preserving
follow-up, rather than rewriting them just before release.

Secondary follow-ups:

- `static/access.html:6` now loads the existing 45,357-byte QR library on ordinary
  phone pages too. Load it only where a QR is rendered, including owner Preview.
- `static/access.js:40` regenerates QR SVGs during the existing three-second
  page refresh, including collapsed cards. Reuse unchanged QR output while still
  clearing it on invalidation and visit changes.
- `TabletSessions` keeps rows for replaced/revoked tablets without housekeeping.
  Those rows cannot authorize without the matching current owner registration,
  so this is storage cleanup, not continued access. Add bounded cleanup later.
- `guest_share` is called per schedule in the admin listing and re-reads current
  state. Consider one validated sharing lookup per page when profiling justifies it.

A synthetic 200-entry, nonoverlapping, one-time schedule case measured about
28 ms for overlap validation and 8 ms for a month view on this host. These are
small local measurements, not worst-case recurrence/timezone benchmarks or
Raspberry Pi performance claims. Calendar queries have existing schedule/work
limits, and normal room-scale use does not justify a wholesale redesign.

## Validation

- Full existing Python suite: **722 passed**, 125 seconds.
- Tablet suite with the two new race-boundary tests: **24 passed**. The full suite
  began before these tests were added; both additions were run in the targeted suite.
- Chromium browser journeys: **47 passed**, including QR isolation, sharing,
  layouts, calendar, early access, offline expiry and revocation.
- Ruff: passed. Bandit: no findings. `git diff --check`: passed.
- Reviewed application HEAD had all required GitHub checks and CodeQL passing,
  including both architecture packages, both supported HA compatibility jobs and
  read-only release validation. Existing PR review conversations were resolved.
- Preview publication run 51371631810 validated and signed both actual images.
  Current dependency/advisory gates remain in place; their scoped applicability
  decisions do not claim every underlying library is patched. No security gate,
  threshold, deadline or branch protection was weakened for this review.
- The documentation/test/release-metadata commit requires fresh checks on its
  exact HEAD. Record those results in PR #178; earlier green runs are not a
  substitute for the merge requirements.

## Authorized release sequence

1. Address R1/R2 and rerun the affected race, calendar, restart and expiry tests.
   Collect/review updated image fingerprints if packaged source changes; do not
   copy expected hashes or bypass a failed applicability gate.
2. Retain physical-tablet acceptance as a documented limitation; the owner has
   authorized publication after the operational fixes and automated validation.
3. Review version 0.1.200 and its changelog; confirm main has not moved, all required
   exact-HEAD checks pass and all PR conversations are resolved. Publish the
   matching Preview image and listing before completing the stable release.
4. Merge through the protected PR workflow. Do not push directly to main.
5. Publish `v0.1.200` from the merged main revision using the established stable
   workflow. Verify both architecture images, manifest, signing and release validation.
6. Copy `config.yaml`, `README.md`, `DOCS.md`, `CHANGELOG.md`, `apparmor.txt`,
   `icon.png` and `logo.png` from `homeassistant-app/` to the stable App Store
   repository through its PR workflow; verify all seven files byte-for-byte.
   Preserve `access_pages` and `ghcr.io/azdane/access-pages-app`. Confirm the
   listing version matches the published image before calling the release complete.
7. The established stable workflow posts release highlights to Discord. That
   announcement is authorized as part of the stable publication workflow.

The original review did not merge or publish. The follow-up release is authorized
and must complete the protected PR and two-repository workflow above.


## Authorized operational fixes

- **R1 resolved:** `TabletStore.publish` returns without writing when both saved
  and requested projections are inactive. Active renewal and the first transition
  from active to inactive still perform the existing durable write. A regression
  exercises 20 idle passes, active renewals, one clear and another 20 idle passes;
  only the two active writes and first clear persist. No freshness limit changes.
- **R2 resolved:** sharing captures the current authorized invitation and SMTP
  configuration under the page/access locks, then releases both before formatting
  and sending email. A delayed-SMTP test proves projection renewal and exclusive
  owner revocation complete while delivery remains blocked. The in-flight email
  may still arrive after revocation, but its link is unusable; sending never
  creates/restores a grant or extends expiry. No background queue or dependency
  was added.
- Targeted tablet suite: 26 tests passed, including concurrent pairing,
  pre-dispatch revocation, idle writes, delayed SMTP and guest isolation.
- Runtime changes are limited to `wall_tablet.py` and `schedule_routes.py`.
  Fresh actual-image review and all required checks remain release prerequisites.

Validation of the operational fixes: the full Python suite passed **726 tests**
in 123 seconds. Ruff and Bandit passed. The idle measurement performed 20
projection passes with **zero durable writes** (median 0.315 ms on this host);
active renewals still wrote on every pass. These are local measurements, not
a hardware-wide performance guarantee.
