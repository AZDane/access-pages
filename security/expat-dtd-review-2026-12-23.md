# Bounded libexpat applicability review — Preview 0.1.198

CVE-2026-154165 / GHSA-fc85-fwhq-fx96 was published during this release's
validation. The publisher reports an out-of-bounds write when libexpat parses
external DTDs and parameter entities. This is not a patched-library claim.

Sources:
- https://github.com/advisories/GHSA-fc85-fwhq-fx96
- https://github.com/libexpat/libexpat/pull/1575
- https://advisories.cgr.dev/chainguard/v3/osv/CGA-mc7p-cj9w-hx64.json
- https://advisories.cgr.dev/chainguard/v3/osv/CGA-w9jp-4wm8-65wh.json

The exact final-image evidence retained by Security run 51352567042 covers 35
application source files and 144 ELF records on each architecture. Both pass
verify_expat_consumers unchanged: no application XML parser imports, no dynamic
import/eval paths, and pyexpat is the sole native libexpat consumer. The Python
stdlib binding is present but unused by this application's reviewed paths. The
existing source/native fingerprints and rejection tests remain mandatory. A new
XML consumer or changed image requires reassessment; do not carry this decision
to arbitrary images or Home Assistant Core.

Add only these two exact publisher records to the reviewed set. Do not filter raw
findings, suppress the CVE, loosen consumer checks, change native fingerprints or
extend review deadlines. The negative XML/dynamic-import/native-consumer tests
must continue to fail closed, and both actual image gates must pass again.

| Architecture | Publisher record | Semantic fingerprint |
| --- | --- | --- |
| amd64 | `CGA-mc7p-cj9w-hx64` | `032c7f8e934098b01ee311f219c82f9d57983b3861d548aa0692d89ea530f9f9` |
| arm64 | `CGA-w9jp-4wm8-65wh` | `33ab31e92696cbcd18ebbca89b1b34b590d02c8da94be22078a0c4fec066e170` |

## 0.1.202 publisher severity reassessment

The 0.1.202 release gate stopped when the publisher added this CVSS vector to
both records:
`CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:N/VI:L/VA:H/SC:N/SI:N/SA:N`.
Comparing the retained 0.1.200 amd64 and 0.1.198 arm64 records with Security run
51487208018 and the live publisher records confirms that this is the only
semantic change. Package ranges, component identity and upstream identifiers
are identical. The vector describes a network attack without authentication
or user interaction; it does not remove the XML-parsing prerequisite described
by GHSA-fc85-fwhq-fx96.

Reverified both exact images from run 51487208018 using the existing runtime,
native inventory and application consumer checks. Both pass unchanged, including
the absence of application XML parsing and dynamic imports. This remains an
unreachable-component assessment, not a fixed-library claim. The 36 advisory
scope, applicability and evidence tests pass, including fail-closed checks for
changed conditions and new XML consumers.

Only the two reviewed advisory fingerprints change. No gate, raw finding,
consumer check, image fingerprint or review deadline is relaxed. CI and release
publication must reproduce all checks for the final commit.

| Architecture | Updated semantic fingerprint |
| --- | --- |
| amd64 | `b4d080e2b48f63a520be63534c45d2d1b04d4ad91502336c8e2d804722daca13` |
| arm64 | `df3c1914f4fbc6c77c9a7d6beec4f8b620ec584968235eec3fcf0513b77b2f5a` |
