# Independent qURL and runtime review — 19 December 2026

The supplied bundle imported without rewriting commits. Its initial tree was
`1fa8d22bc5fb49751eded7568e33f7c47d5e04a8`, with PR #165's unchanged
`9069c51098633a2566598b781740541f142c5e4b` as the prerequisite. Neither this
review nor the draft PR authorizes a merge or release.

## Corrections and verification

Restore the runtime observation and decision copies in the publisher-advisory
evidence directory. Add a real single-session daemon startup/restart check
beside the existing per-share, lifetime-lock and signal-interruption probes.
Add both upstream glibc regression programs to the native package jobs. These
checks retain image-bound results and run against the installed libc, with
no application data or network access. A subsequent native artifact review
also identified and corrected a standalone HTTP defect; see the
[separate evidence and exact backport](standalone-review-2026-12-19.md).

Independent local checks passed all 664 application Python tests, the pinned
Go 1.27.5 race suite, and 391 upstream Python tests (five skips). The rebuilt
AMD64 image's complete runtime and 144-file native inventories exactly match
the proposed policy. All 110 retained license/notice files were compared
byte-for-byte with 89 corresponding Go module archives. The exact qURL MIT
license and both SPDX inventories match the signed upstream checksum list.

Cosign verified the LayerV release workflow identity and signed checksums,
both archive and executable hashes, and Chainguard's index, architecture
signatures and SPDX attestations. The latter subjects match the pinned
architecture manifests. They identify Python 3.15.3_git20261218-r0,
glibc 2.44-r38, SQLite 3.55.0-r0 and OpenSSL 4.0.4-r6.

## Installed fixes and provenance limit

The installed HTTP module is byte-identical to CPython commit
`095a8c223edea836e093e11c96bbc324a8e73ad8`. The installed IMAP module includes
the upstream STARTTLS buffer rejection and reset. Its entire file differs
from the development-branch fix because that branch also contains unrelated
APIs; the installed behavior and pinned upstream suites pass. The hardened
runtime requires no local IMAP patch. The standalone Alpine base and its three
pre-existing patches are preserved; one exact upstream HTTP fix is appended
after independently reproducing the defect. The common gate now enforces
Content-Length consistency for both variants. The expanded upstream suite
adds the two official HTTP regressions.

All three installed glibc SPDX documents bind their packages to recipe
`90dac8124b4045b40fd63e3cbd7ea5e506cd8d5b` and source
`ee48e27846ae649d15d995b2acd74449ee697138`. The downloaded source archive
matches SHA-256 `14689b4931e80c3a3a47a8b68b8ad269c919de8295a34cb53e981a376e0b24fc`.
Source inspection confirms both the allocation-cleanup and locale-validation
changes, not just NEWS entries. The recorded recipe lives in
`chainguard-dev/stereo`, which returned HTTP 404 through the available
connection. This review therefore relies on publisher-signed image/package
provenance for that recipe relationship; it does not claim an independent
recipe audit or reproducible glibc rebuild.

To check the installed implementation directly, compile the unmodified
upstream `tst-regexec-regs-free.c` and `tst-catopen-path-traversal.c` with the
documented test-support adapters. Both pass against the candidate AMD64 libc.
Both fail against the previous pinned base, respectively detecting the
double-free condition and accepted locale traversal. Every upstream test
condition runs, including positive controls, C-locale fallback and
NL_CAT_LOCALE. Native CI repeats these against both final architecture images.

The remaining application-path decisions do not claim vulnerable libraries
are patched. In particular, Expat remains installed but its only native
consumer is pyexpat, with no application XML or dynamic-import path; the C++
consumer and glibc symbol-closure checks remain enforced. Exact source,
native-file, configuration, collector and advisory fingerprints, freshness
and the February 26, 2027 deadline still bound these decisions. Every raw
HIGH/CRITICAL scanner record blocks promotion, without qURL exceptions.

## Upgrade compatibility

Compare upstream CLI 4.2.0 with 4.11.0, Connector 0.14.5 with 0.14.12 and
qurl-go 0.29.1 with 0.32.0. The SDK's `bootstrap.go` state schema and
`sealed_state.go` storage implementation are byte-identical. The Connector's
Linux local-key and state-store implementation is unchanged. New Windows
support and test changes do not alter the Linux wrapping-key interface.
The share registry retains version 2, with optional HTTPS trust fields.
Access Pages keeps the same state paths, wrapping-key descriptor, explicit
external supervision, connector identifiers and `--public` flag.

Protocol 6 and the exact CLI version/mode/PID are required for readiness.
Real offline probes confirm per-share and single-session startup and restart,
exclusive daemon ownership, bounded lock waiting, SIGINT shutdown, SIGTERM
child cleanup and preserved identity/registry bytes. Their synthetic sealed
state is deliberately not a live enrollment: source compatibility and these
probes cannot prove remote credential acceptance or a working public tunnel.

The used login/publish/delete/status flags and error-code meanings remain
compatible. New publication-setup error receipts still carry nonzero exit
codes, so Access Pages does not mistake them for success. Explicit upstream
credential recovery is additive and is not invoked automatically. Local
HTTPS-origin validation does not change the existing private Unix origins.
Managed-tunnel authentication changes in 4.11.0 are internal to the supported
upstream client; no application credential reset is required by the inspected
state contract.

Later releases 4.11.1 and 4.11.2 address tunnel readmission after controller
loss and temporary reservation refusal during controller drains. This branch
retains the requested 4.11.0 pin; those resilience fixes are a known limitation
for production adoption. No customer credentials, live public shares or
production connectors were used.

## Review sequence

PR #165's commits are already ancestors of this branch, but #165's own image
checks fail on the remaining qURL findings. Do not bypass those checks to
merge it first. After approval and passing checks, merge the combined PR #166,
then close #165 as superseded if GitHub has not already marked it merged.
Refresh and validate the independent README badge PR #164 against that
remediated main before merging it. If #165 instead becomes independently
green and is squash-merged first, transplant only the two supplied qURL/runtime
commits and subsequent corrections onto main, then rerun all checks.
