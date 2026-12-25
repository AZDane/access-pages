# qURL 4.11.2 recovery review — 19 December 2026

This candidate follows the merged [4.11.0 review](qurl-runtime-independent-review.md).
It upgrades only the signed qURL release and its version-bound integration and
evidence. The application version, runtime base, standalone patches, advisory
classifications and **2027-02-26 00:00 UTC** review deadline are unchanged.

## Official artifacts and dependency changes

The official [4.11.2 release](https://github.com/layervai/qurl-integrations/releases/tag/v4.11.2)
checksum manifest verifies with Sigstore against
`https://github.com/layervai/qurl-integrations/.github/workflows/release-please.yml@refs/heads/main`
and GitHub Actions' OIDC issuer. Manifest SHA-256:
`6ba3ef84809d211323035ea6648099dd042df268178207cc46fcb2917beb7905`.
The committed unmodified SPDX files and archives match its signed checksums.

| Architecture | Archive SHA-256 | Executable SHA-256 |
| --- | --- | --- |
| amd64 | `bb1f7bf6cf13ce4327cf99f699118a0644a72df9889b6d0f79d80d5af4013512` | `f377ca9f9ffffe6995124b9bf6e2ae96c476f742d2b846244f4a8dac646274e5` |
| arm64 | `44fd17d2a0c7f08948ac6c5382d48d45c026b0c92bfcdbe8724fbf0673599a85` | `19ea3c57810312d30bff14e17331a8584106fa25d7e208356cff8c31e240b250` |

Of the 89 inventoried modules, only Connector changes from 0.14.12 to 0.14.13
and the CLI source advances to
`v1.8.1-0.20261219090131-893c572fcac3`. Go remains 1.27.5, x/net remains
0.64.0 and qurl-go remains 0.32.0. The two updated modules' license texts
are byte-identical to those already retained; their paths and notices now
identify the new versions. Both archive licenses are also unchanged.

## Behavioral and compatibility review

The [complete CLI diff](https://github.com/layervai/qurl-integrations/compare/v4.11.0...v4.11.2)
contains two fixes plus release metadata. The daemon changes shared-connection
keepalive from 10 seconds to three and selects a three-second stale-control
recovery grace. The [Connector diff](https://github.com/layervai/qurl-connector/compare/v0.14.12...v0.14.13)
adds that per-factory setting, rejects negative values and preserves the
25-second default for other callers. Previously visible routes that remain
missing past the grace period trigger fresh admission. Shorter detection
increases keepalive frequency and can cause earlier readmission during
transient losses; it does not reset persisted enrollment.

The CLI consumer recognizes the exact built-in or branded missing-tunnel
response, with bounded reads and a timeout. It does not retry an ordinary
origin 404. Before obtaining a grant, it retries only direct readiness
refusals 52005/52028, at most three times with bounded jitter and cancellation.
It preserves the original link for policy checks on each attempt. Permission,
verification, overload and ambiguous errors remain terminal. This consumer
retry is not a retry feature for the browser-based Access Pages guest UI;
the daemon recovery change is the directly relevant publishing improvement.

No CLI argument, daemon protocol, enrollment schema, storage path, wrapping-key
handoff, resource identity or external-supervision implementation changes in
these diffs. qurl-go and Connector's persisted-state implementation are unchanged.
The broker still requires protocol 6, the exact pinned CLI version, correct mode
and owned PID. Tests explicitly reject an old 4.11.0 daemon. AppArmor rules are
unchanged; only their version comment changes.

## Validation and evidence boundaries

Local verification includes the updated signed-artifact verifier for both
architectures; a real AMD64 candidate build; real per-share/single-session
startup, restart, signal, ownership and lifetime-lock probes; and race-enabled
upstream tests for keepalive, readiness retry/cancellation, missing-route 404
classification, per-factory recovery grace, forced controller loss followed by
fresh admission, and cold/warm enrollment with synthetic protocol fixtures.
These passed without production credentials or external test traffic.

The actual AMD64 runtime/native observations differ from the previous native
CI evidence only in `/app/guest_resources.py`, the qURL digest and function
count, and the qURL native-file digest. All other 143 native files, imports,
consumer closures and runtime library/configuration observations are unchanged.
Expected ARM64 fingerprints are derived from the same reviewed source change
and the verified signed ARM64 executable. They are expectations, not fresh
image evidence: native CI must reproduce their exact bytes before promotion.
The full source, image, scanner, publisher and packaged application gates remain
required on the final commit, including native builds on both architectures.

The nine existing applicability assessments remain bounded assessments, not
newly patched libraries. No scanner exclusion, severity reduction, advisory
fingerprint change or deadline extension is introduced. Live production tunnel
acceptance and a real installation upgrade remain separate release prerequisites.
This review does not authorize merging this candidate or publishing a release.
