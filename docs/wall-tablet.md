# Wall Tablet Preview

Wall Tablet mode is intended for local access in trusted environments. Anyone
who can use the tablet or scan its access QR code is trusted to use the controls
shared on this page.

This Preview supports **local-only** access. Tablets and phones must reach the
existing local Access Pages **HTTPS** endpoint, including its configured allowed
source networks. A separate guest Wi-Fi network may need an existing route to
that endpoint. This feature does not open ports, create listeners, expose Home
Assistant, provision Home Assistant accounts, or enable tablet access in LayerV
mode. A Wi-Fi QR joins the network; it does not grant network reachability.

## Owner setup

1. Complete the existing Local-only HTTPS setup in Access Pages Preview.
2. Edit a page, select **Wall Tablet mode**, choose its approved controls and
   save. Existing branding, language, proximity and layout settings still apply.
3. From the page list, select **Wall Tablet** (or **Open Wall Tablet setup**
   in Edit). In **1. Pair a tablet**, enter a recognizable tablet name and select
   **Generate pairing QR**. Scan that QR with the intended tablet's camera,
   open it in the browser the tablet will use, and select **Pair this tablet**.
   If already using the tablet, select **Open pairing page** instead, or copy
   the pairing link. The QR is single-use and expires after ten minutes; it is
   owner setup, never a guest invitation. Bookmark the resulting clean URL.
   Pairing does not require an active visit. Pair each tablet separately.
4. In **2. Visits**, select **Add visit**. Set the visit name, start, end and
   timezone. No email setup or guest-by-guest approval is needed. Edit, pause,
   resume and delete tablet visits here. Ordinary email invitations remain under
   **Guests → Add guest → Scheduled access** and do not offer tablet delivery.
   Pausing scheduled email guests leaves tablet visits unchanged.
5. Optionally save network details under **3. Wi-Fi (optional)**. In Edit, enable
   **Show a Join Wi-Fi card on the tablet** and optionally **Keep the Wi-Fi card
   visible between visits**. Passwords are never read back into the editor.
6. Open Preview → Arrange layout to position the QR cards along with controls.
   Preview uses labelled placeholders, never live invitation or Wi-Fi QR data.

Pairing uses a page-scoped, Secure, HttpOnly browser cookie. Reloads, normal
browser restarts and App restarts retain enrollment. Clearing browser data,
private-browser eviction or browser privacy policies may remove it and require
pairing again. The cookie is renewed while the tablet is used. Revoke a named
tablet from **Wall Tablet → Pair a tablet → Enrolled tablets**. Disabling Wall Tablet mode, changing access
mode or restoring a backup revokes enrollment; switching back does not revive it.

## Visit behavior and existing limits

The calendar creates one reusable invitation per occurrence. The displayed
**Open room controls** QR is that invitation, never the tablet's credential.
Each phone receives its own ordinary guest browser session; repeated scanning
neither invalidates other phones nor extends the visit or adds another guest.
Phone pages do not receive Wi-Fi credentials, pairing controls or QR-sharing UI.

At the end, server-side checks deny both tablet commands and phone sessions.
The tablet stays enrolled, shows **No active visit**, and automatically switches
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
Tablet pages, including when enabling the setting. Back-to-back windows are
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

## Preview checklist

- Pair two tablets with different names; reload and restart one. Revoke only one
  and confirm it loses access while the other remains enrolled.
- Start a short visit. Scan its QR on two phones and rescan on one; both should
  work. Confirm the phones have no tablet messages or Wi-Fi QR.
- End the visit with the tablet offline. Reconnect after the end: no old controls
  or guest QR should return. Start the next visit without opening administration.
- Try overlapping, overnight and back-to-back schedules. Check the chosen timezone.
- Save an SSID/password containing punctuation and scan **Join Wi-Fi**. Check the
  between-visits setting. Remove saved Wi-Fi details and confirm the card disappears.
- Arrange QR cards in portrait and landscape Preview. Test the seven languages,
  branding toggle and hidden language-selector default.
- Disable Wall Tablet mode or switch access mode. Old tablet/phone authority must
  fail, and LayerV mode must not start a local guest listener.

**Physical-device testing still required:** iPad/iPhone camera scanning, joining
Wi-Fi with escaped characters, Safari cookie retention across device restarts,
OS sleep/wake repaint behavior, and actual reachability across your local networks.
Automated Chromium viewport checks do not substitute for those device checks.
