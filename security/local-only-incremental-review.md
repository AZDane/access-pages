# PR #108 incremental image review

This review extends the production v0.1.166 evidence only for the optional
local-only feature. It does not change the 19 approved bounded runtime CVE
dispositions, the three qURL component-absence dispositions, the retained IMAP
backport, or the February 26, 2027 UTC review deadline. The still vulnerable
components are not claimed to be patched. The updated exact source, control,
runtime, and native hashes in `packaging/minimal/applicability.json` require
fresh final-image verification on both architectures before promotion.

The initial native PR build and the green production-main build were compared
on amd64 and arm64. All 30 Wolfi package names and versions, all 52 publisher
records, every existing native ELF file, the Python TLS configuration, qURL
binary/functions and material qURL finding fingerprints were unchanged. The
feature adds three Python files (`guest_access`, the local listener and the
provisioner) and one static ELF (`lego`) with no dynamic dependencies or
undefined native symbols. The glibc consumer gate passes on both new native
inventories. The new Python calls do not select QUIC, DTLS, DANE, CMS/PKCS7,
AES-GCM-SIV, affected iconv encodings, native glob, `ssl.get_server_certificate`,
or cookie Morsel output. The listener uses ordinary TLS verification and the
provisioner uses HTTPS/DNS-01. These observations preserve the specific
application and native call-path assumptions behind the existing bounded
runtime dispositions; new call paths would invalidate their exact hashes.

The AppArmor changes allow only the added fixed executables, local guest data
tree, backup generation markers, and local route registry. Network families,
capabilities, and the existing deny checks are unchanged. The steady-state
token file is mode 0600 and owned by the provisioner UID; the listener
receives the certificate through its dedicated group. Real Supervisor/AppArmor enforcement and source
address behavior remain HAOS acceptance items.

The first lego v5.6.0 image scan found CVE-2026-128085 (OpenTelemetry trace,
MEDIUM) and GO-2026-5932 (`x/crypto/openpgp`, UNKNOWN) in its module inventory.
The official lego v5.8.1 source depends on OpenTelemetry trace v1.47.0 and
`x/crypto` v0.59.0, beyond both reported fix versions. Its pinned module is
verified through Go's checksum database; the built arm64 binary is static and
the pinned source retains `DUCKDNS_TOKEN_FILE` support. Native v5.8.1 scans
contain **zero lego findings** on both architectures. Each complete unfiltered
scan contains the same nine qURL findings as green production main (three
HIGH, six other severities), with no new or removed findings. The two lego
findings are vendor-fixed in this candidate; no new bounded disposition is
proposed.

The supporting native artifacts are retained by [security run 46216304684](https://github.com/AZDane/access-pages/actions/runs/46216304684). This run
stopped at the intended changed-control hash gate before the updated hashes
were adopted. A later final-head CI run must reproduce this evidence, pass
packaged probes and AppArmor checks, and pass read-only release validation.
This review does not claim live HAOS, DuckDNS, ACME, or guest-device acceptance.

## Packaged local-worker import correction — 2026-11-30 UTC

The HAOS candidate exposed that `app_runner.py` replaces the image environment
with a fixed allowlist when it launches child services. That allowlist omitted
the image's existing `PYTHONPATH=/app`, so the separately identified local
provisioner and listener could not import their immutable shared modules. The
correction adds only the fixed `/app` import root to that allowlist; it does not
inherit a caller-supplied path, change process identities, expose a credential,
alter LayerV behavior, add filesystem access, or expand AppArmor.

Security run [46338790846](https://github.com/AZDane/access-pages/actions/runs/46338790846)
rebuilt both native architectures and retained the fresh evidence before
stopping at the intended changed-control hash gate. Compared byte-for-byte with
the previous green run 46218298330, each `runtime.json` changed only the
`/usr/local/bin/app_runner.py` file hash; the recorded imports and calls were
unchanged, and both complete 144-entry native inventories were identical. The
new packaged probe starts both local workers from outside `/app` using the same
sanitized environment. Its source and the harness that invokes it are now
pinned as applicability controls. The existing review date and February 26,
2027 UTC deadline are unchanged; a new final-head run must reproduce both exact
runtime hashes and pass the probe under enforced AppArmor.

## Supervisor port-map correction — 2026-11-30 UTC

The live HAOS candidate exposed that Supervisor returns the App host-port map
under the `network` key of `/addons/self/info`; the runner was looking for the
nonexistent `ports` key and therefore kept the local listener closed even
though Supervisor had mapped container TCP 8443. The correction reads only the
existing `network["8443/tcp"]` value and retains the same type, range and
fail-closed checks. It does not change the listener, LayerV mode, process
identities, AppArmor, capabilities, filesystem access or credential handling.

Security run [46342768947](https://github.com/AZDane/access-pages/actions/runs/46342768947)
rebuilt both architectures and retained fresh evidence before stopping at the
intended changed-application hash gate. Compared with run 46338790846, each
`runtime.json` changed only the `/usr/local/bin/app_runner.py` file hash and
the recorded Supervisor lookup call from `ports` to `network`; the complete
native inventories remain byte-identical. The packaged suites and local-worker
probe passed on both architectures. The exact new runtime hashes are adopted
without changing the existing review date, dispositions, controls or February
26, 2027 UTC deadline; final-head CI must reproduce them and pass the complete
policy gate before promotion.

## Mode-transition recovery UI — 2026-11-30 UTC

The mode-transition correction replaces a fixed browser reload with a bounded
health poll that tolerates Home Assistant Ingress returning 401, 404 or 503
while Supervisor swaps the App upstream. The health response adds only the
already active guest-mode value so the browser can distinguish the old runtime
from the newly started target runtime. The UI also adds target-specific manual
port-map guidance and keeps the local HTTPS form collapsed until requested.

Security run [46386264330](https://github.com/AZDane/access-pages/actions/runs/46386264330)
rebuilt both architectures and emitted the fresh applicability fingerprints
before stopping at the intended changed-application hash gate. The repository
diff changes only `server.py` among the Python files collected as runtime source;
the new health field adds no import, call, parser, cryptographic primitive,
filesystem access, network destination or credential path. The static HTML,
CSS and JavaScript changes are browser presentation and restart recovery only.
Both complete 144-entry native inventories are byte-identical to the reviewed
baseline (`2b182938...` on amd64 and `cf1303ba...` on arm64), and all 396
packaged tests passed on both architectures before the policy check.

The exact new runtime hashes are adopted without changing the existing review
date, CVE dispositions, controls or February 26, 2027 UTC deadline. Final-head
CI must reproduce both hashes and pass the complete policy gate before merge.

## Local scheduled invitations — 2026-11-30 UTC

PR #115 extends the existing Admin-only scheduler to issue local HTTPS grants.
The local branch reads the already Admin-owned `local-guest-status.json` and
validated local hostname/port, waits for listener, DNS, and certificate health,
then constructs the same bootstrap path used by manual local invitations. The
existing scheduled start/end grant checks, page lock, durable occurrence journal,
SMTP retry, and local denial remain in force. Cancellation of local grants does
not call the LayerV broker. LayerV cleanup remains journaled when that broker is
unavailable after a mode switch; it cannot block a new local occurrence.

Native security run [46399165306](https://github.com/AZDane/access-pages/actions/runs/46399165306)
retained candidate evidence for both architectures before the expected
changed-application-hash rejection. Compared with passing `main` run
[46393609506](https://github.com/AZDane/access-pages/actions/runs/46393609506),
only `/app/schedules.py` and `/app/schedule_routes.py` differ among the 33
packaged Python application files. The runtime call inventory adds local config
and status-file reads, status lookup, and `schedule_mode`; it removes the direct
LayerV type check in the schedule route. It adds no affected cryptographic,
SQLite FTS/session, archive, native glob/iconv, or external-input parsing path
to the bounded runtime decisions. The status file is written by the existing
App runner with mode 0600 and is not a guest-controlled input. Both complete
144-entry native inventories are byte-identical to reviewed `main` (SHA-256
`2b182938e38d` on amd64 and `cf1303ba7b509` on arm64). Publisher advisory
records are byte-identical, and the nine unfiltered Trivy findings have the
same target, severity, and material fingerprints on each architecture.

The two exact candidate runtime hashes are adopted without changing the
existing dispositions, control hashes, November 28 review date, or February
26, 2027 UTC deadline. A final-head native build must reproduce both hashes,
pass packaged probes and AppArmor checks, and satisfy the complete policy gate
before merge. This review does not claim live local scheduling acceptance on
HAOS or SMTP delivery through an owner's installation.
