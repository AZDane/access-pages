# qURL 4.11.0 migration, 19 December 2026

Access Pages uses the official Linux archives from
[LayerV 4.11.0](https://github.com/layervai/qurl-integrations/releases/tag/v4.11.0).
The previous signed Access Pages image embedded 4.2.0. LayerV also publishes an
OCI image, but its binaries differ from the release archives. The archives
have matching upstream SPDX documents. The build pins each archive by SHA-256
and checks the extracted executable before packaging. Run
`bash packaging/minimal/verify-qurl.sh /tmp/qurl-evidence` from the repository
root to independently verify the release signer, checksum file, archives,
licenses, inventories and expected executable hashes.

The signed manifests and binaries contain Connector 0.14.12, Go 1.27.5 and
x/net 0.64.0. Trivy 0.76.1 found no vulnerabilities in either executable or
the two SPDX files in the isolated scan. The old 4.2.0 advisory dispositions
are retired. No finding is subtracted from the HIGH/CRITICAL count. Require
both inventories and check module versions against the executable, including
the root module's different release-tag and source-commit representations.

The broker checks daemon protocol 6, exact CLI version, mode and child PID.
Existing external supervision and enrollment state are preserved. Old daemon
versions must fail readiness. Local checks covered the CLI options, source
contract, both architectures' inventories and the broker unit tests. The local
worker denied Unix sockets. Require the real daemon probe, restart and lock
tests and native image evidence in CI before publishing. Live enrollment was
not exercised.

The expected inventories use the reviewed PR 165 native executable identities
for the unchanged guest endpoint and lego, and the new signed qURL hashes.
CI independently reconstructs the complete inventories and rejects drift.
