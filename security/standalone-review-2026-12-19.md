# Standalone HTTP correction — 19 December 2026

Independent review of native ARM64 evidence from Security run 50506924363
found `http_length_consistency: false` in the standalone image. The supplied
patch enforced that observation only in the hardened vendor-fix assessment;
the shared runtime gate still allowed the standalone image to pass. This is
the conflicting Content-Length behavior fixed by CVE-2026-147483, independently
reproduced in the local standalone AMD64 image. The strengthened gate rejects
that old image with exactly `http.content_length_consistency` failing.

Preserve the existing Alpine base digest and all three existing patch files,
their ordering and their exact before/after fingerprints. Append the complete
HTTP-module hunk from CPython's 3.15 fix
[`095a8c223edea836e093e11c96bbc324a8e73ad8`](https://github.com/python/cpython/commit/095a8c223edea836e093e11c96bbc324a8e73ad8).
It applies without fuzzy context to the already-patched standalone module:

| Input | SHA-256 |
| --- | --- |
| Before HTTP module | `c83a8f3c0dcc873c1b22dcb83ff376df7a520e23b40533a276387fd7a2063246` |
| Exact upstream patch | `16f0d59d23e58555dd1a11e5889b6565429413c963eedbd0de76b12affae7330` |
| After HTTP module | `b488e321e081962ef7b7d43cfd384aaa22caf94db2569e032afacb7f62ee2a86` |

The common gate now requires a genuine boolean result and blocks missing,
false or malformed Content-Length evidence on both architectures and both
runtime variants. The upstream HTTP suite is updated to the same fixed
revision; its only differences from the prior suite are the two new tests
for conflicting and redundant Content-Length values. These complement the
direct comma-separated and repeated-header behavior probe.

The new patch is reviewed on December 19. The February 26, 2027 deadline is
unchanged; the review date is explicitly updated, not the expiry. The shared
backport installer's hardened control fingerprint changes only because its
closed standalone patch set gains this one CVE. Hardened runtime/native
inventory pins, vendor module hashes and vulnerability decisions are unchanged.
This is the independently justified standalone correction permitted by the
task, rather than a base-image or patch-series replacement.
