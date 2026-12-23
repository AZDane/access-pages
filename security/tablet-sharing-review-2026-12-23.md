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
