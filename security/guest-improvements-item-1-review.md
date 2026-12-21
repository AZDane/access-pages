# Guest improvements Item 1: incremental applicability review

Proposed review for PR #170; adoption remains subject to owner review and protected-branch checks.

The [candidate image run](https://github.com/AZDane/access-pages/actions/runs/50774394818) stopped at the exact application/runtime fingerprint. Both retained native inventories match the existing reviewed hashes byte for byte. Replacing only the candidate application's source hashes and AST import/call inventories with main (`e5fda80`) reproduces the existing pinned runtime hash on both architectures. All non-application observations, native binaries, library configurations and collectors therefore remain identical. AST-equivalent call formatting is preserved from the packaged Python version during the comparison.

Changed packaged sources: ha_broker.py, pages.py, server.py.

The new bounded layout fields are validated in pages.py and copied into guest projections in server.py and ha_broker.py. No imports, authorization routes, SQL, native calls or command dispatch changes are introduced.

The existing verifier passes against each retained image's evidence and publisher advisory records after this exact fingerprint update. Advisory fingerprints, dispositions, native hashes, collector hashes, controls, native dependency pins and the 2027-02-26 review deadline remain unchanged. This does not assert that a dependency has no vulnerabilities. Final-head CI must rebuild both architectures and pass every required check before merge.

Candidate runtime fingerprints:

- amd64: `b51486e7833871892c956a83d2c6ac507479fca963e245b6f1c7e03d014660a4`
- arm64: `1a632a34c6bda01f0de607fa4bf9ca034d41e2ccaf2914df443d555a4bf39895`
