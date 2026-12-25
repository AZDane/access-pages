# Access Pages for Home Assistant

Access Pages gives temporary guests access to a small, explicitly
approved part of Home Assistant without making Home Assistant or the
home network publicly reachable.

A guest can be given a purpose-built page containing only the devices,
information, and controls they need. They do not need a Home Assistant
account, password, or VPN access, and no inbound router port needs to be
opened.

**LayerV (Recommended)** is the strongest guest access model Access Pages
supports: it authenticates and admits a guest before a connection to the
protected guest endpoint becomes available. Optional local-only HTTPS access
is available for guests on trusted private networks. See the
[local-only setup guide](https://github.com/AZDane/access-pages/blob/main/homeassistant-app/LOCAL_ONLY_SETUP.md).
Local-only access is intended for private network use; port forwarding,
public reverse proxies, tunnels, and other internet exposure are unsupported.
Use LayerV for remote guests. This distinction follows from when each mode
admits connections, not from licensing or monetization.

## Install Access Pages

[![Open in Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FAZDane%2Faccess-pages-app)

The button opens Home Assistant with the repository URL filled in. Confirm
**Add**, then select **Access Pages → Install → Start → Open Web UI**.

You need a Home Assistant installation that supports Apps, running on amd64
or aarch64 hardware with Home Assistant Core 2026.10.4 or later. Remote guest
access also requires a [LayerV account and dedicated API key](https://layerv.ai/qurl/dashboard/keys/).

To add the repository manually, or if the button cannot reach your Home Assistant:

1. Open **Settings → Apps → Install app** to enter the App store.
2. Open the top-right menu and select **Repositories**.
3. Add `https://github.com/AZDane/access-pages-app` and confirm **Add**.
4. Select **Access Pages**, choose **Install**, then **Start** and **Open Web UI**.
5. Choose **Connect LayerV (Recommended)** using your dedicated API key,
   or follow the [local-only setup guide](https://github.com/AZDane/access-pages/blob/main/homeassistant-app/LOCAL_ONLY_SETUP.md).

## What it looks like

Access Pages lets you create purpose-specific pages for different guests,
then share only the controls that guest needs.

<p align="center">
  <img src="https://raw.githubusercontent.com/AZDane/access-pages/30ad2605ce7f4f0f4cc536fd1f4fb705041a991d/docs/images/admin.png"
       alt="Access Pages administration showing purpose-specific Home Assistant access pages"
       width="48%">
  <img src="https://raw.githubusercontent.com/AZDane/access-pages/30ad2605ce7f4f0f4cc536fd1f4fb705041a991d/docs/images/guest.png"
       alt="Access Pages guest view showing limited vacation-rental controls"
       width="32%">
</p>

## The challenge

Giving temporary guests access to Home Assistant creates a difficult set
of requirements:

-   Home Assistant and the home network should not become publicly
    reachable.
-   No inbound router ports should need to be opened.
-   Temporary visitors should not require Home Assistant accounts,
    passwords, or VPN access.
-   Guests should see only the devices and controls they need.
-   Access should expire automatically and remain revocable at any time.
-   Revoking one guest should not interrupt anyone else.

AI-assisted reconnaissance and exploitation are rapidly shrinking the
time between the discovery of a vulnerability and active attacks against
it. As attacks move toward machine speed, protecting a publicly
discoverable service becomes an increasingly difficult race.

**The safest endpoint is one an unauthorized attacker cannot discover or
reach. You cannot attack what you cannot see.**

## Local by design

This approach aligns with Home Assistant's vision of the Open Home,
which places privacy, choice, and sustainability at the heart of the
smart home.

Home Assistant states that devices should work locally and that cloud
connections should be additional and opt-in. Access Pages preserves that
local-first model: Home Assistant, its devices, and its administrative
interface remain inside the home.

The goal is not to move Home Assistant into the cloud. It is to let an
authorized guest reach a small, explicitly approved part of it without
exposing Home Assistant or the home network to the public internet.

## An invisible path to the home

Access Pages uses the **Network-Infrastructure Hiding Protocol (NHP)**,
a cryptography-powered Zero Trust protocol based on an
**authenticate-before-connect** model.

Traditional remote-access services expose an endpoint first and
authenticate the visitor after a connection has been made. NHP reverses
that order. The protected endpoint remains invisible and unreachable
until access has been cryptographically verified.

NHP is the open-source network-hiding technology developed by OpenNHP.
The [LayerV](https://layerv.ai) team are core builders of OpenNHP, and LayerV's founding team
co-authored the Cloud Security Alliance (CSA) NHP specification. LayerV
provides the external managed NHP/qURL connectivity service and developer
tools currently used by Access Pages. The protocol is also documented in
an IETF Internet-Draft.

For more about the relationship between LayerV, OpenNHP, the CSA
specification, and the IETF work, see
[LayerV's OpenNHP standards page](https://layerv.ai/standards/).

Access Pages is independently developed open-source software. It
determines and enforces the Home Assistant capabilities available
through that connection.

The Access Pages App establishes the protected NHP/FRP path. A guest
reaches that path through a valid LayerV qURL rather than through a
public Home Assistant or Gateway endpoint.

## Purpose-limited guest access

After the protected path is available, the Access Pages Gateway limits
what the guest can actually use.

Each guest receives an independent access grant. The grant determines
how long access lasts and whether the invitation is renewable or
single-use where supported.

The guest-facing page is narrowly limited to the capabilities selected
by the Home Assistant administrator.

Depending on the devices integrated with Home Assistant and the categories
enabled by the owner, a **Guest** page might allow someone to:

-   turn selected lights on or off;
-   check room temperature and adjust a thermostat;
-   turn a garden water feature on or off;
-   switch Jacuzzi jets on or off;
-   play or pause music on selected speakers; and
-   view periodic still images from a selected camera.

The owner can also choose additional supported actions, such as unlocking
a selected door, where appropriate for their installation.

It does not expose the regular Home Assistant dashboard, configuration,
history, or unrelated entities.

The Gateway enforces the approved capabilities on the server. The
browser cannot gain additional Home Assistant capabilities simply by
changing what it submits.

## Owner Responsibility

Home Assistant owners control what guests can access and are responsible
for deciding what is appropriate and safe for their installation. Home
Assistant is highly customizable: entities and actions can control
physical equipment, locks, doors, gates, appliances, security equipment,
or other systems where unintended operation has real-world consequences.
Access Pages cannot determine whether an entity or action is safe for
guest use. Owners must review what each entity actually controls, the
actions they expose, and whether the available protections are appropriate.

The App defaults to
`include_domains: "light,switch,fan,media_player,remote,climate,vacuum,sensor"`.
Edit this setting to choose domains, or leave it empty to allow all domains,
subject to other configured filters and exclusions. Entity categories are
configuration aids, not safety classifications; even a `light` entity is
not inherently safe.

Treat qURLs as access credentials. Once a qURL is provided for sharing,
Access Pages cannot control how an owner or guest stores, transmits,
forwards, screenshots, publishes, or otherwise distributes it. Someone
who obtains a valid qURL may be able to reach the associated guest access,
subject to any additional protections configured by the owner.

The owner is responsible for deciding who receives a qURL, how it is
distributed, how long access remains valid, and whether protections such
as email verification, proximity requirements for actions, expiration,
or revocation are appropriate.

## More than a hidden URL

Access Pages does not rely on the secrecy of a public web address.

The NHP-controlled access path is kept out of reach until admission
succeeds, while the Gateway independently limits the capabilities
available after admission.

The guest-facing runtime is also isolated from privileged Gateway
functions. It is not given general Home Assistant administrative
authority or the credentials used to manage [LayerV](https://layerv.ai) access.

Additional controls include expiration, individual revocation, optional
email-code verification, optional proximity requirements for actions,
guest activity records, security events, administrator alerts, and
read-only camera stills.

## Getting started

Access Pages runs as a Home Assistant App. Remote guest access is
provided through [LayerV](https://layerv.ai).

1.  Install **Access Pages**.
2.  [Create or sign in to a LayerV account](https://layerv.ai/qurl/dashboard/keys/).
3.  Create a dedicated LayerV API key for this installation. Check
    **Read qURLs**, **Create, update & delete qURLs**, and
    **Mint qURL Connector enrollment tokens**. Leave
    **Redeem tokens and share by CRID (headless access)** unchecked.
4.  Connect Access Pages to LayerV.
5.  Create an Access Page and choose its Home Assistant entities and
    permitted actions.
6.  Create a guest, choose the access lifetime and optional protections,
    and share the generated qURL.

See [DOCS.md](https://github.com/AZDane/access-pages-app/blob/main/access_pages/DOCS.md) for complete setup and operating instructions.

## Scheduled guests and activity

With SMTP configured, choose **Add guest → Scheduled access** to email a fresh
invitation automatically for a one-time date or selected weekdays in either
LayerV or local-only mode. Set the access times,
optional recurrence dates, timezone, and **Send invitation** timing. New schedules
select 24 hours before; existing schedules retain when access starts unless changed.
One-time schedules can also queue delivery immediately after saving. Review the
email time and access window before confirming Save schedule. The configured invitation
lifetime horizon applies to creation through expiration; LayerV account limits
also apply in LayerV mode. An API rejection fails closed and never becomes
immediate access. Local-only invitations require a healthy local HTTPS listener
at delivery and work only from allowed private networks. New schedules default to your browser's
local timezone; you can select another. Each invitation expires at its original
end time, including sessions already open.

Guest forms show errors in red and outline entries needing attention. Closing an
edited guest form asks before discarding unsaved changes; untouched forms,
reverted edits, and successfully saved forms close without that warning.
**Review upcoming times** previews a schedule; **Save schedule** saves it.

Scheduled guests appear in compact cards, collapsed by default, showing their
next access window and access status. **Revoke guest** ends current access and
stops every schedule for that guest on this Access Page, then moves the card to
**Recently ended guests**, labeled **Revoked**, with retained history. **Pause**
keeps the guest in the scheduled list. Explicitly resuming a schedule restores it.
Use **View details** to manage schedules and view a combined
activity and invitation timeline, filter by access window, or load older entries.
Each schedule has a visible **Delete schedule** button beside Edit and Pause/Resume.
Editing, pausing, or deleting cancels outstanding invitations whose access has not
started. Active invitations retain their original end unless explicitly revoked.
Other schedules and retained history remain. Confirmations show future and active
invitation counts; LayerV same-date replacements wait for upstream retirement.
Email acceptance and guest activity are shown separately. Add another schedule to
an existing guest, or duplicate a schedule, to keep its history together. Matching
names or email addresses alone never combine guests; each invitation remains an
independent access grant.

Activity is automatically removed after 30 days. Invitation records are retained
for 30 days after the access window ends, with pending cleanup retained until it
can be handed off safely. Record limits can remove activity sooner. Existing
schedules get separate guest identities on upgrade; older activity that cannot be
reliably associated remains in the previous guest history view.

See [scheduled invitation documentation](DOCS.md#scheduled-guest-invitations)
for retries, retention limits, and backup/restore behavior.

## Wall Tablet mode

Use a dedicated browser on **one tablet per page** to display room controls and
let guests open those same controls on their phones. No Home Assistant app,
Home Assistant account, or administrator login is needed on the tablet or phones.

Wall Tablet mode works only with **Local-only HTTPS**. It is intended for trusted
environments: anyone who can use the tablet or scan its guest QR is trusted to
use the controls shared on that page. Both tablets and phones must be able to
reach the local Access Pages HTTPS address. Joining Wi-Fi does not automatically
provide that reachability, especially on an isolated guest network.

### Set it up

1. Complete [Local-only HTTPS setup](https://github.com/AZDane/access-pages/blob/main/homeassistant-app/LOCAL_ONLY_SETUP.md).
2. **Edit** a page, enable **Wall Tablet mode**, choose the controls to share,
   and save. Switching an existing page between regular and Wall Tablet mode
   asks for confirmation and ends its previous guest access, schedules, and
   tablet enrollment.
3. Open **Tablet setup**, enter a device name, and select **Set up tablet**.
   Use **Send setup link…**, **Show QR code**, or **Copy setup link** to open the
   link in the tablet's intended browser. Confirm setup within ten minutes.
   Device sharing may offer AirDrop on compatible Apple devices; QR and copy
   remain available when the browser does not support sharing.
4. Bookmark the resulting tablet page. Enrollment survives normal reloads,
   browser restarts, and App restarts. Clearing browser data requires setup again.
   **Replace tablet** revokes the previous tablet immediately.
5. Open **Guests → Add guest**, enter the guest name, and select their stay.
   One guest can represent a person, family, or group; individual phones do not
   need separate guest records or owner approval.
6. Optionally enter network details in **Tablet setup → Wi-Fi** and enable
   **Show a Join Wi-Fi card on the tablet** in Edit. Move the QR cards alongside
   the controls in Edit or **Preview → Arrange layout**.

**Tablet setup and guest sharing use different links.** The one-time setup link
pairs the tablet. The QR displayed on the enrolled tablet gives phones ordinary
guest access for the current stay; it never contains the tablet's authorization.

### Add guests using the calendar

Click the arrival date, then the departure date, and choose the available start
and end times. Click the same date twice for a same-day stay. For a new guest
arriving now, use **Start now when saved**. Stays can last from two minutes up to
the configured qURL lifetime, normally 30 days.

- Each guest has a matching color in the calendar, legend, and guest list.
- Diagonal halves mark arrival or departure days; two colors show a changeover.
  They do **not** represent exact half-day bookings. Select a date for exact times.
- Select a guest below the calendar to highlight their stay.
- Stays cannot overlap. A guest may leave at exactly the time the next arrives.

### What guests see

During an active stay, the tablet shows the shared controls, **Use controls on
your phone**, and the optional **Join Wi-Fi** card. Tap a compact QR button to
show its code, then tap again to hide it. You can choose expanded defaults in Edit.
Multiple phones can scan the same guest QR; another scan neither disconnects
existing phones nor extends the stay.

When the stay ends, tablet controls and phone access expire, and both QR cards
are hidden. The tablet remains enrolled and shows **Tablet ready. No guest access
is currently active.** It switches automatically when the next stay starts.

In **Guests**, expand an active guest and select **Share guest access** to copy
their link, show or download its QR, or email it when email delivery is configured.
This shares the existing invitation with the same expiry. Sharing is unavailable
before the stay starts and after it ends. Sending a link does not make local-only
access available over the internet.

See the [detailed Wall Tablet guide](https://github.com/AZDane/access-pages/blob/main/docs/wall-tablet.md)
for revocation, restart behavior, scheduling details, and a device test checklist.

## License and branding

Access Pages LLC owns the founder-owned Access Pages intellectual property
assigned to it by John Raahauge. Third-party and contributor-owned material
remains subject to its existing ownership and licenses.

The Access Pages Gateway source code is licensed under the MIT License.

The MIT License also covers the Gateway documentation. The App icon and logo
are Access Pages artwork. The license does not grant permission to use the
[LayerV](https://layerv.ai) name, trademarks, wordmarks, logos, or other brand assets except as
necessary to identify an unmodified copy of this software.

Files specifically covered by this exclusion include:

- `static/layerv.png`
- `static/layerv-wordmark.png`

Do not use LayerV branding to imply sponsorship, endorsement, affiliation, or
official status without prior written permission from LayerV.

See [BRAND_ASSETS.md](https://github.com/AZDane/access-pages/blob/main/BRAND_ASSETS.md)
for the full notice. For brand-use questions, visit [LayerV](https://layerv.ai).
