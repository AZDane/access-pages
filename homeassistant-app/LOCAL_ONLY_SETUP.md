# Set up local-only guest access

**LayerV (Recommended)** is the strongest guest access model Access Pages
supports. It authenticates and admits a guest before a connection to the
protected guest endpoint becomes available. Local-only mode is an optional
HTTPS listener for guests on a trusted private network. The listener can be
reached before the guest's invitation is checked, so use this mode only when
that tradeoff is appropriate for your network.

Local-only access is intended only for private network use. Port forwarding,
public reverse proxies, tunnels, and other forms of internet exposure are
unsupported. Use LayerV for remote guests. This distinction reflects the
different connection and admission models, not licensing or monetization.

LayerV remains the default. In that mode, Access Pages does not start the
local HTTPS listener. Selecting local-only mode does not expose the Home
Assistant UI or the Access Pages administration UI through the guest port.

## Before you start

You need a Home Assistant installation with an App host port available for
TCP 8443, a dedicated DuckDNS subdomain and account, an email address for
Let's Encrypt, and a private IPv4 address for the Home Assistant host.
Guests must use a network that can reach that private address. Do not
forward the guest port from the internet, place a public reverse proxy in
front of it, or expose it through a tunnel. Choose the private source CIDRs
that should be allowed to connect; use the actual client source addresses
seen by the App.

The dedicated DuckDNS token controls DNS for its account. Do not share an
account that manages unrelated names. Access Pages keeps the token with its
certificate provisioner, separate from the guest listener and administrative
gateway. Treat a downloaded Home Assistant backup as sensitive because it may
contain that credential and the ACME account state.

## Configure the App

1. In the Home Assistant App configuration, explicitly map container TCP
   port **8443** to the desired host TCP port. The default is unmapped. Keep
   the port restricted to your private network by the host and router rules.
2. Open **Access Pages → Open Web UI**. During first setup choose
   **Set up local-only access**, or in an existing installation use
   **Guest access model → Switch access mode**. A switch revokes current
   grants and sessions and pauses guest schedules. Make fresh invitations
   after the switch.
3. In **Local-only HTTPS setup**, enter the dedicated hostname, the Home
   Assistant host's private IPv4 address, the mapped host port, the allowed
   source CIDRs, the ACME contact email, and the DuckDNS account token.
   Accept the Let's Encrypt terms and save. The hostname must be one
   subdomain of `duckdns.org`; the IPv4 address and CIDRs must be in RFC 1918
   private space. Changing these settings requires first revoking all grants.
4. Wait for the operational status to report a matching host port, verified
   public DNS, and a valid certificate. Then create a guest invitation and
   open it from a permitted guest device on the local network. Use the
   hostname in the invitation, not a raw IP address; browser certificate
   checks require the hostname. No manual certificate trust step is needed
   after a production Let's Encrypt certificate is issued.

Access Pages sets the DuckDNS A record to the configured private IPv4
address and clears its AAAA record. It verifies the public A and AAAA answers
through two independent DNS resolvers before enabling access. A confirmed
unexpected A or AAAA answer immediately denies protected requests, including
requests on existing connections. If DNS lookups are temporarily unavailable,
the last successful verification for that exact hostname and private IP can
be used for up to 24 hours. A configuration change invalidates it. The
certificate provisioner first completes a Let's Encrypt **staging** DNS-01
challenge, then requests the production certificate. Access Pages checks the
production certificate's trust, hostname, private key, and validity before
starting the listener. Certificate issuance and DNS propagation can take
time; keep the App running and inspect its status if setup is pending.

## What local-only access permits

The guest HTTPS port accepts only local guest invitation paths. Access Pages
still checks the grant, session, page policy, and Home Assistant action
permissions in its separate broker. Invitations stay retrievable until
**Finish sharing** and can be revoked or allowed to expire normally.
With SMTP configured, **Add guest → Scheduled access** also emails a fresh
local HTTPS link for each one-time or weekly access window. The worker waits
for a healthy local listener, verified DNS, and a valid certificate before
creating or emailing a link. If local HTTPS stays unavailable past the
delivery deadline, that occurrence fails without extending its access end.
Guests must be on an allowed private network to use the emailed link, even
when they receive it elsewhere. Pausing or revoking a schedule denies its
local grants without requiring LayerV.

The source network check is an additional filter, not a replacement for
network isolation. It depends on the source address the App actually sees;
NAT, proxies, and unusual Supervisor networking can change that address.
Verify the guest-device path and host firewall behavior on the actual Home
Assistant installation before relying on the filter.

## Diagnosing background DNS changes

The local provisioner runs without an administration page open. It checks DNS
every 15 minutes, reapplies the configured records on startup/configuration
changes, and attempts repair after a confirmed mismatch. Certificate operations
also use DuckDNS for domain validation.

App logs use explicit UTC (`Z`) timestamps for provisioner events. Look for
`local_dns_update_started`, `local_dns_update_accepted`, or
`local_dns_update_failed`. The reason is `startup`, `configuration_changed`,
or `dns_mismatch`. Logs show the intended private A record and empty AAAA set,
plus before/after observations from Cloudflare and Google. These observations
may be cached; they are not authoritative DuckDNS change history. `null` means
an observation was unavailable, whereas `[]` means an observed empty answer.
Provider acceptance alone does not establish propagation; the existing DNS
verification still determines whether guest access can run.

`local_provisioner_started` and `local_certificate_operation_*` events help
distinguish worker restarts from certificate activity. Certificate events do
not assert that the domain's A record changed. Tokens, contact emails, private
keys, request URLs and certificate-tool output are excluded from these events.
These logs cannot reconstruct changes made before this logging was installed.

## Backups and restoration

Native cold-backup restoration is checked using one marker included in the
App backup and one marker excluded from it. A detected rollback denies guest
access, revokes all restored grants and sessions, and pauses guest schedules.
Create fresh grants after recovery. Restoring onto a new installation also
requires new installation-specific ACME and TLS keys before local access
resumes. The first start after upgrading an older installation initializes
the markers; after that, missing markers are treated as rollback.

This mechanism covers native cold-backup restore when the excluded live
marker is absent or differs after restoration, including an initialized
backup restored to a new installation. It cannot detect copying or rolling
back both markers together,
or a pre-feature backup restored to a new installation with no surviving
marker. It does not provide a general rollback journal for external snapshots
or manually copied data. Keep old backups protected: a sufficiently broad
restore outside these guarantees can reintroduce old authorization state,
including consumed single-use invitations.

Switching back to LayerV requires a working LayerV connection. LayerV access
remains the recommended choice when guests need remote access or the strongest
admission model Access Pages supports.
