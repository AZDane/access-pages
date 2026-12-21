# Guest improvements Item 2: incremental applicability review

Proposed review for PR #171; adoption remains subject to owner review and protected-branch checks.

The [candidate image run](https://github.com/AZDane/access-pages/actions/runs/50776677783) stopped at the exact application/runtime fingerprint. Both retained native inventories match the existing reviewed hashes byte for byte. Replacing only the candidate application's source hashes and AST import/call inventories with main (`e5fda80`) reproduces the existing pinned runtime hash on both architectures. All non-application observations, native binaries, library configurations and collectors therefore remain identical. AST-equivalent call formatting is preserved from the packaged Python version during the comparison.

Changed packaged sources: actions.py, ha.py, ha_broker.py, pages.py, server.py.

The cumulative candidate adds owner-approved climate preset/fan/swing and light color/color-temperature actions. Both preview and broker dispatch use the same bounded capability validation. Color actions map to Home Assistant turn_on only after separate permission checks; existing turn_on grants cannot carry color parameters. Unknown brightness remains unknown. New imports reference only the application helper functions in ha.py. There are no new SQL statements, XML parsers, native bridges, dynamic imports or execution.

The existing verifier passes against each retained image's evidence and publisher advisory records after this exact fingerprint update. Advisory fingerprints, dispositions, native hashes, collector hashes, controls, native dependency pins and the 2027-02-26 review deadline remain unchanged. This does not assert that a dependency has no vulnerabilities. Final-head CI must rebuild both architectures and pass every required check before merge.

Candidate runtime fingerprints:

- amd64: `cdb22621b01084a79215fb676a9d5b47e84450fbca4e5519e193244eb406a119`
- arm64: `8efeeb73b30ba10b9d13fb9e3ee27c4e2259701cc9cc8c57d5622b616b7e1a20`
