# CVE-2026-107784 applicability review — 2026-12-01 UTC

## Trigger and scope

The amd64 and arm64 package jobs for the compact-card UI PR encountered new
Chainguard advisories `CGA-jjww-mr4f-fg9r` and `CGA-774g-5r8p-9pcr`,
respectively. Both identify `CVE-2026-107784` in `python-3.15`. The existing
vendor-advisory gate stopped both jobs. This review is a separate change to
the exact-image applicability policy; it does not change the UI PR or disable
any check.

The [Python security announcement](https://mail.python.org/archives/list/security-announce@python.org/thread/ANUOLPP6MFFJ45RT6XG2BRGZPFHMGDAS/)
and [CPython issue](https://github.com/python/cpython/issues/161323) describe a
`tarfile` extraction-filter escape that depends on **Windows drive-relative
paths** such as `C:foo`. Under Windows path handling, extraction to a relative
destination may write to the drive's current directory. The issue's example
reproduces the failure by replacing `os.path` with `ntpath`. The upstream
classification is Windows-specific. The [GitHub advisory](https://github.com/advisories/GHSA-jgcj-v5rv-rwh7)
likewise describes the affected behavior as Windows-only.

## Applicability decision

The App's two promoted architectures are Linux/amd64 and Linux/arm64.
`security/image_evidence.py` rejects an OCI image whose config `os` is not
`linux`, and the package check runs the Python probe with `--platform
linux/<architecture>`. Their image-bound runtime and native inventories are pinned separately in
`packaging/minimal/applicability.json`, and the package gate verifies both
before using this decision. Linux POSIX path handling treats the colon in
`C:foo` as an ordinary filename character; it has no per-drive current
directory. The reported Windows escape is therefore unreachable in either
shipped image. This is a platform-specific reachability decision, **not** a
claim that Python's affected code has been patched.

The policy now names both exact publisher records and fingerprints their
material scope. It retains the existing review deadline of 2027-02-26 UTC;
the review date records this new assessment. Changes to either publisher
record's affected package, platform, or exploit conditions must fail the
fingerprint check and prompt reassessment. A future Windows build would also
require a new platform review; none is supported by this repository's image
pipeline.

| Architecture | Publisher record | Reviewed scope SHA-256 |
| --- | --- | --- |
| amd64 | [CGA-jjww-mr4f-fg9r](https://advisories.cgr.dev/chainguard/v3/osv/CGA-jjww-mr4f-fg9r.json) | `e453ea105eae63bf16150ac3241e8b96c9b78e7081733b32baccdb32e590e9a2` |
| arm64 | [CGA-774g-5r8p-9pcr](https://advisories.cgr.dev/chainguard/v3/osv/CGA-774g-5r8p-9pcr.json) | `d141c8e5d255abcc0b3f5ee35a339adf8a282cb462fad448b13cc6cadbd5bd29` |

## Review gate

The advisory gate still requires fresh publisher records, both exact
architecture images, the pinned runtime/native observations, source-control
hashes, backport evidence, qURL review, and no other unresolved findings. The
two new records must appear with their reviewed fingerprints. Final-head CI
must pass the complete package, vulnerability, AppArmor, and container checks
before this decision can be merged. This assessment does not grant an
exception for other advisories or extend the review deadline.
