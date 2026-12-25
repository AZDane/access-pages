Python fixes for the Home Assistant image, 19 December 2026

The pinned Chainguard Python 3.15.3 runtime contains the required HTTP and
IMAP changes. No patch is applied to this runtime. The installer checks the
two vendor file hashes and records the manifest. The separate standalone
Alpine image preserves its three existing CPython changes and appends the
CVE-2026-147483 fix under its own manifest. Keep the shared patch files for
that build. See security/standalone-review-2026-12-19.md for the independently
reproduced defect and unchanged review deadline.

The network-free installed-library checks and upstream suites are required
on both native architectures. The hardened evidence check also requires
consistent duplicate and comma-separated Content-Length handling; the common
runtime gate now requires that behavior for the standalone image too. It binds
the exact files, runtime results, image, platform, publisher fingerprints
and review deadline. Raw advisories remain visible. The review expires on
26 February 2027 at 00:00 UTC.

Upstream changes

CVE-2026-103995 and the optional whitespace follow-up
https://github.com/python/cpython/commit/5b9e3d044764cf59329fb8147177f54a88d1fb49

CVE-2026-115559, IMAP STARTTLS
https://github.com/python/cpython/commit/2f0e294d85c905691e360586ebd1d1f7e7a1f5df
https://github.com/python/cpython/pull/161761

CVE-2026-147483, conflicting Content-Length values
https://github.com/python/cpython/commit/095a8c223edea836e093e11c96bbc324a8e73ad8
