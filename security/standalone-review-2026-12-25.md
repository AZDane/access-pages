# Standalone Python 3.15.3 review

The standalone image now uses the official `python:3.15.3-alpine` index
`sha256:13776e2caf0d34b5e76aedb7cec8682d4912b694e2cfda15ec7391124c1d211b`.
This change does not replace the Home Assistant runtime image.
The CI standalone smoke check now requires Python 3.15.3 exactly. Historical
Trixie probes and dated reviews retain their original version references.

The installed HTTP and IMAP modules were compared byte for byte with the
corresponding files in CPython v3.15.3. Their original SHA-256 values are
`a7cbea0d057eb87747c590e88cbf8a24e2e35ca3bc26b99b69f21c91a0f1c857`
and `18b47ca17656420e36eeaddcfb172751a6b88478d5761a7b4d733c590a274de9`.
The vendor incorporates CVE-2026-103995, CVE-2026-115559 and GH-161104.
The manifest now requires those exact vendor bytes before applying any patch.

The unmodified image still fails the HTTP length-consistency observation.
CVE-2026-147483 therefore remains an exact, hash-checked backport of upstream
commit `095a8c223edea836e093e11c96bbc324a8e73ad8`. Its resulting HTTP module
hash is `3fb24aa27018252f986a06f1269b8c8d237d502f6607299efb86d48b136382d5`.
Review expiry remains February 26, 2027; scanner thresholds are unchanged.

Local validation passed 53 focused security tests, an amd64 standalone image
build, the packaged runtime advisory gate, and the pinned upstream HTTP/IMAP
regression suites. CI must additionally pass all required checks and both
architecture package builds before merge. The Home Assistant applicability
policy changes only the hash of the shared backport helper; its reviewed
runtime and native inventories remain unchanged.
