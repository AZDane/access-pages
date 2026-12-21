# Wall Tablet pilot: enrollment and onboarding review

Status: design and interactive preview, not an enabled pilot. Items 1–3 are
implemented separately. This document makes Items 4–5 concrete for the owner's
review before introducing a new persistent access principal. The original
rollout requires material architecture questions to be resolved with the owner.

Open [the interactive preview](previews/wall-tablet.html) through a local HTTP
server. All rooms, networks, credentials, links, and phone sessions in it are
synthetic. It illustrates transitions; it is not an authentication implementation
or evidence of live LayerV interoperability. Preview files are excluded from the
application image by the existing `docs` exclusion.

## Recommended experience

1. The owner enables the private pilot on one page and chooses its schedule
   collection. All enabled schedules for the page contribute visits. Do not bind
   the tablet to one named guest: that would prevent it following the next guest.
2. The owner selects **Enroll wall tablet**. The tablet shows a short-lived
   pairing challenge; the owner confirms that specific tablet once. The owner
   can name and revoke each display independently. Enrollment is distinct from
   admitting phones and requires no Home Assistant login on the tablet.
3. The tablet bookmarks a stable display address. It shows the active visit's
   page controls and invitation QR, or an inactive screen between visits. A
   private endpoint returns a visit ID, revision, hard deadline and short freshness
   lease. The display clears controls and QR codes when either deadline expires,
   even if the network is unavailable. It never continues showing an old QR while
   reconnecting. A fresh response is required before controls return.
4. Guests scan the current invitation. Each phone receives its own existing
   guest browser session, bounded by that visit. Visiting a later occurrence on
   the tablet does not upgrade an earlier phone session. A saved old link expires.
5. The owner may select **Wi-Fi access** alongside the page's entities. When
   enabled, the display presents **1. Connect to Wi-Fi** and **2. Open room
   controls** together. Without it, only the room-controls QR appears. This is
   a page feature, not a Home Assistant entity.

## Transport and enrollment

| Concern | Local-only | LayerV |
| --- | --- | --- |
| Stable address | Existing configured HTTPS guest origin plus a non-secret display ID | Dedicated private display resource, separate from per-visit guest resources |
| Initial admission | Short-lived, single-use pairing challenge confirmed in authenticated administration | Provider browser access request approved once for the actual tablet, followed by Access Pages pairing |
| Persistent authority | Revocable, page-scoped display cookie | Same application display cookie plus provider admission; neither substitutes for the other |
| Network requirements | Tablet and phones must be able to reach the configured local guest listener; they do not need direct HA access | Provider connection and HA host's existing outbound connector |
| Returning after restart | Stable address plus stored display credential, revalidated against current schedule | Private provider route must restore browser admission and application cookie scope, then revalidate current schedule |

The pinned qURL 4.11.2 [official CLI documentation](https://github.com/layervai/qurl-integrations/blob/v4.11.2/apps/cli/README.md#qurl-requests-approve-and-deny)
describes browser access requests for private resources, approval by a code
displayed on the recipient's device, and removal of approved devices. Its
[private resource documentation](https://github.com/layervai/qurl-integrations/blob/v4.11.2/apps/cli/README.md#private-crids)
distinguishes persistent device approval from short-lived links. It also explicitly
handles deployments that do not yet offer access requests. This supports the
proposed direction; it does not establish support on the user's deployed service.

**Decision for review:** accept one-time provider browser pairing during tablet
setup, provided a real compatibility trial proves cold reload, expiry of the
provider's short-lived link, restart and cookie/origin continuity. No per-guest
approval is involved. If the deployment lacks that contract, keep the pilot
disabled in both modes until a supported equivalent exists. A CLI running on
every tablet, a permanent public qURL, and automatic guest-invitation extension
are not substitutes for this contract.

The existing publisher explicitly creates public per-guest resources and uses
expiring qURLs. Reusing it unchanged would not implement a persistent private
display. Do not change existing resources' visibility or publish a root route.
A new display publisher must expose only the display's own route family.

## Authority boundaries

- Store hashed display credentials separately from guest grants, with display
  ID, page ID, schedule-collection ID/revision, creation time and revocation.
  A credential has no administration, invitation-minting or arbitrary HA access.
  Its cookie is Secure, HttpOnly and scoped to the display route. Enrollment
  secrets must be single-use, expire promptly, be scrubbed from URLs and never
  appear in the guest QR or normal page payload.
- Broker authorization checks the display enrollment, page assignment, enabled
  pilot flag, current schedule revision and active half-open interval
  `[start, end)` on every read and command. Commands also include the rendered
  occurrence ID/revision so a stale tap cannot operate in the next visit.
- The admin scheduler alone creates the occurrence's invitation using the
  existing durable mint/commit/retirement flow. It publishes a narrowly scoped
  display projection to the broker; the guest worker must not read the admin
  scheduler database, provider credentials or SMTP secrets.
- The display projection includes only the current invitation and approved
  controls. A missing, stale, inconsistent or multiply active projection means
  inactive. Persisted data is revalidated after restart and clock rollback.
- A shared tablet invitation must be renewable within its original occurrence
  and accept multiple independent browser sessions. It is not a one-time link.
  Owner replacement revokes the previous grant and its sessions before exposing
  the replacement. Ordinary refresh never mints an invitation.
- Existing calendars require a recipient email and normally use verification.
  **Proposed explicit pilot setting:** a display-sharing policy, with
  multi-use invitation and no recipient-email verification for phones scanning
  the tablet. The owner must opt in; do not silently weaken an existing emailed
  invitation. Require the owner to resolve incompatible schedule settings before
  enabling the pilot. Use one display invitation per occurrence; optional email
  delivery can carry that same link under its explicitly selected policy. Tablet
  delivery must work without SMTP configuration or a recipient address. Anyone who copies that
  invitation may use it until expiry; seeing the QR does not prove local presence.
- Revoking a display prevents further display reads and commands. Provide an
  explicit accompanying choice to revoke the current display invitation and all
  its phone sessions. Cancelling the visit or disabling the pilot revokes both.
  Provider device removal alone is insufficient: issued links can retain their
  existing expiry, so the application must deny the display immediately too.

## Scheduling decisions

The requirement is no overlapping enabled schedules anywhere on a Wall Tablet
page, including across different named guests. Back-to-back visits are allowed.
Checks must be atomic with page enablement, schedule create/edit/resume and guest
batch edits; a scheduler check alone leaves a race. Active previously issued
windows also count until their grants have actually been revoked.

Existing weekly schedules can have no end date and can use different timezones.
A finite look-ahead cannot prove that such schedules never overlap.
**Recommended pilot constraint for review:** one page timezone for all assigned
schedules. Check weekday/time interval intersections over their complete date
bounds, including overnight tails and unbounded recurrence. Preserve the existing
rule that ambiguous/nonexistent DST times are skipped. Conflicting legacy
schedules must be edited explicitly before enablement; never silently convert
their timezone. If mixed timezones must remain supported, require a finite end
date and enumerate the complete authorized range with resource limits.

Editing a running visit first retires its old authority. A schedule worker crash
cannot restore the old invitation. A page reassignment requires a new enrollment
or explicit owner reassignment that revokes the previous display session.

## Wi-Fi card contract

Owner fields: network name (SSID), supported security type, password, optional
hidden-network flag. Initial compatibility target: WPA/WPA2 Personal and open
networks. WPA3-only, enterprise networks and captive portals require separate
compatibility work, not a guessed QR type. Validate UTF-8 SSID byte length and
password bounds; escape QR delimiters and reject unsupported values.

Use the existing locally bundled QR generator with a white quiet zone. The
owner must see: **The Wi-Fi QR contains the network credentials. Anyone who can
view or photograph it can copy them.** Written passwords stay hidden unless
explicitly revealed. Wi-Fi credentials are not access tokens and must not be
included in phone sessions, normal guest projections, page listings, translated
owner copy, activity logs, error reports or invitation emails.

Keep Wi-Fi configuration in protected owner storage, separate from ordinary page
JSON because current guest/broker projections consume that file. A display-only
broker operation reads the selected configuration after enrollment and active
occurrence authorization. Never filter a secret out only in JavaScript. Password
changes invalidate the cached QR and display lease. An empty password field in
the owner editor must have an explicit keep/replace/clear meaning.

Both QR codes disappear outside an active occurrence, after revocation or on
loss of fresh authorization. Wi-Fi bytes remain stable across visits until the
owner edits them; the invitation changes per occurrence. A guest VLAN must have
an explicit path to the configured local listener for local-only operation;
generating its Wi-Fi QR does not configure that path or the router.

## Acceptance gates before pilot activation

1. Approve the one-time tablet pairing experience, display-sharing policy and
   timezone constraint. Verify deployed LayerV private-browser support.
2. Implement isolated enrollment storage, broker routes, display transport and
   scheduler projections; add the flag defaulting off. No runtime code is enabled
   by this design PR.
3. Test unauthorized route reads/commands, enrollment replay, wrong display/page,
   guessed IDs, stale revision, revocation races, clock rollback and corrupted
   state. Verify ordinary guest payloads contain neither Wi-Fi data nor display
   credentials, including errors and cached responses.
4. Test two phones in visit A, boundary expiry, visit B, and rescan. Visit A phones
   remain denied in B. Exercise replacement, cancellation, edits, overlapping
   recurrence, DST, overnight visits, atomic concurrent writes and back-to-back
   windows.
5. Exercise network loss, wake/reload, broker/scheduler/App restarts, provider link
   expiry and display re-enrollment in **both** transports. Verify TLS, cookie
   scope, native confinement and the broker/scheduler file ownership contract in
   the packaged image, not only mocks.
6. Scan both QR codes on actual iOS and Android devices, test special characters
   and hidden networks, inspect phone responses for absent Wi-Fi data, and repeat
   successive visits on a real guest VLAN. Automated preview tests do not replace
   these checks.
7. Finish owner setup/troubleshooting documentation, fluent-speaker review of
   the new screen copy, retained evidence and the normal release gates. Obtain
   publication approval before the two-repository release process.
