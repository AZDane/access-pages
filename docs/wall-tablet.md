# Wall Tablet mode

Wall Tablet mode is intended for local access in trusted environments. Anyone
who can use the tablet or scan its access QR code is trusted to use the controls
shared on this page.

Wall Tablet mode supports **local-only** access. Tablets and phones must reach the
existing local Access Pages **HTTPS** endpoint, including its configured allowed
source networks. A separate guest Wi-Fi network may need an existing route to
that endpoint. This feature does not open ports, create listeners, expose Home
Assistant, provision Home Assistant accounts, or enable tablet access in LayerV
mode. A Wi-Fi QR joins the network; it does not grant network reachability.

## Owner setup

1. Complete the existing Local-only HTTPS setup in Access Pages Preview.
2. Edit a page, select **Wall Tablet mode**, choose its approved controls and
   save. Existing branding, language, proximity and layout settings still apply.
3. From the page list, select **Tablet setup** (or **Open Tablet setup** in Edit).
   Enter a recognizable tablet name and select **Set up tablet**. Use **Send setup
   link…**, **Show QR code** or **Copy setup link** to open it on the tablet.
   Select **Confirm setup** in the browser the tablet will use. No Home Assistant
   app or administrator login is needed there. The setup link is single-use and
   expires after ten minutes. Bookmark the resulting clean URL.
4. Select **Guests → Add guest** on the page card. A guest entry can represent a
   person, family or group: everyone scanning shares the same approved controls
   until this stay ends. Set arrival/departure dates and timezone. No email setup
   or individual phone approval is needed. Marked calendar dates have occupied
   time. Click the start day, then the end day (twice on one day for a same-day
   stay), and choose available arrival/departure times. The range cannot cross
   an existing booking; same-day back-to-back stays are allowed. Use the month
   selector to jump months. For today, **Start now when saved** uses the server
   clock at save time and preserves the selected end. This option is only for a
   new one-time guest; it cannot reissue an existing occurrence.
   Expand a guest row to edit, pause, resume or delete it. When editing, the current
   schedule is excluded from the calendar, but already-issued access remains shown.
5. Optionally save network details in **Tablet setup → Wi-Fi**. In Edit, enable
   **Show a Join Wi-Fi card on the tablet**. Both QR cards and Wi-Fi details are
   withheld outside an active guest stay, including on older saved pages. Passwords are never read back into the editor.
6. QR cards start collapsed. Tap **Join Wi-Fi** or **Use controls on your phone** to expand,
   then tap again to collapse. The choice survives live refreshes. Reloading or a
   new guest stay uses the owner's **Show QR codes expanded by default** setting.
   Wall Tablet settings appear in their own section only when the mode is enabled.
   QR cards appear alongside controls in Edit; reorder them and choose their area
   group there. Preview → Arrange layout also positions the cards using clearly
   labelled placeholders, never secrets. The collapsed buttons stay compact.

Only one tablet authorization is permitted per page. **Replace tablet** requires confirmation and immediately revokes the previous tablet and unused
pairing QR. **Remove tablet** revokes it without replacement; guest phones remain
valid until their stay ends. Older Preview setups with multiple tablets stop tablet
access until the owner replaces them or removes extras to leave one.

Switching a saved page between regular and Wall Tablet mode requires confirmation:
all existing guest access ends, schedules stop, and tablet enrollment is removed.
Controls, layout, language and branding remain. Switching back never restores old
invitations. An older Wall Tablet page with regular invitations shows a warning and
**Review previous regular access** so owners can revoke that access explicitly.

Pairing uses a page-scoped, Secure, HttpOnly browser cookie. Reloads, normal
browser restarts and App restarts retain enrollment. Clearing browser data,
private-browser eviction or browser privacy policies may remove it and require
pairing again. The cookie is renewed while the tablet is used. Remove the
tablet from **Tablet setup → Tablet authorization**. Disabling Wall Tablet mode, changing access
mode or restoring a backup revokes enrollment; switching back does not revive it.

## Visit behavior and existing limits

The calendar creates one reusable invitation per occurrence. The displayed
**Use controls on your phone** QR is that invitation, never the tablet's credential.
Each phone receives its own ordinary guest browser session; repeated scanning
neither invalidates other phones nor extends the visit or adds another guest.
Phone pages do not receive Wi-Fi credentials, pairing controls or QR-sharing UI.

At the end, server-side checks deny both tablet commands and phone sessions.
The tablet stays enrolled, shows **Tablet ready. No guest access is currently active.**, and automatically switches
to the next scheduled visit. There may be a brief inactive period while the next
invitation is prepared. A fresh QR is not minted by tapping the tablet.

Calendar visits last **2 minutes up to the configured qURL lifetime (default
30 days)** in both Local-only and LayerV modes. Use the start and end dates for
one stay, or an end-day offset for weekly occurrences. A multi-day stay keeps
one invitation and QR across all its days and App/tablet restarts. A new visit
gets a different QR. Overlapping weekly occurrences are rejected for Wall Tablet
pages; back-to-back visits are allowed. Advance email delivery counts toward
the overall qURL lifetime; Wall Tablet QR delivery starts with the visit. Scheduling
edits use the existing future-invitation workflow; they do not extend an already
issued phone session. Owners control additional access through the calendar.

Overlapping enabled schedules and already-issued visits are rejected for Wall
Tablet pages. Confirmed mode changes stop previous schedules before enabling it. Back-to-back windows are
allowed. Ordinary pages retain their current behavior. Existing skipped DST
occurrences remain skipped. Unbounded weekly schedules on one Wall Tablet page
must use the same timezone; different timezones require explicit date bounds
within ten years so the overlap check can evaluate every occurrence.

The existing late-start policy remains: up to 15 minutes late, with at least one
minute remaining. A missed visit is not silently extended. Restarting an already
active visit restores its same invitation. Pause/revoke ends tablet access and
phone access; the owner must resume future scheduling explicitly.

The tablet gets a short freshness lease (at most 15 seconds, capped at visit end).
Offline, hidden or expired displays clear QR content and disable controls. On
wake/reconnection, the server rechecks enrollment and the active visit before
restoring controls. A suspended browser may show its last painted frame briefly
until the OS resumes JavaScript; server-side expiry still blocks its use.
If a refresh is temporarily denied, the tablet clears its controls and QR codes,
shows “Waiting for a fresh tablet connection…” and retries automatically. A
retry does not extend a stay or bypass revoked enrollment, and failed commands
are never automatically repeated.

## Device test checklist

- Pair a tablet, reload and restart it. Try a second enrollment: it must require
  replacement. Replace the tablet and confirm the old browser and QR lose access.
- Use Send setup link on an Apple device and transfer it to the tablet via AirDrop.
  Also try the QR/copy alternatives. Confirm that setup works before a stay starts.
- Share an active guest link and download its QR. With email configured, send an
  invitation. All options must keep the same expiry and existing phone access.
  Before the stay starts, sharing must be disabled with an explanation.
- Open a regular local invitation early: check the UTC start message, then reopen
  the same link at the start. One-time access must not be consumed by early opening.
- Start a short visit. Scan its QR on two phones and rescan on one; both should
  work. Confirm the phones have no tablet messages or Wi-Fi QR.
- End the visit with the tablet offline. Reconnect after the end: no old controls
  or guest QR should return. Start the next visit without opening administration.
- Try overlapping, overnight and back-to-back schedules. Check the chosen timezone.
- Save an SSID/password containing punctuation and scan **Join Wi-Fi**. Check the
  absence of both QR cards and Wi-Fi data after the stay ends. Remove saved
  Wi-Fi details and confirm the card disappears.
- Arrange QR cards in portrait and landscape Preview. Test the seven languages,
  branding toggle and hidden language-selector default.
- Disable Wall Tablet mode or switch access mode. Old tablet/phone authority must
  fail, and LayerV mode must not start a local guest listener.

**Physical-device testing still required:** iPad/iPhone camera scanning, joining
Wi-Fi with escaped characters, Safari cookie retention across device restarts,
OS sleep/wake repaint behavior, and actual reachability across your local networks.
Automated Chromium viewport checks do not substitute for those device checks.

### Reading the guest calendar

Enter the guest or group name above the calendar. Colors match each guest in the
calendar, legend and guest list. A diagonal split marks partial-day arrival or
departure; two colors mark a changeover. These halves are indicators, not precise
duration charts. Tap a date for exact times and all guests, including multiple
same-day stays. Midnight departures do not occupy the following day.

Select a guest row below the calendar to open the relevant month and highlight
their booked dates with a gold outline. New date-range selections have a cyan
outline. Paused or ended stays have no future occupied dates to highlight.

### Tablet setup and guest sharing

In **Tablet setup**, name the device and choose **Set up tablet**. Use **Send
setup link…** to open supported device sharing (including AirDrop on compatible
Apple devices), or use **Show QR code** / **Copy setup link**. Sharing availability
depends on the browser and embedding app; the QR and copy options remain usable.
Open the link in the browser that will run the tablet and confirm setup within
ten minutes. No Home Assistant app or administrator login is needed on the
tablet. Setup works before a stay begins; the tablet then shows “Tablet ready.
No guest access is currently active.” It updates automatically when a stay starts.

In **Guests**, expand the active guest and select **Share guest access**. Copy
the link, show/download its QR, or email it when SMTP is configured. These share
the existing stay invitation, preserving all current phones and the scheduled
expiry. Sharing is unavailable before the stay starts or after it ends. The
recipient must be able to reach the local Access Pages HTTPS endpoint; an email
does not make the endpoint remotely accessible. Wi-Fi credentials and tablet
authorization are never included in guest sharing.

For ordinary local scheduled invitations sent in advance, a valid link opened
early displays its start time (explicit UTC), without creating a session or
consuming a one-time invitation. Reopen the same link at the scheduled time.
Unknown, revoked and expired invitations remain denied. LayerV continues to
enforce its own admission window; its hosted early-opening screen is unchanged.
