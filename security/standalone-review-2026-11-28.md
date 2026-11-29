# Standalone Alpine backport review — November 28, 2026

The maintainer approved renewing the standalone assessment on this evidence,
subject to native production packaging and image-bound verification. The
manifest review is dated November 28 and now expires exclusively at February 26,
2027 00:00 UTC under the approved 90-day policy. This review does not approve
promoting an image before the full native gates pass.

The official `python:3.15.2-alpine` and `python:3.15-alpine` tags both resolve to
index `sha256:0f9552bb28711333da16915ec146f5e6bb44a7fdac9ced15dc17c2e0206346dd`.
Its amd64 manifest is `sha256:a943ed02f4e22d024d2b4fc5083619497dfb9bc1c64c193861f3bc6d3074f5b1`;
arm64 is `sha256:4e2ab0675612ba77cc94ed8d3522d1c7c1ec5c521bc4db61c6e3d00a011841f9`.
No official `3.15.3-alpine` tag was available. The base digest and all three
existing standalone patch inputs remain unchanged from the previous review.

The cached standalone amd64 image
`sha256:c1601a59b7f53731bccc86cc818545021baa5b69d6ef0cf607b60a22a32640f6`
passed the current 15-check HTTP/IMAP defect gate and the exact pinned upstream
suite (396 tests, 5 skips). The upstream log SHA-256 is
`e715e977c9bdbd09cea7ff29b0e5efff7ae821bc9cc56e1a709edbdc1f907822`.

For arm64, the official base was pulled by the index digest. A temporary,
network-isolated review container replayed each standalone manifest patch with
the repository's `apply_diff`, verifying every patch, before and after SHA-256
and exact target path. The resulting local-only test image was
`sha256:0ed33fafc5bc016b59d474e21db516dc92b39b3b3110a0c4dacb592f4385f191`.
Its final `http.client` SHA-256 was
`c83a8f3c0dcc873c1b22dcb83ff376df7a520e23b40533a276387fd7a2063246`;
`imaplib` was `18b47ca17656420e36eeaddcfb172751a6b88478d5761a7b4d733c590a274de9`.
The test image passed all 15 defect checks and the same upstream suite
(396 tests, 5 skips) under a local static QEMU arm64 emulator. The probe ran
without network access on a read-only container with all capabilities dropped
and no new privileges. The upstream log SHA-256 is
`7e00aea1a3057f1ef78fcd3bbd02ccfc95feacabf8f1f066a02599bdb8a888f0`.
The upstream CPython test archive and IMAP test file matched the pinned SHA-256
values in `tests/check_upstream_python.sh` before execution.

These checks confirm the unchanged Alpine base and exact patches behave as
expected on amd64 and emulated arm64. The arm64 test image contains the patched
Python modules, not a complete production application build. The amd64 image is
a cached earlier build. Native architecture package builds, full confinement
checks and image-bound production gates remain necessary before promotion.
