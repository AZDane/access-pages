# Permanent QR request design spike (non-production)

This directory is intentionally outside application imports and packaging. It
adds no HTTP route, QR generator, notification sender, or released feature.
Run `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s spikes/qr_request -v`.

## Findings from the current application

- The Local Only listener currently admits only the guest grant route. A QR
  request form would require a separate, narrowly allowed route and must keep
  existing TLS, source-network, connection, and admission limits. This spike
  does not change that listener. The proposed QR route is rejected at the
  listener's first HTTP route dispatch, before the existing guest proxy and
  Guest Service. An empty enabled-QR registry must return immediately. An
  enabled-only bounded registry permits a constant-time identifier lookup;
  disabled pages have no entry and cannot cause a backend call. A proposed
  listener-readable projection would contain only the current mode and active
  opaque QR identifiers, never page metadata or grants. Atomically replace and
  read it for each QR request; fail closed if missing or malformed. Remove an
  identifier before disable, regeneration, deletion, or a LayerV transition,
  and publish a new identifier only after its authoritative state is enabled.
  This avoids giving the listener read access to the page store or new HA
  permissions. `app_runner` can observe a mode transition before it has
  stopped the old listener, so a stale startup snapshot alone is insufficient.
  The backend must still recheck authoritative state under the page lock.
- The App already uses `SUPERVISOR_TOKEN` with `/addons/self/info` to read its
  own network mapping. The same response should supply the installed full App
  slug, avoiding a new Supervisor permission. Confirm `data.slug` on supported
  HAOS versions before relying on it.
- HA Core's `/api/config` returns `internal_url` and `external_url`; either may
  be null. A null setting does not mean HA has no usable address: HA Core's
  `get_url` helper can also choose a detected network or Cloud URL. The App
  cannot assume that the configured fields alone identify the address an
  administrator can use from their current network. These are candidate
  origins for an administrator email link. Never
  email a session-bearing `/api/hassio_ingress/...` URL or the internal
  `http://supervisor/core` endpoint. Validate scheme, host, port, credentials,
  and path; prefer a configured HTTPS external URL. A local internal URL is
  usable only where the administrator can reach it. If neither suitable URL is
  available, investigate a narrow existing-permission path to HA's resolved
  URL or capture and verify the origin used by the authenticated administrator.
  If neither yields a suitable URL, offer an explicit owner-supplied HA URL or
  make email notification unavailable while mobile notification remains an
  option. Never derive an emailed URL from a visitor-supplied Host header or
  assume an HA IP is stable, remotely reachable, or the correct proxy origin.
- HA's frontend handles `/app/<installed-slug>` by creating an authenticated
  Ingress session. The App's Ingress root maps to `/admin`. A deep link should
  open the admin shell and its pending-request inbox; it should grant nothing.
  A prefilled form can remain an inbox action in the first release.
- Companion App notification docs support a relative `url` on iOS and
  `clickAction` on Android. The existing broker notification route currently
  sends only title and message; it would need an admin-only fixed panel path
  field, not an arbitrary URL. If mobile notifications are included, verify
  both the modern notify entity path and legacy mobile service path with
  automated broker tests. A real-device tap is optional validation; it must
  not require the owner to register a primary phone with the Demo instance.
- The current manual guest flow writes the grant before calling
  `_send_guest_invitation`. It returns a created grant with `sent: false` on
  SMTP failure. The existing email template can be reused unchanged, but
  there is no admin resend endpoint. The admin UI currently says “sent” after
  SMTP accepts the message; this does not establish inbox delivery.
- The existing `/api/admin/email/test` sends a message and audits the result,
  but `SMTPConfigStore.configured()` checks only saved configuration. There is
  no durable proof that the current SMTP settings passed a test send. QR
  enablement will need a recorded success tied to the current settings and
  invalidated whenever those settings are changed or deleted. The test's
  acceptable age remains a product decision; delivery can still fail later.
- The manual admin route in `admin.py` holds `page_action_lock` and the
  `GUEST_ACCESS` lock around the entire `_create_qurl` call, including its
  final page load and replace. Revoke, page update/delete, and mode switch
  take the page lock too. Inspection of `_create_qurl` alone misleadingly
  suggested a released manual-creation race; the route wrapper prevents it.
  A QR approval handler must obey the same lock order and recheck current
  page, mode, generation, and grant state before committing.
  `test_manual_lock.py` exercises concurrent calls to the real manual admin
  route and verifies that the second creation cannot enter the helper until
  the first releases the page lock.
- Existing scheduled invitations already use a stable Message-ID and reuse
  the same saved grant for SMTP retries. Their recovery pattern is useful, but
  QR requests need admin-initiated retries and a separate request association.

## Proposed request lifecycle

The App currently offers an approved guest's access-link QR labeled “Access
Pages qURL” in the sharing panel. That label does not explain what access it
provides. The permanent request QR must have its own **Guest access requests**
section in Local Only page settings, outside the invitation-sharing panel.
Label it **Reusable request QR** and lead with this owner-facing explanation:

> Put this QR where visitors can scan it to ask for access to this page. A scan
> does not give anyone control. Each request appears in your pending requests;
> you review it, choose how long access lasts, and create a guest. The guest
> receives a separate, time-limited access link by email after you approve.
> This QR stays available for future requests until you disable or regenerate it.

The owner UI must identify the two QR types where they appear:

| Owner sees | Purpose | Where to use it |
| --- | --- | --- |
| **Reusable request QR** | Opens a request form; each new grant requires owner approval. | Post for visitors to scan. |
| **Guest access link QR** | Opens one approved guest's access link; its access is limited by that grant. | Share only with that guest. |

In the production UI, replace the existing generic “Show QR codes” and
“Access Pages qURL” labels with **Show guest access link QR** and **Guest access
link QR**. The request QR section should show whether requests are enabled,
link to the pending-request inbox, and offer printing, regeneration, and
disable controls. Explain there that disabling or regenerating the QR stops old
request links and clears their pending requests, while existing approved guests
retain access until their own expiry or revocation. Preview the printable sign
before enabling or printing. “Temporary access” alone is too vague. The sign
should say, for example:

> **Want to use the smart-home controls here?**
>
> Scan to request guest access. Homeowner approval is required. If approved,
> your access link arrives by email.

The public form should say “Request guest access” and explain that the owner
reviews the request before any invitation is sent. Its receipt should say
“Request received. If the owner approves, an access link will be emailed to
you.” These are generic descriptions of the workflow; neither the form nor
receipt may disclose the page name, entities, Areas, or specific available
actions. The admin preview should make clear that the printed QR opens the
request form, not an approved guest link.

1. Store only a random QR identifier/generation and a 24-hour pending
   request containing validated name and email. The public form uses generic
   text and returns the same response for valid submissions and duplicates.
   It never reveals the page, Areas, resources, or actions. Syntax validation
   does not verify identity: show both name and email to the administrator as
   visitor-supplied, unverified claims.
2. Require Local Only, working local HTTPS admission, tested SMTP, and at
   least one configured administrator notification channel at enable time.
   “Working” means a recent test message was accepted by SMTP, not a promise
   of future delivery. If the chosen channel fails, keep the request in the
   inbox and surface an administrator-visible failure.
3. Bound pending requests to 10 per QR generation and a separate global cap.
   Reassess the per-QR cap against the longer pending lifetime: a full inbox
   must not let a few bogus requests silently block legitimate visitors for a
   day. Administrators need a safe way to dismiss requests and free capacity.
   Apply per-source, per-QR, and global rate limits before notification. Dedup
   the same normalized email within a QR generation while pending; suppress
   repeated notifications. Use a conservative message count budget even when
   attackers vary email addresses or source IPs.
4. Selecting a pending inbox row fills the existing guest form. The admin
   chooses duration and explicitly submits. Reserve a unique grant ID and
   duration in a durable request journal before writing the existing page
   grant. A second approval sees the same reservation and cannot create a
   second grant. Serialize page grant creation with revocation, deletion, and
   mode changes; recheck current page, mode, QR generation, and grant state
   under that lock immediately before commit.
5. Reconcile a reserved request after restart against the authoritative page
   store. If its grant exists, mark approved. If no grant exists, leave it for
   explicit admin continuation using the reserved ID; do not auto-create a
   grant. If the request expired, QR changed, page disappeared, or mode ceased
   to be Local Only, invalidate the reservation. Approved grants follow the
   existing revoke/expiry rules; QR disable/regeneration does not revoke them.
6. Save an invitation attempt as “sending” before SMTP; convert an interrupted
   attempt to “uncertain” on restart. On failure, show
   “grant created; invitation not confirmed” and offer an explicit retry that
   reloads the same active grant and link. Recheck expiry/revocation immediately
   before send. Serialize the active-grant check and bounded SMTP attempt with
   page revocation and mode change, so a retry cannot start after either has
   taken effect. A stable Message-ID reduces duplicate inbox messages if SMTP
   accepted just before a crash; it cannot guarantee exactly-once email.
   Once SMTP accepts, show “accepted by email server; inbox delivery unknown.”
7. A guest who lost an accepted invitation needs an explicit administrator
   **Replace Access Link** action, distinct from delivery retry. For a Local
   Only grant, reserve the replacement in the journal, then rotate the
   bootstrap secret and saved URL in the existing grant under the page and
   guest-mode locks after rechecking that Local Only is still active.
   Keep the grant ID, permissions, and original expiration. The old URL must
   stop working immediately. Existing guest sessions are bound to the old
   token hash and also cease to work; warn the administrator before replacing.
   Reconcile a crash before or after the page write against the current grant
   hash and saved URL, then send the fresh URL with a new Message-ID. An
   uncertain retry of that same email attempt retains its Message-ID. Never
   create a second grant or extend access through this action. QR disable or
   regeneration does not prevent replacing an already approved, active Local
   Only grant. Reject replacement after expiry, revocation, page deletion, or
   a switch to LayerV. For the initial release, reject replacement of **all**
   single-use grants: changing their token hash would let a consumed
   single-use invitation be redeemed again. A replacement for such a grant
   requires a new request and explicit new grant. Confirm the recipient and
   rate limit replacements.
8. Retain the saved bootstrap link only while manual copy/sharing or an
   unfinished delivery attempt needs it. A deliberate replacement can mint a
   fresh URL even if the prior saved copy was removed by “Finished Sharing.”
   Remove saved links on expiry/revocation. Retain the request-to-grant
   association until grant end and relevant audit retention; purge other
   personal request data promptly. Purged IDs always fail closed. Pending
   requests survive normal restart with their original expiry and no
   automatic repeat notification.

## Recovery and security checks exercised here

The `journal.py` prototype uses SQLite `BEGIN IMMEDIATE` to make reservation
atomic. Tests cover a ten-pending cap and 24-hour expiry, concurrent claims,
crashes before and after the existing `PageStore` grant write, QR generation
invalidation, Local Only mode change, same-grant email retry, deliberate
same-grant renewable-link replacement across crashes, and grant revocation.
`test_local_link_rotation.py` exercises the current Local Only broker: changing
the bootstrap token hash rejects the old link and existing session while the
same grant and expiration admit the new link. The future production action
must verify the grant is renewable and active under the page lock before
rotation; the broker alone does not decide whether replacement is allowed.
No network listener or production store reads this prototype.

The `edge_gate.py` model tests the disabled default, LayerV, disabled page,
invalid/expired/regenerated identifier, deleted page, and mode change. Denied
model requests never call a fake backend, so pending records, notifications,
grants, page metadata, and HA actions remain untouched. This is **design
evidence only**. The corresponding negative integration tests against the real
listener, request store, notification sender, and HA broker remain a mandatory
gate before a production endpoint can be proposed. The current production
listener's route allowlist rejects every `/r/...` path today. The spike's
`test_current_listener.py` invokes the real listener handler and verifies
these requests stop before guest route lookup or upstream connection.

A future QR POST needs exactly one Origin header matching the configured
Local Only HTTPS origin. The listener should validate it and forward that
single validated value only on the QR route. The guest route's existing
header allowlist should stay unchanged. An exact Origin check prevents browser
cross-site form submission; it is not proof of visitor identity because
non-browser clients can choose their own header.

Production QR approval still needs a single page-level lock/fencing rule
around request reservation and the actual grant write. The manual admin route
already serializes its grant creation, but this spike has no approval route
and does not prove that a future one preserves that rule. Keep the request
journal separate from access authority: only the existing grant in
`PageStore` and the current guest admission checks may authorize access.

The QR registry must never authorize a grant. The request service must check
the current page mode, QR generation, expiry, and enablement again under the
page lock before allocating a pending record or approving a grant. This
second check closes a stale listener-snapshot window during disable,
regeneration, deletion, or LayerV switch. Rate limits and notification budgets
apply only after that check. A disabled or absent page must produce the same
generic response as an invalid identifier, without page metadata.

Native cold-backup rollback detection already revokes restored guest grants
and sessions. The future QR store must also rotate/clear QR identifiers and
pending requests in the same pre-start recovery step. Manual filesystem copies
of both backup markers remain outside the existing rollback guarantee.
The prototype exercises request invalidation and an empty listener registry
after detected rollback; it does not wire either operation into the native
startup sequence.

## Live HAOS Demo validation (2026-12-01)

On an isolated HAOS 18.4 VM with Supervisor 2026.11.0 and Core 2026.11.3,
the fresh Home Assistant configuration loaded only built-in Demo entities and
excluded LAN discovery integrations. Access Pages ran in Local Only mode with
the guest `8443/tcp` host port unmapped. This VM is a disposable test instance;
no production-accessible QR request route or grant was created.

- The App's existing Supervisor token successfully read `/addons/self/info`.
  Its `data.slug` was the installed full App slug
  (`d3aed051_access_pages`), with no added permission.
- A fresh mobile-sized browser opened `/app/d3aed051_access_pages`, was sent
  to Home Assistant's login, and reached the Access Pages admin panel after
  test-owner authentication. A direct Ingress request without an Ingress
  session returned 401; a session created through HA's authenticated
  `supervisor/ingress/session` WebSocket command returned the onboarding or
  admin page. The session-bearing Ingress URL is unsuitable for email.
- Authenticated `/api/config` returned null for both `internal_url` and
  `external_url` on this clean install. Administrator email links therefore
  need a configured HA URL or an explicit alternative; this installation
  cannot supply one automatically.
- The reviewed Area and compact-card files were built into a **local-only
  disposable test image** based on the public 0.1.169 App image. The image
  was neither pushed nor released. A page with four Demo controls rendered
  entity-level and inherited device-level Areas, an Unassigned group, and
  compact cards together. An approved preview action changed only a Demo
  fan. The page and test image survived a normal App restart. This validates
  the test environment and those UI changes, not a QR production flow.

No Companion App was registered, SMTP was not configured, and the Local Only
certificate/listener was not enabled. Delivered email links, guest
invitations, and the public QR denial matrix still require their respective
live or production integration checks. A Companion App tap is not a gate for
owner review of the QR workflow.

## Confirmed direction and open validation

The administrator accepted a 24-hour pending-request window and the fact that
replacing an access link invalidates existing guest sessions. These remain
design choices in this non-production spike; no QR route or replacement action
is enabled in the App.

- Use administrator email as the notification channel for the first private
  end-to-end QR trial. This avoids connecting the owner's primary Companion App
  to the disposable Demo instance. If mobile notifications are included in
  the initial production scope, test both broker notification paths and their
  fixed admin-panel URL in code; a spare-device tap is useful but optional.
- Test administrator email links with external, internal, detected network,
  and Cloud HA URLs, and the genuinely missing-URL case. Determine whether an
  existing-permission HA URL lookup or administrator-verified browser origin
  avoids a new setting. If no suitable URL exists, require a configured mobile
  target or an explicit owner-supplied URL for administrator email links.
- Support explicit **Replace Access Link** after SMTP acceptance for an active
  renewable Local Only grant when a guest loses the invitation. Keep the same grant
  and original expiration, mint a fresh bootstrap URL, confirm the recipient,
  and rate limit replacements. A failed/uncertain delivery retry uses the
  current link; replacement gets a new Message-ID. For initial scope, do not
  replace single-use grants because rotation can silently permit another
  redemption. Do not relax the SMTP prerequisite.
- Approval starts a new grant with its own duration; the visitor need not
  remain on the form for the 24-hour request lifetime. Check whether the
  preliminary ten-pending cap creates an unacceptable denial of service over
  a day and add admin dismissal before production enablement.
- Confirm the request journal's global cap, per-source rates, short retention
  periods, and audit fields during security review. The prototype implements
  only the per-QR pending cap; no public input or rate limiter exists here.
- Verify with a novice owner that they can identify which QR can be posted,
  explain that scanning it does not grant control, locate the pending-request
  inbox, and describe how approval, duration, and invitation email work. They
  should recognize that disabling or regenerating the request QR leaves
  previously approved guests active, and that an approved guest's access-link
  QR must be shared only with that guest. The printed card, admin settings,
  request form, and receipt must state when approval and email delivery occur;
  none may promise immediate access or reveal a specific authorized resource.

## Upstream sources

- [HA App Ingress guidance](https://contributors.home-assistant.io/apps/guides/presentation/)
- [HA Core `/api/config` implementation](https://github.com/home-assistant/core/blob/dev/homeassistant/components/api/__init__.py)
- [HA Core URL configuration](https://github.com/home-assistant/core/blob/dev/homeassistant/core_config.py)
- [HA instance URL selection](https://contributors.home-assistant.io/core/integrations/instance-url/)
- [HA App panel implementation](https://github.com/home-assistant/frontend/blob/dev/src/panels/app/ha-panel-app.ts)
- [Companion notification tap URL guidance](https://companion.home-assistant.io/docs/notifications/notifications-basic/)
