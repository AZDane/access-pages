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
