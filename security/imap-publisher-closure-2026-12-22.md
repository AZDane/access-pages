# Publisher closure reassessment, 22 December 2026

The publisher closed the existing Python IMAP finding after the runtime fix
had already been verified in the pinned production image. This review changes
advisory metadata only; it changes no runtime code, base image, package,
installed-module hash, regression probe, review deadline or enforcement rule.

Primary publisher records:

- https://advisories.cgr.dev/chainguard/v3/osv/CGA-m8px-jh69-pj3g.json (amd64)
- https://advisories.cgr.dev/chainguard/v3/osv/CGA-6xgj-68hx-crr2.json (arm64)

Compared current records against the retained `publisher-advisories.json` from
successful Preview publication run 50927902462, artifact
`release-security-50927902462-1`. After the existing metadata normalization,
the only differences on both architectures are the component status changing
from unfixed to fixed and the addition of fixed version
`3.15.2_git20261204-r0` to the Chainguard and Wolfi affected ranges.
The CVE (CVE-2026-115559), package, architecture, component identity, severity
and other scope fields are unchanged. Raw current records are retained under
`tests/fixtures/publisher-2026-12-22/`.

Reviewed fingerprints:

| Architecture | Previous scope | Closed scope |
| --- | --- | --- |
| amd64 | baf0fc34ebcd61992cc8281c8db4e9ea111675f95479179abf867793b2e5a1b1 | f52dd8d8f8eb4b6870b5085ec0b283d74d4573c18204eb9f69c189ecba3c8e81 |
| arm64 | 57de2dd138cb9571d7eb590c1a2326c80875d2b04e3fa253d7010c284e1165f6 | be2f98a53379de246875fcd83b4e329f0185a778fc2b3e8bceecc6a15c9a7f9b |

The pinned runtime is Python 3.15.3. Its IMAP module must still match
`dfeb79a229189a75fc14c9d22bc544f3930dd48dd7543508d57c32b3b8a0305e`,
and each architecture must still pass the fresh image-bound runtime checks
and upstream suites. Run 51129437235 retained passing ARM64 runtime evidence
and 398 upstream Python tests (five skips); its subsequent failure was the
unreviewed publisher fingerprint, not the installed-library gate.

Remove only these two closed records from the list of expected *open* OSV
findings. `PATCHED_IDS` continues to require fetching, retaining and verifying
both original publisher records even when OSV no longer returns them. Accept
only the exact previously reviewed and newly reviewed closure fingerprints;
other scope changes still fail. The regression test exercises both retained
states and rejects an unreviewed fixed version on both architectures.
