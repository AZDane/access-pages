# Tablet sharing and pending-invitation review

Preview 0.1.199 retains the one-time tablet setup secret and ten-minute expiry.
Native sharing transfers the existing setup URL; no new short-code protocol,
permanent URL credential, listener or permission is introduced.

Sharing routes require owner authorization, a page-scoped enabled tablet
schedule, local mode, a fresh active projection, its accepted occurrence and
a matching current grant. They reuse the projection URL; they never mint grants
or extend dates. Email uses configured TLS SMTP and includes local reachability.
Neither Wi-Fi data nor tablet credentials are returned. Sharing responses are
no-store. Email audit records contain only page/schedule identifiers and method.

Pending-invitation metadata is local-only, checked against the existing transport,
DNS/certificate gates, current saved grant, exact bootstrap secret and future
start before expiry. Only start epoch and supported language are returned; no
session, control data or owner information. The guest service accepts that
response only for bootstrap and renders an escaped, no-store waiting page.
All session, verification, view and action paths still use the time-bounded
current-grant check. LayerV behavior is unchanged.

Tests cover early retries followed by successful one-time admission, wrong
secret/page/mode and expiry, sharing authentication and lifecycle restrictions,
unchanged grant records after email, and browser QR/download/email/expiry UI.
Physical Apple sharing sheets and AirDrop still require device testing.

## Retained image review

Publication run 51369089195 and ARM64 package run 51369910819 retained actual
image inventories. Comparison with the preceding 0.1.198 evidence identifies
exactly four changed Python files: guest_service.py, ha_broker.py,
schedule_routes.py and wall_tablet.py. Added imports/calls implement timestamp
formatting, HTML escaping, existing localized email delivery and the scoped
sharing lookup. No new SQL, dynamic import, XML parser or native bridge is added.
The existing 194-call SQLite review and all glibc/Expat consumer guards pass.

All non-application runtime observations and all 144 native file records are
unchanged on each architecture. Only the two runtime inventory fingerprints are
updated. The complete verifier passes against the actual images and publisher
records with no change to checks, decisions, deadlines or collector identities.

| Architecture | Reviewed runtime.json | Unchanged native.json |
| --- | --- | --- |
| amd64 | `d80edcb215d50f70077c1a543ddb048b8128ab5d80d185bf2f29f9547b0f54e7` | `346aaebb5a8c939c829e573ebd16390643f35079d843d091748ee273969181ff` |
| arm64 | `9c607e0fd5ad2c4e100367b3da6e41b92e33fe316ea0bcbf509ba0f04434aa2b` | `846c474ee116c1b280832d75c4e69c5f1ff02ea95575378632db4ccad7a56e39` |
