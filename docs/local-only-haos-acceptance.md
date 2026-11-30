# PR #108 disposable HAOS acceptance

This plan applies only to a disposable HAOS VM. Never import a production HA
backup, reuse production LayerV credentials, or connect this fixture to the
owner's production installation. Record the PR commit, immutable candidate and
baseline image digests, VM architecture, HAOS/Core/Supervisor versions, and
results before testing.

## Private installation fixture

Build and verify the candidate image from the PR commit. Keep the complete
native amd64 and arm64 CI evidence and read-only release-validation result.
Transfer the verified image to a registry reachable only from the VM. Use an
immutable image digest, not a moving tag. Generate a local App fixture with:

```sh
python3 tests/prepare_haos_fixture.py \
  --image 'VM_REGISTRY/access-pages@sha256:CANDIDATE_DIGEST' \
  --output /tmp/access-pages-candidate
```

The fixture copies only the App metadata, icon, logo, and enforced AppArmor
profile. Its Dockerfile inherits the prebuilt image by digest, with no source
overlay. Install it through the VM's local Apps directory. The `image:` setting
is omitted so Supervisor builds that one-line Dockerfile. Do not publish the
fixture or alter the public App Store repository. For an upgrade test, first
make the same local App fixture from production `main` metadata and the signed
production image digest, then replace its files with the candidate fixture and
upgrade the *same* local App. Keep the production App on the owner's real Home
Assistant system separate and untouched.

## VM and network prerequisites

- One disposable amd64 HAOS VM with sufficient disk for two images and a cold
  backup, administrator access to Supervisor and the HAOS host, and a harmless
  `input_boolean` or equivalent test entity.
- An isolated LayerV test account for the upgrade test. Fresh local-only setup
  must run separately without a LayerV account.
- A bridged or otherwise routed private interface, a permitted guest client,
  and a client from a disallowed source network. Record the actual source IP
  seen by the App; Docker/Supervisor NAT must not bypass the configured CIDRs.
- TCP 8443 mapped only inside the test LAN. No internet port forward or public
  reverse proxy. The dedicated `accesspages-dev.duckdns.org` account token must
  be entered securely on the VM; keep it out of logs and test artifacts.

## Acceptance sequence

1. On the baseline fixture, create a LayerV page and active/revoked grants.
   Map guest TCP 8443. Upgrade the same App to the candidate. Verify pages,
   grants, admin authentication, and LayerV guest access persist. LayerV is
   labeled Recommended and requires no local listener; probe the mapped port
   from a guest device and inspect the process/socket list to confirm it is
   closed.
2. On a fresh fixture without a LayerV account, choose local-only mode. Enter
   the dedicated hostname, VM private IPv4, permitted source CIDRs, host port,
   ACME contact, and token. Confirm DuckDNS A equals the private IP, AAAA is
   absent, DNS-01 TXT appears during issuance, staging precedes production,
   and a normal browser trusts the final certificate for the hostname.
3. Confirm Supervisor maps the selected host port to container 8443. Inspect
   enforced AppArmor status, process UIDs (provisioner 2109, listener 2110),
   token/TLS file access, and denied shell/namespace execution. Test the guest
   URL from both permitted and disallowed source networks; inspect the source
   IP at the container boundary if results differ from the configured CIDRs.
4. With the harmless HA entity, create an invitation, retrieve it again until
   **Finish sharing**, and verify it remains usable afterward. Test one-time
   and reusable grants, normal expiration, explicit revocation of a live
   session, and denial of an unauthorized action. Confirm the guest port never
   serves the admin UI or general Home Assistant UI.
5. Force a controlled DNS mismatch using a different private A or unwanted
   AAAA record and verify that both new and already connected protected
   requests fail closed. Restore the correct records and verify access resumes
   only after fresh matching public DNS checks. Also test a temporary resolver
   outage against the hostname/IP-bound last-good verification.
6. Exercise a replacement production certificate on the disposable domain
   under ACME rate limits. Confirm the listener serves the renewed chain and
   existing invitations remain valid. Record whether the automatic renewal
   schedule itself was observed; do not claim that from a forced replacement.
7. Switch local-only to LayerV and back. Verify the transition revokes old
   grants/sessions, pauses schedules, prevents new broker dispatch after its
   denial barrier, and leaves the published guest port without a listener in
   LayerV mode. Restart the App and HAOS with a current grant in each mode;
   confirm authorized access persists across ordinary restarts.
8. Take a native **cold** backup, then revoke a grant and consume a one-time
   invitation. Restore the older backup on the disposable VM. Verify restored
   grants and sessions are denied, consumed invitations do not become usable,
   and fresh grants are required. Restore onto a second fresh installation if
   available and verify new installation-specific ACME/TLS keys are required.
   Record the documented limits for external snapshots or copies of both
   generation markers.

Keep logs and screenshots free of guest links, DuckDNS tokens, ACME keys, and
session cookies. A failed or unperformed VM step remains explicitly open; CI
does not substitute for Supervisor, AppArmor, network, or browser acceptance.
