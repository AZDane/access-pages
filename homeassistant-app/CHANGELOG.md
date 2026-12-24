# Changelog

## Unreleased

- Recover Wall Tablet access automatically after a temporary authorization failure, including when returning to the page. Clear controls and QR codes until a fresh authorized response arrives; retain server-side expiry and revocation checks.
- Preserve the current stay identifier when submitting tablet controls, so clearing stale display state does not reject valid commands. Never automatically replay a failed command.

## 0.1.201

- Explain that Wall Tablet controls appear automatically when a scheduled guest stay begins, with guidance to add a guest and choose stay dates.
- Hide the misleading “No controls assigned” message between stays; retain it for genuinely empty active pages. Update all seven guest languages.

## 0.1.200

- Avoid repeated durable writes when Wall Tablet pages remain inactive; preserve active freshness renewal and the first inactive transition.
- Send shared guest email without holding page or authorization locks, so slow SMTP cannot block tablet renewal or owner revocation. Delivered links still obey server-side expiry and revocation.

- Add local-only Wall Tablet pages for trusted environments: one browser-based tablet per page, one-time setup, persistent enrollment, and owner-controlled replacement or removal.
- Manage guest stays in a colored availability calendar with date-range selection, exact times, same-day changeovers, and overlap prevention. Allow multi-day schedules within the configured qURL lifetime.
- Show collapsible, arrangeable phone-access and optional Wi-Fi QR cards during active stays. Keep tablet authorization separate from ordinary phone sessions, and expire guest access at the end of the stay.
- Share active guest invitations by link, downloadable QR, or configured email without extending access. Explain early local invitations and inactive tablet state.
- Add a step-by-step Wall Tablet README and clarify calendar colors, local reachability, and the difference between setup and guest links.

## 0.1.199

- Preview: simplify browser-only tablet setup with Send setup link, Show QR code and Copy setup link. Keep existing one-use, ten-minute pairing.
- Share an active Wall Tablet guest invitation by link, downloadable QR or configured email without creating or extending access. Explain local-network reachability and withhold sharing before the stay starts.
- Show a helpful enrolled-tablet waiting state between guest stays.
- Show the start time for valid local invitations opened early without consuming one-time access or creating a session. LayerV admission remains unchanged.

## 0.1.198

- Preview: put the guest name above the booking calendar.
- Match guest colors across calendar dates, a compact legend and the guest list.
- Split arrival/departure and changeover days diagonally; retain exact times and distinguish same-day stays.
- Select a guest below the calendar to open the relevant month and highlight their booked dates.

## 0.1.197

- Preview: use the occupied calendar to select start/end dates and available times, including same-day changeovers and cross-month stays.
- Add an explicit Start now option for new Wall Tablet guests, preserving the chosen expiry.
- Hide and group Wall Tablet editor settings when the mode is disabled/enabled.
- Withhold both QR cards and Wi-Fi details outside active guest stays, including older saved configurations.
- Use compact phone/Wi-Fi buttons and reorder QR cards in Edit and Preview; assign their area groups in Edit.

## 0.1.196

- Keep Guests as the place to manage Wall Tablet stays; separate Tablet setup handles pairing and Wi-Fi. Explain that one guest can represent a person, family or group.
- Limit each page to one tablet authorization, with confirmed replacement and removal. Older multi-tablet setups require replacement or removal of extras.
- Add compact month occupancy calendars with exact times, recurrence/timezone handling, issued-access visibility and overlap feedback. Collapse guest details to keep the list compact.
- Make tablet QR cards collapsible and default them to collapsed; owners can choose expanded defaults. Retain freshness, expiry and ordinary phone isolation.
- Require confirmed page-mode transitions that end existing access and stop schedules. Reject regular invitation creation on Wall Tablet pages; retain a review path for legacy regular access.

## 0.1.195

- Give Wall Tablet its own setup entry on the page list, with separate Pair a tablet, Visits and Wi-Fi screens. Keep ordinary email scheduling in Guests.
- Generate a locally rendered, one-time pairing QR with an expiry countdown and copy/open-link alternatives. Pairing works before a visit is scheduled.
- Keep tablet visits out of the scheduled guest list and preserve them when pausing scheduled email guests. Clearly label page-wide access revocation.
- Fix tablet setup button contrast, checkbox sizing and responsive layout. Preserve existing enrollment, visit dates, permissions and guest behavior.

## 0.1.194

- Bring the 0.1.193 guest-loading hotfix and UTC DNS diagnostics into Preview while retaining Wall Tablet mode and multi-day calendar visits.
- Complete the image-bound SQLite assessment for Preview's tablet and scheduling paths and retain the existing security review deadlines.
- Fix browser-test cleanup during live refresh without changing guest behavior.

## 0.1.193

- Stable hotfix based on 0.1.189. Does not include Preview's Wall Tablet mode or multi-day calendar changes.
- Fix guest pages stuck at “Loading available controls…” by allowing the guest language module, translations, theme stylesheet and Thai font through the isolated guest endpoint. Keep owner-only assets blocked.
- Add UTC-stamped local DuckDNS update and certificate-operation diagnostics, including update triggers and observed DNS values, without logging credentials.

- Refresh reviewed publisher closure records and add an image-bound assessment of the unused SQLite FTS5 path; retain security checks and existing review deadlines.

## 0.1.192

- Fix guest pages stuck at “Loading available controls…” by allowing the guest language module, translations, theme stylesheet and Thai font through the isolated guest endpoint. Keep owner-only assets blocked.
- Log local DuckDNS update attempts and results with UTC timestamps, the trigger, observed A/AAAA records and intended records. Distinguish unavailable DNS observations from empty answers; never log credentials.
- Log provisioner startup and certificate-operation start/completion/failure to help investigate unattended DNS activity.

## 0.1.191

- Allow multi-day calendar visits in Local-only and LayerV modes, up to the configured qURL lifetime (default 30 days), instead of a separate 24-hour visit cap.
- Add an end date for one-time visits and an end-day offset for weekly occurrences. Preserve existing overnight schedules and timezone behavior.
- Count advance delivery against the invitation lifetime. Keep LayerV's separate per-session limit, exact server-side expiry and revocation unchanged.
- Reject overlapping multi-day Wall Tablet visits, including recurring visits that overlap themselves and edits that overlap already-issued access. Permit back-to-back visits and restore the same current visit QR after restarts.

## 0.1.190

- Add local-only Wall Tablet pages with one-time pairing and individually revocable persistent tablet enrollment.
- Display calendar-controlled guest QR invitations, shared by multiple phones with separate guest sessions. Preserve visit expiry, recurrence and existing lifetime limits.
- Reject overlapping Wall Tablet schedules; keep enrollment between visits and recover current access after restarts.
- Add optional locally generated Wi-Fi QR cards, including an owner-controlled between-visits option. Keep Wi-Fi credentials out of ordinary guest responses.
- Arrange tablet QR cards in Preview, support seven guest languages, and clear stale tablet controls/QR data on offline or expired access.

## 0.1.189

- Restore the top guest-page logo under Show Access Pages branding; always keep the small footer logo visible.
- Choose the default guest language in Edit and optionally show the guest language selector (off by default). A hidden selector always uses the owner's selected language; explicitly enabled selectors stay enabled.

- Keep the Preview toolbar and Arrange layout buttons compact and within the screen on phones and tablets.
- Dropping on any part of a card now moves the dragged card into that position, including across rows.
- Replace ambiguous up/down arrows with Earlier/Later ordering controls.

## 0.1.188

- Add owner preview layout arrangement: drag cards within areas, reorder whole areas, and adjust columns and compact cards with Save/Cancel.
- Preview phone and tablet orientations at their actual viewport sizes; pause device commands while arranging.
- Enclose grouped areas in subtle boxes and preserve current permissions and guest access when saving layouts.
- Detect conflicting layout/resource edits before saving.


## 0.1.187

**Preview Items 1–3: layout, device controls and guest languages**

- Include the Item 1 responsive layout, source-selector refresh fix and automatic LayerV API-key setup after switching from local-only mode.
- Offer separately approved climate presets, fan modes and swing modes, plus supported light colour and colour-temperature controls in More settings. Existing pages gain no additional permissions automatically.
- Keep supported brightness controls available while a light is off, and indicate when its current value is unavailable.
- Add English, Thai, Dutch, Spanish, French, German and Danish guest interfaces, with automatic browser-language selection and a guest language selector.
- Offer optional translated page titles, welcome messages and device names, plus selectable invitation and scheduled-email languages. Administration remains in English.
- These translations are available for testing and still need fluent-speaker review. Wall Tablet and Wi-Fi/guest QR features are not included.

## 0.1.186

**Keep source selection steady during live updates**

- Keep the media source dropdown open while live playback, volume and other device status updates arrive, both inline and inside More settings.
- Show the latest device source after the guest finishes interacting. Permission changes, changed source options, connection loss and access expiry continue to take effect.
- Retain the Item 1 layout improvements and Local-to-LayerV setup fix.

## 0.1.185

**Open LayerV setup when switching from local-only mode**

- When no LayerV API key has been configured, switching from local-only mode now opens the API-key setup form directly inside the current Home Assistant view.
- Handle brief interruptions while the App changes modes without requiring the owner to reopen Open Web UI. Existing guest revocation and schedule pausing are unchanged.
- Retain the Item 1 guest layout improvements from Preview 0.1.184.

## 0.1.184

**Guest layout preview — Item 1**

- Pack cards into responsive columns without leaving large gaps below shorter cards. Choose automatic layout or up to four columns, with fewer columns on narrow screens.
- Use a smaller header, hide empty descriptions, and let owners choose whether to show Access Pages branding.
- Keep supplementary controls in an optional settings dialog that works on phones and tablets.
- This preview contains Item 1 only; additional device controls, guest languages, and Wall Tablet features are not included.

## 0.1.183

**Security updates and LayerV connection recovery**

- Upgrade the signed LayerV qURL runtime from 4.2.0 to 4.11.2, including improved recovery after controller connection loss and bounded retries for temporary connection-readiness errors.
- Refresh the signed Chainguard runtime, build the guest endpoint and LEGO with Go 1.27.5, and update LEGO to v5.10.3. Verify installed Python and glibc fixes and reject invalid HTTP content lengths in the standalone runtime.
- Preserve saved pages, settings, and existing LayerV enrollment. A native backup rollback continues to revoke restored guest grants and sessions.
- Keep both architecture images subject to fresh, image-bound security evidence. Nine application-specific non-applicability assessments remain bounded through February 25, 2027 and must be reassessed before February 26, 2027; these assessments are not package fixes.

## 0.1.182

**Clearer guest cards on phones**

- Keep the configured welcome message visible at phone widths.
- Give compact cards a full row when two columns would crowd names, states, or controls; keep compact multi-column cards on wider pages with even row heights.
- Let long names, sensor values, and climate controls wrap within cards without horizontal scrolling.

## 0.1.181

**Replace a deleted scheduled invitation**

- Show accepted scheduled invitation emails and their replacements in the guest's invitation history.
- Let the page owner send a replacement to the original recipient while the access window remains active. The old link and sessions are revoked before a fresh LayerV qURL or local HTTPS link is emailed.
- Keep the original access start, end, permissions, and verification requirement. Allow up to three replacements per access window, at least one minute apart.

## 0.1.180

**Clearer fan speeds and compact TV remotes**

- Keep Off, 33%, 66%, and 100% on one row in regular guest fan cards, including on narrow phones.
- Give compact TV remote cards a full row on phones when they share an Area with other cards, so remote buttons remain readable.

## 0.1.179

**Clearer TV remote volume layout**

- Keep Volume down and Volume up together on the guest remote card, with navigation and playback in their own rows. A single approved key fills its row.

## 0.1.178

**Clearer TV remote setup and failures**

- New remote cards require the page owner to choose the matching Home Assistant integration before saving; existing saved profiles remain selected.
- If a remote command fails in owner preview, show whether Home Assistant rejected it and its HTTP status without exposing the upstream response. Guest errors remain generic.
- Apple TV remotes can use their own command profile (`up`, `select`, `menu`, and the other approved keys), matching Home Assistant's Apple TV integration. Apple TV does not offer a mute key in this profile.

## 0.1.177

**TV remote command profiles**

- Page owners can choose Android TV Remote or Sony Bravia TV for each approved remote entity. Guest buttons send the fixed command for that integration; guests still see only individually approved keys.
- Existing pages keep Android TV Remote until their owner selects another profile and saves. Some commands depend on the TV model and integration.

## 0.1.176

**Keep guest control failures readable**

- When a guest control fails, keep its error visible in a dismissible message near the bottom of the screen instead of letting the next live-status refresh replace it.
- Keep guest cards in place during a temporary connection failure, with controls disabled until fresh status returns. Refreshing cards also preserves the guest's scroll position.
- Include TV remote keys when disabling controls during a command or connection recovery. Existing pages, guest links, and approved controls are unchanged.

## 0.1.175

**Clearer Areas and more useful guest media controls**

- When broad Home Assistant Area discovery fails, use the saved page's live Area assignments to populate Area order. The editor no longer presents every selected resource as Unassigned when the guest page has named Areas.
- Refresh updates the Area order list. If assignments remain unavailable, the editor explains why Areas cannot be reordered instead of showing a misleading Unassigned row.
- Guest media cards now show the relevant Play or Pause action, a single Mute or Unmute action when the player reports mute state, and 5% volume step buttons alongside the slider. Page owners can separately allow Previous, Next, and input/source selection when Home Assistant reports those capabilities. Existing page permissions remain unchanged.
- Make the optional compact guest layout denser, group media buttons at a consistent size, and keep the guest page at its current scroll position after an action.
- Let page owners approve individual TV remote commands for Home Assistant `remote` entities: directional navigation, Select, Back, Home, Play/Pause, volume, and Mute. Guests see only approved commands. Existing installations that saved their own entity-domain filter must add `remote` to that filter to discover remote entities.

## 0.1.174

**Choose the order of grouped Areas**

- When guest cards are grouped by Area, move Areas up or down in the page editor. The page saves the new entity order, and guests see the chosen Area order while cards within each Area keep their existing order.
- Existing grouped pages keep their current order until changed. No page migration is needed.

## 0.1.173

**Clear save confirmation for access pages**

- After creating or editing a page, a successful save returns to the Pages list and shows a confirmation at the top. Invalid or failed saves leave the editor open so changes can be corrected.
- Existing pages, guest links, and connections are unchanged.

## 0.1.172

**Denser Home Assistant appearance on phones**

- Keep light action buttons side by side and shorten the default card minimum in the Home Assistant appearance on phones.
- Apply compact card padding, header spacing, and read-only card height in that appearance as well. Existing page settings and connections are unchanged.

## 0.1.171

**Compact guest cards on phones**

- Make the optional compact layout visibly shorter on phones with tighter card spacing and 44-pixel action buttons. Short choice controls, such as fan speeds, fit more options per row when space allows.
- Keep the regular layout and existing page settings unchanged. No migration or connection reset is required.

## 0.1.170

**Guest page options and media controls**

- Add optional grouping of guest controls by Home Assistant Area and an optional compact card layout. Compact cards stay in place when a live control appears and a single compact card stays narrow on desktop. Preview prompts you to save changed page settings first. Existing page layouts remain unchanged unless selected.
- Add an optional Home Assistant-inspired appearance that follows the guest device's light or dark preference. Midnight remains the default theme.
- Add individually approved media player power and Mute/Unmute controls when the device reports support. Existing media title, artist, and source visibility for approved media players is unchanged.
- Clarify that local-only HTTPS is supported for private-network guests, while LayerV is the supported path for remote guests. Show the matching guest footer for the active access mode.
- Preserve existing pages, links, schedules, and settings. No migration or connection reset is required.

**Security review:** Update the signed Chainguard runtime to OpenSSL 4.0.4-r0 after newly high-severity scanner findings on the prior base. This retires 13 bounded OpenSSL CVE assessments whose vendor-fixed packages are now installed. Chainguard reclassified the Windows-only Python `tarfile` advisory CVE-2026-107784 as a false positive for the installed package, so its bounded applicability assessment is also retired. This does not classify Python as patched. Official glibc packages retain fixes for three previously bounded CVEs. The current applicability and standalone reviews expire at **February 26, 2027 00:00 UTC**; both architecture images and all required checks must pass before publication.

## 0.1.169

**Scheduled invitations for local-only HTTPS**

- Enable scheduled guest invitations in local-only HTTPS mode when SMTP and the private-network guest listener are ready. Each occurrence gets its own expiring local guest link and uses the existing delivery, retry, history, and revocation controls.
- Keep schedules visible when switching guest modes. Future local invitations wait for local HTTPS readiness; LayerV cleanup can finish independently after a switch.
- Preserve existing pages, schedules, and settings. No migration or connection reset is required. Local guest links are reachable only from networks allowed by the local HTTPS configuration.

## 0.1.168

**Reliable guest-mode switching**

- Wait for the newly selected guest mode to become healthy before reopening the Home Assistant Ingress page, tolerating the brief 401, 404, or 503 responses that can occur while Supervisor swaps the App upstream.
- Warn before both transitions that the Supervisor `8443/tcp` mapping must be enabled for local-only HTTPS and disabled for LayerV mode; Access Pages cannot change that App setting automatically.
- Keep the manual local HTTPS configuration collapsed until Configure local-only HTTPS is opened.
- Preserve existing pages and settings. Switching modes still revokes guest grants and sessions as documented; no migration or connection reset is required.

## 0.1.167

**Optional local-only HTTPS guest access**

- Keep LayerV as the Recommended default and strongest guest access model; its local guest port remains closed.
- Add optional private-network guest HTTPS with dedicated DuckDNS DNS-01 certificates, source-network restrictions, and separate listener and provisioner identities.
- Preserve invitation sharing and grant behavior; switching access modes revokes guest grants and sessions. Native cold-backup rollback detection denies restored grants.
- Retain the production Chainguard runtime, required backports, and 90-day security review policy. Validate local-only setup, guest access and revocation, App restart, and persisted page state on HAOS 18.4 with Supervisor and Core 2026.11.0. Cold restore, automatic certificate renewal, and a clean repository-origin upgrade remain unperformed.

## 0.1.166

**Refresh the production security runtime**

- Update the pinned official Chainguard runtime to its reviewed, vendor-maintained security build.
- Remove the HTTP backport after verifying the vendor fix on both supported architectures. Retain the IMAP backport and the standalone Alpine backports that remain necessary.
- Reconcile current publisher advisories and retain bounded applicability decisions for the remaining findings. Unfiltered vulnerability reports and existing release gates remain in place.
- Preserve existing settings, guest grants, LayerV access, and AppArmor confinement. No migration or connection reset is required.

**Security review:** The approved applicability and standalone assessments expire at **December 5, 2026 00:00 UTC**. They apply only to the reviewed runtime, application paths, native binaries, and confinement, and must be rechecked if those assumptions change.

## 0.1.165

**Close the popup after sharing a guest link**

- Close the guest creation popup after confirming Finished Sharing, instead of leaving a blank form that can incorrectly warn about unsaved changes.
- Keep the popup open if removing the saved link fails, so you can retry. Cancelling the confirmation also leaves sharing open.
- Guest invitations continue to work after finishing sharing. Existing settings, pages and connections are preserved; no reset or migration is required.

## 0.1.164

**Smaller runtime and stronger security checks**

- Move to a smaller, hardened runtime image with verified sources.
- Fix Python HTTP response parsing and IMAP STARTTLS handling using official upstream patches.
- Strengthen security checks to catch defects that vulnerability scanners can miss.
- Validate both amd64 and arm64 images before publication, including application behavior, permissions, TLS and AppArmor confinement.
- Retain qURL 4.2.0 and existing settings, pages and connections. No connection reset or settings migration is required.

**Validation:** Automated tests passed on both architectures. Installation, upgrade and rollback were tested on Home Assistant Green; email delivery and guest control were also confirmed.

**Security review:** Some dependency vulnerabilities remain unpatched. Their affected components are absent or assessed as unreachable in this application, with supporting evidence retained. These assessments require fresh review by **November 26, 2026 UTC**.

## 0.1.163

- Update the pinned Python 3.15.2 base images and build the guest endpoint with Go 1.27.4, including its security and reliability fixes.
- Require Home Assistant compatibility, real-browser owner/guest journeys, Go race tests, and both native architecture image checks before merging. Enforce AppArmor checks on AMD64 and retain test coverage reports.
- Remove duplicate Python test execution while preserving the 544 distinct tests. Validate release images before publication and keep publication credentials out of pull-request jobs.
- Document the Python image security reassessment without relaxing vulnerability policy or extending existing review expiry dates. No settings migration or connection reset is required.

## 0.1.162

- Publish the verification defaults and unsaved entity/page edit safeguards described below. Version 0.1.161 did not complete container publication.
- Make packaged release probes wait for admin and preview processes to become ready before asserting authentication behavior, including under ARM64 emulation. Preserve all security assertions and fail on process exit or readiness timeout.

## 0.1.161

- Default verification codes to unchecked for new scheduled guests, matching immediate guests. Preserve saved verification choices when editing schedules.
- Warn before dismissing changed entity selections or leaving a page with unsaved edits. Cancel keeps editing; discarding picker changes restores the selections present when it opened.
- Clarify that Apply selections updates the page draft and Save page persists it. Unchanged, reverted, or successfully saved edits do not warn; failed saves remain protected.
- Prevent editing and navigation during a page save, and clear the unsaved state after a successful save even if refreshing the page list fails.

## 0.1.160

- Show scheduled invitation start and end dates, local times, timezone, and UTC offsets prominently above the email's invitation button, including overnight windows. Keep the original access window when delivery is late.
- Explain early opening and expiry of already-open sessions within the email body, with matching plain text.
- Remove the embedded email logo attachment that could appear as a large downloading placeholder in mail apps; retain text branding.

## 0.1.159

- Separate scheduled invitation delivery from access, using absolute LayerV start/end timestamps and local start enforcement. Add delivery choices and an email/access preview; migrate existing schedules to their original send-at-start behavior.
- Cancel outstanding future links on edit, pause, or delete while preserving active access by default. Keep canceled/replaced occurrences in guest history and wait for confirmed retirement before same-date replacements.
- Preserve the configured invitation lifetime horizon and the 24-hour advance default. Anonymous/no-sign-up lifetime limits are not applied to registered accounts; API rejections fail closed without changing access times.
- Show delivery and access status separately and retain durable retry/restore protections. SMTP retries use the same link and Message-ID.
- Highlight when a selected email time has already passed and queue delivery immediately after saving while preserving the original access window.
- Update the pinned qURL CLI to 4.2.0 and supply a generic public resource name required by the deployed API, with exact checksums, refreshed licenses, and packaged compatibility/security checks.

## 0.1.158

- Show Delete schedule beside Edit and Pause/Resume for each schedule, including when a guest has multiple schedules, instead of hiding it under More.
- Identify the selected schedule in the confirmation and explain that other schedules and retained history are unaffected, while already-issued invitations keep their original end time. Cancel is the default confirmation action.

## 0.1.157

- Make guest form errors prominent with red messages, outlined fields or groups, accessible descriptions, and focus on the entry needing attention. Explain incomplete alert destinations/activities before submitting.
- Warn before closing an immediate guest or scheduled guest add/edit dialog only when its current values differ from the opened or successfully saved values. Close buttons, Escape, and backdrop clicks offer Cancel or Discard changes; reverting edits closes silently.
- Keep failed saves and schedule previews unsaved. A successful save clears the warning, including when a later list refresh fails. Prevent dismissal or edits while a save is in flight.
- Keep confirmation dialogs compact and document the distinction between previewing and saving.

## 0.1.156

- Move revoked scheduled guests out of Scheduled guests into Recently ended guests, clearly labeled Revoked, with expandable retained history and no redundant Revoke guest button.
- Keep Pause distinct from Revoke. Explicitly resuming a revoked schedule returns the guest to Scheduled guests; refreshes, restarts, and Pause all preserve revocation.
- Remove revoked schedule/contact records after 30 days once occurrence retention and cleanup handoff finish. Intentionally paused guests remain available.
- Earlier versions recorded guest revocation as Paused. After updating, click Revoke guest once more on those cards to move them to Recently ended guests; existing pauses are preserved.

## 0.1.155

- Make scheduled guest cards compact like regular guest cards, with details collapsed when opening the Guests view.
- Keep View details and Revoke guest visible on each scheduled guest card. Move recurrence and delivery detail inside the expanded view.
- Revoke guest ends all current access and pauses all future schedules for that guest on the Access Page, including outstanding invitations from deleted schedules. Other guests and retained history are unaffected; remote cleanup retries durably.
- Document guest-wide revocation and update the compact layout for desktop, mobile, and keyboard use.

## 0.1.154

- Group scheduled access into collapsible guest cards with upcoming windows, delivery status, and visible failure indicators.
- Combine each scheduled guest's invitation and activity history across occurrences, with filters and pagination. Keep each invitation's access and expiration independent.
- Allow new schedules to use an existing guest on the same Access Page; duplicates retain the guest identity. Never merge guests by matching email or name.
- Purge activity after 30 days in the background, retain invitation records for 30 days after their window, and remove deleted schedule/contact details after retention and cleanup handoff finish.
- Preserve first-login notification behavior after old activity expires. Migrate existing schedules to separate identities without guessing associations for old ended invitations.
- Document scheduling, guest timelines, retention, and upgrade behavior in both READMEs and the operating guide.

## 0.1.153

- Offer Access now or Scheduled access from Add guest, with an SMTP setup explanation when scheduling is unavailable.

- Fix oversized scheduling checkboxes and align each toggle with its label.
- Open date calendars from the full date field, including embedded views, and improve native picker contrast.
- Default new schedules to the owner browser's local timezone and provide a timezone selector. Preserve saved timezones when editing or duplicating schedules.

## 0.1.152

- Add SMTP-only scheduled guest invitations with one-time dates, weekday recurrence, explicit timezones, overnight windows, upcoming previews, and guest activity settings.
- Create a fresh grant per occurrence, preserve the original end for open sessions, and retry email using the same invitation. Show delivery outcomes and bounded retries without secrets.
- Persist scheduling and recovery across restarts; block restored schedules and revoke their restored grants before guest services start. Home Assistant cold backups exclude the scheduling authorization marker.
- Pause future invitations when all guests are revoked, the page is deleted, or the LayerV connection is reset. Add explicit pause-and-revoke controls.

## 0.1.151

- Increase the default maximum qURL lifetime from 3 days to 30 days across
  App configuration, runtime services, and the owner interface.
- Preserve explicitly configured limits and existing guest grants. Existing
  installations configured for 3 days can set `qurl_max_lifetime_days` to 30
  and restart the App. LayerV account limits still apply.

## 0.1.150

- Support Home Assistant Core 2026.10.4 and 2026.11.0, with 2026.10.4 as
  the minimum supported version. Test both pinned official Core images in CI.
- Use Home Assistant entity and device naming metadata with friendly-name and
  entity-ID fallbacks. Preserve existing page names, custom labels, and grants.
- Add explicitly authorized tilt-only cover controls and validate each entity's
  current capabilities before dispatching actions. Never grant new controls
  automatically.
- Show missing entities and unsupported saved actions for deliberate owner
  repair. Fail closed when area-filtered discovery lacks complete metadata,
  including child-device inheritance and explicit area overrides.
- Real-Core checks use synthetic devices. Live Supervisor ingress, HAOS
  upgrade/restore, physical Matter/Tuya devices, and external LayerV guest-link
  acceptance remain unverified for this release. No connection reset is required.

## 0.1.149

- Fix "Setup required: Unsafe HA guest session directory" after restoring a
  Home Assistant backup with changed ownership or permissions. Repair the
  guest-session directory, database, and SQLite sidecars before startup while
  preserving their contents and rejecting symbolic links and special files.
- Apply Debian's APT 3.0.4 security update for CVE-2026-109518 and revalidate
  the existing bounded security assessments for the startup repair.
- Preserve saved pages, credentials, guest grants, and connection state.
  No connection reset is required. Live Home Assistant restore acceptance
  remains manual.

## 0.1.148

- Fix a shutdown race that could leave the qURL child running when the broker
  received SIGTERM during process creation. Verify child termination, warm
  restart, and failure recovery on both supported architectures.
- Include the reviewed Go 1.27.3 builder and stable Python 3.15.2 standalone
  image digest updates, plus the artifact-upload action update.
- Preserve configuration, credentials, guest grants, and connection state.
  No connection reset is required. Live Home Assistant acceptance remains manual.

## 0.1.147

- Prepare the next beta with one complete vulnerability report and one policy
  decision per architecture, including bounded, reproducible reachability evidence.
- Build, scan and test the final versioned images before publishing those same
  artifacts with their SBOMs, provenance and signatures.
- Consolidate packaging checks and retain guest isolation, AppArmor, invitations,
  sessions and recovery behavior. Existing data and connection state are preserved.

## 0.1.146

- Update the pinned Home Assistant runtime to Python 3.15.2 on Debian Trixie,
  including patched SQLite and OpenSSL libraries.
- Remove the standalone mount utility and retain enforced AppArmor confinement.
- Retain complete vulnerability reports for both architectures and require
  review of new or changed HIGH/CRITICAL findings, available fixes, and residual
  findings whose 30-day review window expires.
- Update the pinned Python setup action used by CI to 7.1.0.
- Preserve configuration, credentials, guest grants, and persistent data.
  Back up the App before updating; no connection reset is required.

## 0.1.145

- Fix "Setup required: Unsafe Connector socket" when starting after a previous
  run. Accept the Connector's normal service group while retaining owner-only
  socket permissions and ownership checks.
- Preserve saved pages, settings, and connection state. No connection reset is
  required.

## 0.1.144

- Rebuild the guest endpoint with Go 1.27.3 to fix the certificate-verification vulnerability CVE-2026-111943.

- Upgrade to the official qURL 3.6.0 Connector after LayerV corrected its production privacy API contract.
- Remove the temporary public-resource compatibility patch and restore upstream privacy confirmation for new resources.
- Retain externally supervised, sealed connector state and explicit public transport for Access Pages guest authorization. No connection reset is required.

## 0.1.143

- Explain when guest access is still connecting after an update or restart,
  and ask users to wait a few seconds before trying to create the link again.

## 0.1.142

- Limit new guest sessions to 12 attempts per minute per valid invitation.
  Existing sessions and normal polling continue during this limit; invalid
  credentials cannot consume another guest's session-creation allowance.
- Reduce database work on guest authentication reads and prevent caching of
  internal guest responses and errors as well as public responses.
- Preserve LayerV admission, single-use invitation behavior, email verification,
  and the existing guest opening flow. No connection reset is required.

## 0.1.141

- Add a Theme dropdown in App Configuration for the admin interface, previews,
  and all guest pages. Save and restart the App to apply the selected theme.
- Keep the original appearance as Midnight, the default for existing installs.
  Add Aurora (teal), Ember (copper), Amethyst (violet), and Daylight (light).
- Document the available themes and standalone ACCESS_PAGES_THEME setting.

## 0.1.140

- Fix new-page and new-guest publication against LayerV deployments that reject the Connector's newer resource privacy field.
- Include a scoped compatibility build of qURL 3.5.0 with unchanged security dependencies. Confirm resource identity and reject known restricted resources before serving.
- Preserve existing guest protections, connection state, and resource identities. No connection reset is required to install this update.

## 0.1.139

- List the required LayerV API-key permission checkboxes in Getting started.
- Explain Connector exit 8 with known enrollment, recovery, resource-request,
  or API validation details instead of the generic operation-failed message.
- Record safe Connector failure messages in the Home Assistant App log,
  including recognized invalid field names and numeric support codes when
  available. Keep credentials, field values, and raw Connector output private.
- This improves troubleshooting; it does not automatically reset the
  connection or resolve an upstream publish rejection.

## 0.1.138

- Upgrade qURL to 3.5.0 with LayerV Connector 0.14.2, Go 1.26.9, and
  golang.org/x/net 0.60.0, and build the guest endpoint with Go 1.27.2.
  These updates fix CVE-2026-78667, CVE-2026-78669, and CVE-2026-97031.
- Preserve resource visibility, external supervision, and sealed Agent
  identity across the qURL upgrade; require the updated daemon version.
- Refresh both architecture SBOMs and bundled third-party licenses.

## 0.1.137

- Preserve a cleared Included domains field when saving Home Assistant's
  configuration form, so the default domains do not return. Keep the option
  key present with an empty string to allow all domains.

## 0.1.136

- Allow all domains when `include_domains` is empty, while retaining other
  configured filters and exclusions.
- Default new installations and missing domain settings to
  `light,switch,fan,media_player,climate,vacuum,sensor`.

## 0.1.135

- Update project copyright and ownership attribution to Access Pages LLC.
- Include the previously merged Python base-image refresh and Debian Perl
  security fix from PR #42. No application functionality changes.

## 0.1.134

- Show Require guest verification whenever SMTP is configured, independently
  of the Email guest invitation checkbox.
- Refresh the page's guest count immediately after adding a guest.
- Install Debian's patched PCRE2 runtime package to address CVE-2026-103111.

## 0.1.133

- Match the enforced AppArmor executable allowlist to the Python 3.14 runtime
  so the App can start under Home Assistant's protection.
- Detect future Python runtime and AppArmor mismatches in existing CI tests.
- Use cold Home Assistant App backups to keep SQLite and Connector state
  consistent. The App stops briefly during a backup and restarts afterward.
- Update the runtime images to Python 3.14 and Go 1.27.1 and clarify
  coordinated qURL upgrade review guidance.

## 0.1.132

- Enable only the Light category by default, including when a saved
  `include_domains` setting is empty. Owners must explicitly enable other
  categories before selecting their entities for guest pages.
- Apply the configured policy to direct and brokered entity discovery and
  page saves. Area, entity, and device-class filters narrow the enabled
  domains; they cannot enable another category. Exclusions still take priority.
- Preserve existing saved pages and guest access. Before saving an existing
  page again, enable its non-light domains or remove those controls.
- Clarify independent development, LayerV's connectivity role, owner
  responsibility for physical controls and qURL sharing, and Guest page
  examples. Entity categories are configuration aids, not safety classifications.
- Remove unused guest ingress and verification paths and obsolete per-page
  Connector registry metadata. Correct current qURL/Connector documentation
  and describe callback and revocation boundaries.

## 0.1.131

- Upgrade the supported qURL CLI to 3.0.0 with embedded LayerV Connector
  0.14.1 and verified AMD64/ARM64 archives, licenses, and release SBOMs.
- Preserve account onboarding, one-time Agent enrollment, sealed credentials,
  external supervision, and one daemon with isolated per-share sessions.
- Require the exact daemon version, session mode, and supervised process ID;
  bound ownership-lock startup waits and finish daemon shutdown within the
  App runner's stop budget, including cancellation during startup.
- Assert that the final image contains a usable system CA trust store for
  tunnel TLS verification. Keep the enforced AppArmor allowlist unchanged.
- Preserve saved Access Pages, Home Assistant settings, administrator
  configuration, and Connector identity. No guest-link migration is introduced.

## 0.1.130

- Add Finished Sharing with an explicit Remove Saved Link confirmation. Remove
  Access Pages' saved invitation copy while keeping guest access, sessions,
  expiration, verification, and revocation working normally.
- Keep links available for copying, sharing, QR codes, and email until the owner
  confirms. Afterwards, show that the link is no longer stored and prevent stale
  page edits from restoring it. Existing backups and distributed copies remain.
- Correct the Email verification required label and describe unconfirmed Home
  Assistant action results without falsely reporting that the action was rejected.
- Describe proximity as device-reported and clarify the LayerV broker/qURL
  runtime's current shared identity and trust boundary.

## 0.1.129

- Keep paired guest actions such as Turn on and Turn off side-by-side on narrow
  mobile screens, including reduced effective widths with Display Zoom.
- Preserve equal-width buttons, readable wrapping labels, existing touch-target
  sizes, and the current tablet, desktop, and other control layouts.

## 0.1.128

- Owner-test prerelease for live acceptance; not approved for external beta.
- Retire page grants durably before deletion and persist policy publication
  intent before changes, allowing interrupted operations to recover safely.
- Require fresh authorized state before completing a guest action in the UI.
  Suppress obsolete responses and gate stale controls after reconnect,
  background return and browser restoration. Never replay a device action.
- Normalize interrupted Home Assistant requests while preserving uncertain
  action outcomes and the existing receipt-aged action deadline.
- Keep invitation validation and errors visible inside the dialog. Distinguish
  local revocation, queued cleanup and unconfirmed remote revocation.
- Include UTC timestamps in new `ap_diag` records and preserve Gateway startup
  when logging is unavailable. Synchronize native temporary-diagnostic help
  text explaining expiration, consumed selections and the Off/restart re-arm.
- Keep healthy logging quiet and diagnostic capture bounded. The historical
  timeout is not claimed resolved; target-device live acceptance remains pending.
- Publish new versioned images without moving existing `latest` tags for this
  prerelease. Existing release tags and images remain available unchanged.

## 0.1.127

- Owner-only HA-Nova acceptance prerelease; not approved for external beta.
  Preserve 0.1.126 as the reference for the live diagnostic-policy finding.
- Prefer one final Gateway timing summary per completed request in temporary
  diagnostic mode. Retain successful pre-RPC and pre-HA observations only for a
  consistent one-in-16 request sample, reserving capacity for abnormal evidence.
- Keep immediate failure, disconnect, deadline and uncertainty evidence. Normal
  healthy polling remains silent; timing, action freshness, expiration, restart
  protection and network behavior are unchanged.
- Accepted diagnostic limitation: an unsampled request that hangs indefinitely
  without a detected failure may leave no useful early-boundary evidence.
- Separate inherited issue: stderr already full before startup can block the
  Gateway's synchronous startup message. This release does not fix that issue
  or establish the cause of the historical timeout.
- External-beta promotion and the stable development baseline decision await
  the owner's live acceptance results and a separate assessment.

## 0.1.126

- Keep healthy guest polling silent. Replace buffered event histories and helper
  tracing with compact correlated boundary timings and throttled abnormal
  summaries through Home Assistant App logs. No diagnostic files or extra
  network requests are created.
- Add one-shot diagnostic logging for 30 minutes, one hour, or four hours through
  App configuration. It expires automatically and does not reactivate on restart.
- Keep eight-second action freshness independent of logging, retain disconnect
  and verification recovery fixes, and preserve a received request ID if browser
  response-body processing subsequently fails. Unconfirmed actions are never
  replayed.
- The historical timeout remains unresolved; another occurrence may require a
  temporary diagnostic capture and reproduction.

## 0.1.125

- Skip empty redirect-body writes and end response handling when a peer
  disconnects, preserving the session cookie and 303 redirect headers.
- Resume status polling when email verification succeeds but the following
  state read fails. Keep verification independent for each device.
- Add bounded, privacy-safe request-stage diagnostics across the Guest Gateway,
  guest service, broker, and HA client, separating broker wait from HA latency.
  Summarize ordinary successful state polls once; retain detailed slow/error
  evidence. Keep saved identifiers opaque and include the diagnostic dependency
  in both supported images.
- Reject queued guest actions after a non-renewable eight-second lifetime from
  Gateway receipt, with another check immediately before HA dispatch. Preserve
  all session, verification, policy, revocation, and authorization-expiry checks.
  Already-dispatched actions cannot be recalled and are never replayed.
- The historical 0.1.124 first-use timeout remains unexplained. These changes do
  not establish or fix its cause, and do not change LayerV behavior.

## 0.1.124

- Allow reusable guest invitations to open on multiple devices with independent
  sessions, including links already opened before upgrading. Preserve single-use
  consumption, grant expiry, revocation, and separate email verification on each
  device.
- Allow a valid reusable invitation to replace a stale browser session cookie.
- Replace the obsolete ten-minute Connector warm-up message with a simple page
  save confirmation.
- Clarify that page endpoints and the shared Connector stay running, and document
  the resource allocation tradeoff between guest and page isolation when minting
  invitations.

## 0.1.123

- Remove experimental hidden-page maintenance polling after testing showed
  it did not prevent the upstream connection-loss condition. State and camera
  refresh pause while hidden and resume when the guest page becomes visible.

## 0.1.122

- Open the current setup document automatically after an explicit LayerV
  connection reset is confirmed by the onboarding service.
- Refresh guest state every 60 seconds while hidden, then immediately when
  visible again; retain three-second visible polling and pause hidden cameras.

## 0.1.121

- Let an explicit LayerV connection reset authorize one fresh Agent bootstrap
  after old bindings are retired, including when the same management key is
  entered again. Preserve the single-bootstrap guard if established Agent
  state is lost without a reset.
- Defer old resource cleanup until the new Agent is enrolled, then retire old
  resources through the retained management credential without using the new
  Agent's cleared native route state.

## 0.1.120

- Reject service-controlled symlinks and unusual objects during privileged
  startup permission repair using descriptor-relative, no-follow operations.
- Include pinned qURL, Connector, Go, and embedded dependency license and
  notice texts in the App image and source distribution.
- Retire old resource bindings before an explicit LayerV identity reset;
  preserve cleanup intent and allocate fresh resources on later enrollment.
- Keep Admin and Ingress available for explicit reset when established Agent
  state needs recovery, while denying publication and guest access.
- Make per-page revoke-all crash safe with a durable local revocation marker
  and persistent upstream cleanup queue.

## 0.1.119

- Use qURL 2.6.0 with embedded Connector 0.14.0. Enroll one Agent on the first
  required publication using a one-shot token minted by the retained
  installation management key; reuse sealed Agent state and fail closed if
  established identity is lost or rejected.
- Route guest traffic through page-bound Go endpoints, isolated Guest Service,
  and the restricted HA Broker. Preserve the separate Ingress Admin authority,
  individual sessions, verification, policy enforcement, activity, alerts,
  Preview, and local-first revocation.
- Keep `resource_isolation: guest` as the default with one resource per guest;
  retain optional `page` mode with one shared resource per Access Page and
  independent guest qURLs and grants.
- Complete HA Green acceptance for the ARM64 candidate. Exercise temporary
  LayerV cleanup failure and durable reconciliation through deterministic
  local fault injection, without inducing a live LayerV outage on Green.

## 0.1.114

- Restore camera snapshots fetched through bounded AJAX by allowing browser-local
  blob URLs in the image Content Security Policy. Guest/page/camera authorization,
  refresh limits, revocation, and script/connect restrictions remain enforced.
- Verify the regression in Chrome with the actual response policy: the image
  was blocked before the fix and rendered afterward without CSP violations.

## 0.1.113

- Revoke Gateway authorization immediately and durably defer native LayerV
  cleanup for a 15-second minimum status-update window. Preserve guest/resource
  isolation and retry upstream failures without restoring local access. The
  window allows notification but does not require browser acknowledgement.
- Check stale guest status immediately when returning to a page or reconnecting,
  while retaining coalesced requests and background admission redirect protection.
- Correct shared Connector dashboard labeling: modern page endpoints no longer
  appear as dormant legacy Connectors. This is not a native route health probe.
- Reduce the inline email logo to 24 pixels. Choose invitation email delivery
  first, then optional verification; turning email off clears verification.

## 0.1.112

- Restore first-login activity alerts for scoped guest sessions and correct
  page attribution for action alerts. Successful authorized login is recorded
  once; previews, denied requests and repeated status polls do not trigger it.
- Add Email guest invitation independently of Require guest verification when
  SMTP is configured. Verify email/SMTP before allocation and report delivery
  failure while preserving the created link. Delivery-only recipients are not
  stored for verification.
- Style invitations with an inline Access Pages logo and button, hide long URLs
  in HTML, retain plain-text fallback links, and make code instructions conditional
  on verification. Explain sender and administrator email fields in the UI.

## 0.1.111

- Keep AJAX updates on the existing guest session. Background status, camera,
  verification and action requests explicitly use same-origin credentials and
  reject redirects, preventing silent navigation into upstream admission flows.
- Coalesce status requests, pause updates while hidden/offline, and back off
  reconnect polling from six seconds up to sixty seconds after failures.
  Camera requests now share the ten-second deadline and redirect protection.
- Preserve authorization on every request, resource isolation, entity/action
  restrictions, immediate local revocation and resource-only guest retirement.
- Test session reuse, concurrent guests, revocation, redirect rejection and
  browser reconnects. The production lockout's upstream trigger remains unproven.

## 0.1.110

- In per-guest isolation, revoke the Gateway grant locally and delete only the
  guest resource upstream. Resource deletion covers its single qURL; remove
  the redundant individual qURL DELETE, including on durable cleanup retries.
- Preserve per-page isolation: revoke only the guest's qURL, keeping the shared
  resource and other guests. Existing invitations retain their recorded mode.
- This simplifies revocation for testing the reported cross-host lockout; its
  effect on that upstream interruption has not yet been verified.

## 0.1.109

- Bound guest requests, including response bodies, to ten seconds. Clear stale
  controls and camera frames on connection failure and recover through status
  polling. Never automatically repeat a timed-out Home Assistant command.
- Preserve automatic removal of controls when polling confirms revoked or
  expired access; prevent a pending response from restoring revoked controls.
- Document browser behavior separately from LayerV revocation propagation.
  The reported pause affecting separate HA installations remains under
  investigation; this release does not claim to resolve its cause.

## 0.1.108

- Persist exponential backoff for failed abandoned-allocation recovery instead
  of retrying native publication at every five-second reconciliation tick.
- A rate-limited recovery pauses the whole orphan-publication scan, including
  other allocations, across broker restarts. Cleanup ownership remains intact.
- Correct Connector exit 9 to a rate-limit rejection, separate from plan quotas,
  with an HTTP 429 upstream status and a conservative local 60-second minimum
  retry recommendation. Retain 0.1.107 invitation deadline fixes.

## 0.1.107

- Give invitation creation up to six minutes at the private broker and six
  minutes thirty seconds at ingress, allowing cold Connector enrollment and
  publication to finish and return their result. Other request deadlines stay
  unchanged. Show initial-setup wait guidance in the UI.
- Preserve LayerV creation-rate-limit Retry-After instructions and distinguish
  HTTP 429 from a typed HTTP 403 plan-quota rejection. Do not retry minting
  automatically or return upstream private error details.
- Handle a disconnected broker caller without a BrokenPipe traceback; log
  only the safe error/status and retain existing durable reconciliation.

## 0.1.106

- Allow the native Connector to open the filesystem root directory read-only
  for its secure state-directory walk. Fix the reported login failure:
  `open pinned walk anchor /: open /: permission denied`.
- Keep file access under the existing explicit allowlist. The new `/ r,` rule
  permits the root directory itself; it does not grant access to its files
  or descendants. AppArmor remains enforced.

## 0.1.105

- Include a bounded, redacted Connector login error for otherwise unclassified
  exit-1 enrollment failures. Preserve the failure stage and exit code.
- Do not include successful identity output, verbose diagnostics, account keys,
  invitation URLs, email addresses, or long opaque credential values.
- This diagnostic update does not claim to resolve the reported installation
  failure; the underlying Connector explanation is required to identify it.

## 0.1.104

- Restore native One-time use for current Connector invitations after production
  first-admission/replay verification. Keep the 24-hour single-use grant limit.
- Restore the existing Gateway email-code verification control when SMTP and
  scoped invitations are available; remove the obsolete target_path warning.
- Preserve safe broker and Connector failure diagnostics instead of masking
  every minting failure as a generic broker rejection. Never expose raw stderr.
- Document Gateway verification versus upstream identity authentication and
  keep the separate Nova NHP plugin implementation out of this project.

## 0.1.103

- Keep resource cleanup pending when CLI 2.5.4 confirms remote deletion but
  warns that native binding retirement or daemon reload failed. Durable retries
  now require local convergence as well as the upstream deletion response.
- Carry forward the 0.1.102 migration's completed production and packaged
  acceptance checks; document the separate image scan's remaining findings.

## 0.1.102

- Use the pinned LayerV CLI 2.5.4 shared Connector for new invitations, with
  supported per-resource sessions and serving readiness checks.
- Default to one resource and one qURL per guest grant. Optional
  `resource_isolation: page` shares a resource and preserves other guests on
  individual qURL revocation, with documented limits for existing connections.
- Deliver a one-time Gateway bootstrap and establish independent, scoped guest
  sessions. Preserve required email verification and three-day guest grants,
  with renewable LayerV admission capped at 24 hours per session.
- Revoke locally before deleting the qURL and, in per-guest mode, its resource.
  Persist and retry cleanup, expired grants, interrupted allocations, and
  policy publication across restarts.
- Preserve existing legacy links and identifiers. Replace legacy invitations
  to adopt the new flow; review the migration and rollback documentation.

## 0.1.101

- Restore the original Access Pages logo proportions in the administrator and
  guest headers: the A-doorway mark is approximately 1.78 times the wordmark
  height while the overall lockup width remains stable.

## 0.1.100

- Match the Access Pages mark and wordmark heights across administrator and
  guest-page layouts, including narrow mobile screens.
- Replace remaining customer-facing Guest Access labels with Access Pages in
  link sharing, invitation emails, verification guidance, and expired-page
  errors.

## 0.1.99

- Rename the customer-facing product to **Access Pages for Home Assistant**
  while preserving the App slug, container image, and LayerV-specific technical
  identifiers.
- Replace the active Home Assistant, administrator, and guest-page artwork with
  the transparent Access Pages A-doorway logo package.

## 0.1.98

- Enlarge the outlined App-page lockup and make the interior of its mark
  transparent while preserving the white guest figure.

## 0.1.97

- Replace the App details-page banner with a transparent, high-contrast Guest
  Access lockup outlined for legibility on both light and dark themes.

## 0.1.96

- Give the Home Assistant App details page a padded black logo banner that
  remains consistent across light and dark themes.
- Use a transparent monochrome gray mark in the Apps listing to match Home
  Assistant's navigation icon treatment on light backgrounds.

## 0.1.95

- Fix guest and preview pages remaining on the loading screen after adding
  per-camera refresh scheduling.

## 0.1.94

- Add gateway-enforced, per-camera still-image refresh intervals, including
  manual-only refresh, without storing images or exposing video or audio.

## 0.1.93

- Replace the multi-line Home Assistant App-page artwork with a wide,
  transparent **Guest Access** lockup that makes full use of Home Assistant's
  fixed 40 px logo height.

## 0.1.92

- Keep the expanded brand treatment on the administrator Gateway while
  simplifying individual guest-page headers to only the mark and **Guest
  Access**.
- Reduce the guest-page mark to match the height of the Guest Access wordmark
  and reclaim vertical space for controls.

## 0.1.91

- Add **For Home Assistant** and **Share access. Not your system.** beneath the
  integrated Guest Access header on administrator and guest pages.
- Use the larger primary Guest Access lockup on the Home Assistant App page.
- Retain the **Guest Access** sidebar title and `mdi:shield-account` icon. If an
  existing sidebar shortcut still shows the former title or icon, switch
  **Show in sidebar** off and back on after updating to refresh its registration.

## 0.1.90

- Integrate the transparent Guest Access mark and wordmark directly into the
  administrator and guest page layouts instead of displaying a rectangular
  logo export.
- Move the smaller **Powered by LayerV** attribution to the bottom of both
  pages and remove duplicate Guest Access labeling from the administrator
  header.
- Use the `mdi:shield-account` menu icon and shorten the App title to
  **Guest Access** so Home Assistant can keep it on one line.
- Enlarge the App-page logo.

## 0.1.89

- Rename the customer-facing product to **Guest Access for Home Assistant**
  while retaining LayerV for the underlying connection and qURL terminology.
- Add the new Guest Access app icon, store logo, administrative lockup, and
  guest-page branding with the original LayerV wordmark as a small attribution.
- Use **Guest Access** for the Home Assistant sidebar, email defaults,
  invitations, alerts, and other user-facing labels.
- Allow the page-bound guest endpoint to serve the new branding assets.

## 0.1.88

- Build the lightweight page endpoint with Go 1.26.8 security fixes.
- Cross-compile the endpoint on the native CI runner architecture instead of
  running the compiler through arm64 emulation.

## 0.1.87

- Replace each active page's full Python guest gateway with a small compiled
  page-bound endpoint while retaining a separate process, Linux identity,
  listener, and capability for every externally reachable page.
- Revalidate the endpoint capability against its assigned page inside the
  trusted gateway on every request, and allow the endpoint to forward only
  guest access routes and required guest assets.
- Keep alert recipients, page policy, guest records, and Home Assistant
  authority exclusively in trusted processes; remove legacy per-page data
  copies during upgrade.
- Reduce measured idle endpoint memory to about 4.3 MB per active page on the
  development host.

## 0.1.86

- Start isolated guest endpoint processes only for pages with an unexpired
  guest grant, and remove their page capability and runtime copy when idle.
- Preserve one-process/one-UID isolation for every externally reachable page
  while avoiding roughly one full Python process per unused page.

## 0.1.85

- Fix the mobile-recipient layout in **Configure email & alerts**.
- Add per-recipient mobile notification tests after a destination is saved.
- Show immediate progress and confirmation on the Save button.

## 0.1.84

- Add a global mobile alert recipient allowlist under **Configure email &
  alerts**, so guest setup shows only administrator-approved destinations.
- Discover both `notify.mobile_app_*` actions and modern mobile notify entities;
  enforce the global allowlist again inside the trusted delivery broker.

## 0.1.83

- Fix page-bound guest endpoints so they bind their assigned `127.77.x.x`
  listener instead of entering the retired shared-route listener loop.

## 0.1.82

- Keep each page Connector running while it has any unexpired guest grant,
  including a guest awaiting first-login email verification.

## 0.1.81

- Allow the root supervisor to atomically persist the page-capability registry
  under the enforced Home Assistant AppArmor profile.

## 0.1.80

- Fix startup on Home Assistant by publishing the AppArmor permissions required
  for the page-bound guest endpoint and Home Assistant broker runtime stores.

## 0.1.79

- Add per-guest activity alerts through registered Home Assistant Companion
  App notification targets and a configured administrator email address.
- Let administrators choose alerts for first login, successful entity actions,
  and failed or blocked actions; show alert readiness in Gateway health.
- Replace the shared guest gateway with separately credentialed, page-bound
  endpoint processes; the Home Assistant broker now derives page authority
  from each endpoint's capability and rejects cross-page requests.

## 0.1.78

- Retry migration cleanup when LayerV briefly reports that the retired shared
  Connector resource is still active after an App upgrade.

## 0.1.77

- Show active, dormant, and total page Connector counts in Gateway health.

## 0.1.76

- Include a sanitized HTTP status and error category when automatic cleanup
  of an expired LayerV qURL fails, without logging response bodies or secrets.

## 0.1.75

- Migrate the Connector's separate `local_ip` field to its page-specific
  loopback listener so upgraded Connectors no longer dial the retired shared
  `127.0.0.1:8080` endpoint.

## 0.1.74

- Give every page Connector a unique loopback destination so the Connector
  itself selects the only capability page reachable through its qURL.
- Present one guest qURL instead of separate activation and gateway links;
  keep activity page-attributed until LayerV releases `target_path` support.
- Warm Connectors when pages are created, suspend them after ten guest-free
  minutes, and quickly resume persisted Connectors when a new guest is added.

## 0.1.73

- Preserve protected pages when an expired or insufficient LayerV API key
  blocks the shared-to-per-page Connector migration.
- Revoke legacy guest grants locally before remote cleanup, then return to
  secure onboarding to request a replacement key and retry the migration.

## 0.1.72

- Give every protected page its own LayerV Connector resource and persistent
  audit stream, while retiring the former shared Connector during migration.
- Run page Connectors under stable, unique Linux identities so they cannot
  read sibling Connector state or logs after bootstrap.
- Prepare guest-specific `target_path` tokens behind a disabled release gate
  for LayerV's upcoming Connector support.
- Keep guest invitations usable with per-page activation links and preserve
  capability-bound gateway tokens and revocation behavior.

## 0.1.71

- Replace browser-native confirmation prompts with an in-page confirmation
  dialog so revoke and delete operations work reliably inside Home Assistant
  Ingress.

## 0.1.70

- Separate browser HTTP transport from admin and guest rendering with native
  ES modules and no new runtime dependencies or build step.
- Preserve distinct Home Assistant broker credentials while allowing the
  administrator Preview flow to read state and execute saved actions.
- Add the independent admin-broker credential to disposable demo setup.

## 0.1.69

- Prepare mounted connector storage before dropping privileges so fresh HAOS
  installations can complete LayerV registration.
- Report bounded registration stage, exit-code, and failure categories without
  exposing connector output or credentials, and resume completed route writes.
- Return a controlled retry page while Ingress changes onboarding upstreams.

## 0.1.68

- Bound expired rate-limit buckets so attacker-controlled identifiers do not
  accumulate indefinitely in a long-running Gateway process.
- Release per-page action locks after all active and waiting operations finish
  while preserving action and revocation serialization.
- Consolidate historical feature notes and remove obsolete branding-generation
  infrastructure without changing Gateway behavior or App branding.

## 0.1.67

- Display read-only sensor values in compact, responsive cards instead of
  reserving full control panels for entities with no available actions.
- Keep cameras and actionable entities full-width while removing redundant
  read-only labels from compact sensor cards.

## 0.1.66

- Accept Home Assistant's legacy `image/jpg` camera response type so its JPEG
  demo cameras display alongside PNG, standard JPEG, and WebP cameras.

## 0.1.65

- Add polished, self-contained HTML invitation and verification emails with
  prominent action buttons and one-time-code presentation.
- Retain plain-text alternatives for compatibility while loading no remote
  images, fonts, scripts, or tracking resources.

## 0.1.64

- Allow camera entities to be shared as authenticated, read-only still images.
- Refresh camera stills every 30 seconds without saving them to gateway storage.
- Enforce saved page policy, image type and size checks, no-store caching, and
  per-guest camera refresh rate limits.

## 0.1.63

- Restore the replacement-code action after its cooldown even when a mobile
  WebView suspends the page while the guest checks email.

## 0.1.62

- Hide the replacement-code action while the initial resend cooldown is active.
- Reveal it after a failed verification or after one minute, with a visible
  countdown instead of an apparently nonresponsive button.

## 0.1.61

- Replace the mobile WebView confirmation popup with a reliable two-tap,
  six-second confirmation before invalidating and replacing a code.
- Automatically verify a complete six-digit code whether it is typed,
  AutoFilled, or pasted, removing the redundant visible Verify button.

## 0.1.60

- Format verification email bodies for clearer mobile one-time-code detection
  and add a permission-aware **Paste code** action.
- Confirm before sending a replacement code and clearly warn that the existing
  code will stop working.
- Scroll to, focus, announce, and briefly highlight newly created guest-link
  results so success details do not appear unnoticed below the visible dialog.

## 0.1.59

- Keep an existing unexpired verification challenge when a guest returns to
  the access page, so reopening the page does not invalidate the emailed code.
- Replace a verification code only when the guest explicitly selects
  **Resend code**, while preserving the resend rate limit.

## 0.1.58

- Send verified guests an invitation email containing the LayerV activation
  qURL and their one-time access link when the guest record is created.
- Show invitation delivery status first and place manual QR, copy, and share
  actions under backup sharing options after successful email delivery.
- Send guest verification codes through a direct authenticated loopback broker
  connection that does not depend on HTTP proxy discovery.

## 0.1.57

- Add locally stored, TLS-only SMTP configuration and a test-email action.
- Add optional per-guest email verification with six-digit, single-use codes,
  ten-minute expiry, resend throttling, and a five-attempt limit.
- Require a short-lived HttpOnly, Secure, SameSite session for every guest API
  after verification and invalidate that session when access is revoked.
- Keep SMTP credentials in the isolated administrator runtime; the public guest
  process can request only an email to the address saved with its active grant.

## 0.1.56

- Prefer the native share sheet on capable iPhone, iPad, Android, and desktop
  browsers instead of displaying unreliable email and SMS WebView links.
- Keep email and SMS compose controls as fallbacks when the browser does not
  provide native sharing; QR and copy controls remain available everywhere.

## 0.1.55

- Open email and Messages through real top-level links so iOS can hand their
  URL schemes out of the Home Assistant Ingress frame.
- Follow Apple's supported SMS URL format and copy the complete two-link
  message for the administrator to paste into Messages.

## 0.1.54

- Serve the locally bundled QR encoder from its nested static directory while
  preserving the existing resolved-path boundary against directory traversal.

## 0.1.53

- Generate activation and guest-access QR codes entirely in the administrator's
  browser without sending either bearer link to an external QR service.
- Open native share, email, and text-message compose screens with both links
  clearly numbered for the guest.
- Keep optional email addresses and mobile numbers ephemeral; the Gateway does
  not save, log, or transmit recipient details.

## 0.1.52

- Preserve proximity and other action-denial messages on the guest page
  instead of incorrectly replacing HTTP 403 responses with the expired or
  revoked-link screen.

## 0.1.51

- Add an optional page-level proximity safety check that keeps live status
  visible remotely while requiring guests to be near Home before actions.
- Explain location use before the browser permission prompt and reuse a recent
  successful reading for up to five minutes.
- Validate location freshness and accuracy in the Gateway, and calculate the
  distance inside the HA policy broker without exposing Home's coordinates to
  the guest browser or public Gateway process.

## 0.1.50

- Remove the ineffective optional public port mapping; the qURL Connector
  reaches the guest Gateway through container loopback and Home Assistant
  Ingress remains the administrator entry point.
- Persist Connector audit logs in a Connector-owned directory under App data
  instead of silently falling back to no logging when `/var/log` is not
  writable.
- Add real-socket regression coverage proving that internal brokers reject
  missing or incorrect credentials before invoking privileged backends.

## 0.1.49

- Run first-time LayerV credential onboarding under a dedicated unprivileged
  identity and pass the credential to the trusted App supervisor through a
  one-time inherited pipe.
- Run initial qURL Connector registration under the dedicated Connector
  identity and reject duplicate onboarding submissions.
- Handle shutdown signals during onboarding so the App stops cleanly without
  waiting for container termination.
- Immediately remove stale entity cards and values when a guest link expires
  or is revoked.
- Keep every qURL lifetime control anchored to its own visible label on touch
  devices and narrow browser layouts.

## 0.1.48

- Allow the root App runner to stop the fixed Ingress child after it has
  dropped to its dedicated unprivileged UID.
- Prevent fresh-install onboarding from failing with `PermissionError` while
  cleaning up its owned processes.

## 0.1.47

- Keep the guest activity database group-readable and group-writable for the
  isolated admin and guest processes.
- Prevent guest-page access from locking the admin process out of activity
  summaries and page management.

## 0.1.46

- Assign cooperating processes their required shared storage group as the
  primary GID instead of relying on supplementary container groups.
- Restore deterministic guest reads of existing page definitions and broker
  reads of authoritative policy.
- Continue restricting page and activity data to the admin and guest process
  identities.

## 0.1.45

- Publish the complete process-isolation AppArmor profile with the public
  Home Assistant App Store metadata.
- Permit creation and use of the isolated policy, activity, admin-runtime,
  and LayerV broker stores during upgrade.
- Permit the root supervisor to assign the fixed child-process identities
  before dropping their privileges.

## 0.1.44

- Permit the root App supervisor to create the explicitly allowlisted
  top-level isolation stores when upgrading an existing Home Assistant
  `/data` volume.
- Include the private LayerV broker store in fresh image initialization.
- Restore the 0.1.42 policy migration without broadening access to arbitrary
  `/data` descendants.

## 0.1.43

- Add `/app` to the packaged Python module path so the isolation supervisor
  can import the Gateway modules regardless of the working directory selected
  by Home Assistant Supervisor.
- Restore App startup after the 0.1.42 process-isolation update.

## 0.1.42

- Split the public guest gateway from the Home Assistant Ingress admin
  gateway.
- Move the Supervisor token and LayerV API key into narrow HA and LayerV
  policy brokers.
- Add a broker-owned authoritative policy store containing no guest grants,
  token hashes, qURL links, or activity history.
- Run admin, guest, broker, policy, Connector, and Ingress processes under
  separate Linux users with restrictive file ownership.
- Give the public guest process only the HA action-broker credential; it
  receives no admin, HA, LayerV, discovery, or policy-publication credential.
- Migrate existing pages, active qURL revocation mappings, and guest activity
  into their isolated stores without deleting configured pages.

## 0.1.41

- Close slow or incomplete client requests after a 15-second connection
  deadline.
- Reject more than 64 request headers or more than 32 KiB of aggregate header
  data with HTTP 431.
- Cap active request threads and the queued connection backlog at 64 each.
- Quietly rate-limit repeated unauthorized page reads without adding noisy
  security-history rows; normal authenticated mobile polling remains unlimited.
- Add real-socket adversarial coverage for slow clients, header abuse,
  connection saturation, invalid-read floods, and concurrent valid polling.

## 0.1.40

- Keep primary values and units visible for read-only sensors on narrow mobile
  screens.
- Give read-only entity state a full-width stacked mobile row so long values
  wrap instead of being hidden or truncated.
- Add regression coverage for the read-only mobile-state treatment.

## 0.1.39

- Add real threaded-HTTP adversarial tests for cross-page token isolation,
  forged targets, malformed bodies, replay, concurrency, and revocation races.
- Linearize guest actions with individual revocation, revoke-all, page
  deletion, and LayerV connection reset so no new action can succeed after
  local revocation returns.
- Reject non-object JSON bodies and apply Gateway security headers to
  unsupported-method and parser errors.
- Stop returning Home Assistant service response bodies to guest browsers.
- Increase the bounded HTTP accept queue and use daemon request threads for
  predictable shutdown under concurrent traffic.

## 0.1.38

- Permit the atomic `.reset-connection.request.tmp` file under the enforced
  AppArmor profile so confirmed LayerV connection resets can be scheduled.
- Show reset progress and API failures inside the open confirmation dialog
  instead of only in the obscured page-level status area.
- Add regression coverage for both the temporary and final reset request paths.

## 0.1.37

- Permit SQLite's `guest-activity.sqlite3-journal` rollback sidecar under the
  enforced AppArmor profile.
- Restore guest-activity loading, revoked-guest deletion, retention cleanup,
  and other activity-store transactions that need SQLite's default rollback
  journal.
- Add regression coverage for both rollback-journal and WAL sidecar paths.

## 0.1.36

- Promote the explicit AppArmor filesystem, network, and signal allowlist from
  complain mode to enforcement after Home Assistant startup, update, reset,
  onboarding, Connector bootstrap, page, guest, action, history, and restart
  acceptance testing produced no unexplained AppArmor events.
- Keep the former blanket `file`, `network`, and `capability` grants removed.
- Update regression coverage and operator documentation for enforced denial
  behavior and rollback.

## 0.1.35

- Supply the protected LayerV API-key file to the qURL Connector when its
  durable agent state is absent or incomplete, as required for the first
  bootstrap after onboarding or **Reset LayerV connection**.
- Stop supplying the bootstrap key-file path on later App starts once the
  Connector's agent identity, keys, tunnel identities, and configuration are
  complete.
- Add regression coverage for fresh, partial, and complete Connector state.

## 0.1.34

- Replace the blanket AppArmor `file`, `network`, and `capability` grants with
  an explicit first-pass allowlist for the packaged runtime, App data,
  ordinary TCP/UDP networking, and process supervision.
- Run the candidate profile in AppArmor complain mode so Home Assistant records
  missing permissions without blocking existing pages, guests, or Connector
  state during the acceptance-test phase.
- Document how to collect sanitized AppArmor audit evidence and promote the
  profile to enforcement only after complete onboarding, reset, guest-action,
  expiration, restart, and failure-path testing.
- Add regression coverage preventing blanket AppArmor permissions from being
  restored accidentally.

## 0.1.33

- Stop classifying read-only guest-page loads and automatic status polls as
  invalid-token security incidents.
- Record an invalid-token security event only when a client attempts a Home
  Assistant action with an unrecognized token.
- Remove the false-positive invalid-token rows generated by version 0.1.32.
- Add regression coverage proving reload and polling requests cannot create
  invalid-token history.

## 0.1.32

- Automatically remove expired grants from active page data on the next
  Gateway refresh or expired-link attempt and clean up their LayerV qURLs.
- Retain expired guests and their activity for the normal 30-day review period
  before automatic deletion.
- Add per-page and per-guest security history for invalid tokens, expired-link
  attempts, rate limiting, unapproved actions, and Home Assistant rejections.
- Exclude tokens, request bodies, headers, IP addresses, and arbitrary fields
  from security history, with 30-day and 1,000-event storage limits.

## 0.1.31

- Route revoked-guest deletion through the correct HTTP `DELETE` handler.
- Rename the action to **Delete guest record** and remove both the retained
  revoked-guest entry and all of its activity history.

## 0.1.30

- Add per-guest activity history for successful and failed Home Assistant
  actions, including time, entity, approved action, and safe action parameters.
- Keep the Gateway authoritative for activity attribution and exclude preview
  actions, credentials, access links, headers, and unrestricted request data.
- Show activity from each active guest and retain revoked-guest history for 30
  days, with an immediate **Delete history** option.
- Store activity in an owner-only SQLite database under persistent App data and
  automatically purge expired revoked-guest records.

## 0.1.29

- Treat LayerV `404 Not Found` and `410 Gone` deletion responses as successful,
  idempotent qURL revocation while preserving genuine remote failures.
- Add a read-only Gateway health panel showing the running version, Gateway
  state, LayerV API configuration, page count, and active guest-link count.
- Remove guest labels from qURL creation and revocation audit events while
  retaining non-secret page, grant, and qURL identifiers.

## 0.1.28

- Show a clear expired-or-revoked message when an open guest page loses
  access instead of exposing a JSON parsing error.
- Stop status polling and disable guest controls after access ends.
- Safely handle both JSON and plain-text error responses from the Gateway or
  LayerV edge while continuing to retry temporary failures.
- Rename user-facing “user” terminology to “guest” to reflect that a qURL is
  an access grant rather than a Home Assistant user account.

## 0.1.27

- Stop providing the LayerV API key to the Connector after its initial
  registration; normal starts now use only persistent Connector identity.
- Give the Gateway, Connector, Ingress proxy, and onboarding server explicit
  minimal environments so unrelated Home Assistant and App secrets are not
  inherited by sibling processes.
- Reject page definitions containing entities or actions that do not exactly
  match the Gateway's server-side Home Assistant discovery allowlist.
- Add regression coverage for Supervisor-token and LayerV-key separation.
- Add adversarial tests for cross-page resources, unapproved actions, forged
  Home Assistant targets, extra service parameters, and token separation.

## 0.1.26

- Remove unused JavaScript bindings, HTML hooks, and admin and guest CSS rules.
- Add regression checks for orphaned DOM references, JavaScript functions, and
  CSS classes.
- Add pinned CI checks for static analysis, secrets, dependencies,
  configuration, and the built Home Assistant App image.
- Add weekly Dependabot checks for GitHub Actions and Docker base images.

## 0.1.25

- Remove the unused legacy `/door` interface and pre-deployment plaintext-token
  migration path.
- Add a Home Assistant configuration ceiling for qURL lifetimes, defaulting to
  the LayerV Free-plan limit of three days.
- Support custom whole-number lifetimes in minutes, hours, or days and hide
  presets above the configured plan limit.

## 0.1.24

- Add a preview-only toolbar with a **Back to Gateway** action.
- Keep the toolbar out of issued guest access pages and provide an
  Ingress-root fallback when browser history is unavailable.

## 0.1.23

- Poll the Ingress upstream during reset and reload only after onboarding is
  actually ready, eliminating the remaining transient 404 race.
- After API-key submission, wait for the registered Gateway to become healthy
  before reloading back into its administration page.

## 0.1.22

- Open previews in the current Home Assistant App view so mobile Companion App
  WebViews retain their authenticated Ingress session.
- Use the Home Assistant Back action to return from a preview to the Gateway.

## 0.1.21

- Keep Home Assistant Ingress available while a LayerV connection reset
  transitions from the Gateway to onboarding.
- Preserve the internal Ingress authentication token across the transition so
  the existing App page reloads directly into **Connect to LayerV**.

## 0.1.20

- Add a confirmed LayerV connection reset that revokes every user locally
  before attempting remote qURL cleanup.
- Preserve access-page definitions while removing the old connector
  credential, identity, configuration, and state.
- Return directly to authenticated onboarding so a new connector can be
  registered and new user links issued.
- Remove the API-key recovery field from Home Assistant App configuration.

## 0.1.19

- Add a first-run **Connect to LayerV** screen inside authenticated Home
  Assistant Ingress.
- Write onboarding credentials directly to the owner-only secret file without
  placing them in Home Assistant App options.
- Retain the Configuration API-key field only as a recovery override.
- Shorten the Home Assistant sidebar title to **LayerV Gateway**.

## 0.1.18

- Replace the initial path-level AppArmor rules with a compatibility profile so
  Python can import packaged modules and the connector can initialize its
  private container audit log.

## 0.1.17

- Allow Python's shared runtime library under `/usr/local/lib` in the AppArmor
  profile so the App can start while remaining confined.

## 0.1.16

- Stop persisting plaintext guest bearer tokens and scrub legacy page records
  automatically at startup.
- Accept administrative Ingress traffic only from Home Assistant's trusted
  proxy and keep the gateway listener on the container loopback interface.
- Withhold upstream API response bodies and connector registration output that
  could contain authentication material.
- Add a custom AppArmor profile, a private vulnerability-reporting policy, and
  keyless Cosign signing for published container images.
- Document how to remove the duplicate LayerV API key from App options after
  its protected key file has been initialized.

## 0.1.15

- Link the App, gateway dashboard, guest footer, and documentation to
  LayerV.ai.
- Use a layered monochrome sidebar icon that echoes the LayerV mark.
- License the gateway code under MIT while reserving LayerV brand assets.

## 0.1.14

- Add LayerV App Store logo and icon assets.
- Explain LayerV, guest access, security, and every configuration option.
- Add branded context to the admin start page.
- Add sticky Users and Save page actions at the bottom of the editor.

## 0.1.13

- Stack range labels, sliders, and actions into touch-friendly mobile rows.
- Keep entity names and state text from squeezing or overflowing narrow cards.
- Adapt action, choice, select, climate, and parameter controls down to
  small-phone widths.

## 0.1.12

- Copy generated links from inside the active user dialog instead of an inert
  page element.

## 0.1.11

- Copy generated links synchronously while browser click permission is active.
- Make newly generated URLs directly selectable if browser policy blocks copying.

## 0.1.10

- Load guest preview assets and APIs through the Home Assistant Ingress path.
- Fall back when the Ingress Clipboard API exists but rejects writes.
- Display newly generated activation and access links as readable rows.

## 0.1.9

- Open preview pages inside the current Ingress session.
- Copy links on non-secure LAN origins where the Clipboard API is unavailable.
- Present generated activation and access links in a readable grid.

## 0.1.8

- Build browser asset and API URLs from Home Assistant's validated
  `X-Ingress-Path` instead of the outer App page URL.

## 0.1.7

- Save existing pages through an Ingress-compatible authenticated POST
  endpoint while retaining PUT compatibility.
- Report non-JSON proxy responses with their HTTP status and content type.

## 0.1.6

- Let private Home Assistant Ingress supply admin authentication without
  requiring an admin token in the browser URL.
- Preserve explicit token authentication for direct `/admin` access.

## 0.1.5

- Keep admin styles, scripts, and API requests under the Home Assistant
  Ingress URL prefix.

## 0.1.4

- Open the admin shell when Home Assistant requests the App Ingress root.
- Permit same-origin Home Assistant framing only on the private Ingress
  response while retaining the public gateway's frame prohibition.

## 0.1.3

- Keep the configured LayerV key file available to the embedded connector
  during startup so placement-cache files cannot be mistaken for a completed
  agent identity.
- Continue storing the key only in protected App storage and pass its file path,
  not its value, to the connector process.

## 0.1.2

- Store connector identity directly in `/data/connector-state` instead of
  presenting that directory through a symlink rejected by the connector.
- Pass the persistent state directory to connector registration and runtime.
- Preserve sanitized connector failure details without exposing API keys.

## 0.1.1

- Replace the unsupported `/v1/connectors` onboarding request with the LayerV
  Connector's supported tunnel registration flow.
- Reuse the saved route and agent identity on restart.
- Keep connector registration failures free of API response bodies and tokens.

## 0.1.0

- Add the initial Home Assistant App package.
- Use Supervisor-provided Home Assistant API authentication.
- Register and persist a LayerV qURL Connector during first-run setup.
- Separate Home Assistant Ingress administration from public qURL traffic.
