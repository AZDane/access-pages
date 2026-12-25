# Debian build-stage refresh — 25 December 2026

Refresh PR #119 against current main, preserving its requested
`debian:bookworm-slim` index `e67eeead736ff7bbe258ef088bff683635c561b1fcfefad0806c1df4ab49ce0e`.
The current recipe has three Debian stages: qurl-amd64, qurl-arm64, and timezone.
All three now use the same reviewed index instead of leaving the newer qURL
stages on the earlier `734a72b...` pin.

These are build stages, not the final Chainguard runtime. The qURL stages fetch
the same signed 4.11.2 archives; signature/checksum verification and final
architecture-specific executable SHA-256 assertions remain required. The
timezone stage fetches the same tzdata-2026.6 wheel, checked by the unchanged
prepare.py hash. Debian packages, shell, curl and other build tools are not
copied into the final image. Go builder pins, final runtime pin, application
sources, confinement, dependency modules and guest behavior are unchanged.

Resolve the obsolete November policy conflicts by retaining current main's
complete applicability policy and security history, then change only the
Dockerfile control fingerprint. Do not transplant the old runtime/native or
publisher pins from #119. Current image inventories and all review deadlines
remain mandatory. Both actual native package jobs and release-image validation
must reproduce those inventories and pass the full gates before merging.

Initial CI encountered HTTP 503 responses and a repeatable 90-second timeout
while the 35 MB upstream Python test archive was still downloading. Give that
archive 300 seconds per attempt, with a bounded retry window. Its URL, commit,
SHA-256, test execution and pass/fail gates remain unchanged.
