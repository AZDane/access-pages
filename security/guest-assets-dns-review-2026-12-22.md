# Guest asset and DNS diagnostic review, 22 December 2026

This review covers preview 0.1.192 image evidence from GitHub Actions
run 51131577543, compared with the successful published baseline from run 50927902462.
Both architecture inventories were compared field by field before updating
`packaging/minimal/applicability.json`.

The only changed control file is `Dockerfile.ha-app`: `COPY static ./static`
in the Go build stage supplies actual guest assets to the new regression test.
It does not add files, packages, permissions or capabilities to the final image.

The only changed Python application file is `/usr/local/bin/local_provisioner.py`.
Its new imports are `datetime` and `ipaddress`; unused `sys` was removed.
New calls format UTC timestamps, normalize observed DNS IP addresses, and emit
explicit diagnostic fields around existing updates and certificate operations.
No XML, dynamic import, native-library consumer or privilege path was added.

The only changed native inventory field is the SHA-256 of
`/usr/local/bin/access-pages-guest-endpoint`. The source change adds four
required public static assets to the explicit allowlist. All other native
entries, dependencies, symbols and metadata are identical to the baseline.
The regression test requests actual guest dependencies through the endpoint
and retains rejection checks for owner scripts.

The remaining runtime fields, installed libraries, qURL identity, TLS settings,
glibc provenance and native consumers are unchanged. Collector hashes,
advisory decisions, review deadlines and enforcement rules are unchanged.
The separate publisher closure review documents the Python advisory update.

Reviewed image identities:

- amd64: `sha256:2e77bc319641f81472bebc1908cd46b90d20ccdfe74e1e5d177e0b3eb8c23338`
- arm64: `sha256:5e993a623ccec089e3804f4f086192fb34f0f9d5ada6cd5fd815a6dfb00d83e2`

## Publisher closure records

For the records below, a normalized comparison against the published baseline
found only status `unfixed` becoming `fixed` and the named fixed version added
to the Chainguard and Wolfi ranges. Package, CVE, severity, scope and all other
normalized fields are unchanged. Current raw records are retained under
`tests/fixtures/publisher-2026-12-22/`; the primary record URL is
`https://advisories.cgr.dev/chainguard/v3/osv/<ID>.json`.

The installed glibc remains 2.44-r38, with exact source and native evidence
required. Existing Python applicability restrictions remain enforced; this
review does not replace them with an inference from a version number.
Only these closed IDs leave the expected-open watch list. The collector now
explicitly fetches every applicability-policy record even when OSV omits it,
and the verifier still requires its exact reviewed fingerprint.

| Architecture | ID | CVE | Publisher fixed version | Reviewed fingerprint |
| --- | --- | --- | --- | --- |
| amd64 | CGA-fg25-xqx2-4xhv | CVE-2026-19552 | 3.15.3_git20261218-r0 | 525040d04cfb5091c949efd3e27f2bbf716e8b81aefabccf012dc43459974e47 |
| amd64 | CGA-j2fc-7pmf-m8vx | CVE-2026-146837 | 2.44-r38 | 2adf450f03140075dc0deaaa22ba8bf579a528bc07696a0807e89264eb2091f9 |
| amd64 | CGA-mj98-xvc8-76m8 | CVE-2026-16052 | 3.15.2_git20261204-r0 | e1295494651228479a0f28058d48c2fc6fde9b5d1afcc9ce6db2154f39d48a33 |
| amd64 | CGA-mx57-2j7q-2rhp | CVE-2026-145112 | 2.44-r37 | 802b2c2eecf4bb5728748dfd6fcd234d5b050187518aa856c7b2d944762d3e91 |
| amd64 | CGA-q5f8-h633-w9r7 | CVE-2026-146837 | 2.44-r38 | 08dc0355bf2c8da6cf463f865e9cfcfcb5fae15898ae2b517acb060109f7634e |
| amd64 | CGA-qr4r-229h-87g5 | CVE-2026-145112 | 2.44-r37 | 9bd95a13cc26915af96256823857ef6035c413f9b061390656553aefe317c47c |
| amd64 | CGA-xhm5-5mwj-gpg9 | CVE-2026-145112 | 2.44-r37 | f09f239cb01336edd84dcda8e88197f93e2a98e1065e4a2a7bdd7c96d025acb8 |
| amd64 | CGA-xmhc-x696-2775 | CVE-2026-146837 | 2.44-r38 | 8351131259696cd1091e9898032686c36a713adfd26ca20ebbe8a288fefbfd62 |
| arm64 | CGA-6m32-3xmq-q2fw | CVE-2026-145112 | 2.44-r37 | 612f1ac04698052fa3ca9554c4b79255bbfe966cfaa683aa917d00296679faa8 |
| arm64 | CGA-74hh-3h7m-hwp2 | CVE-2026-19552 | 3.15.3_git20261218-r0 | 4d8d78c4c50885e302404772cf604c1a06ec166077fcc3e310e7eed72dc37129 |
| arm64 | CGA-8w8c-h2fm-635f | CVE-2026-145112 | 2.44-r37 | ee5bac47c22d07551fcecc8cb2f08f23f39a11c12bc8b903475bd293968e3e0a |
| arm64 | CGA-9m3c-7g25-798x | CVE-2026-16052 | 3.15.2_git20261204-r0 | 6e306fe80d3c2056070e000ccefe0936e3c8397c938685da0132f889ad4a2195 |
| arm64 | CGA-h638-88cj-g268 | CVE-2026-145112 | 2.44-r37 | 39ee145dc371065bfd7ce3d1fc235751665932ed65aa628cd3f4fa2f4dde5046 |
| arm64 | CGA-m62m-76qq-qxqh | CVE-2026-146837 | 2.44-r38 | 1c6c2cc26edd860f2b77381d66f953baa9c76a0939ffd70cdbd27dda596fb2a7 |
| arm64 | CGA-qhpf-j4c6-m43f | CVE-2026-146837 | 2.44-r38 | fb148d23caf6bd4799703ebb35fd07c60cf82f8189154c86e8a593f50a51cd9f |
| arm64 | CGA-w692-fvpv-j2jv | CVE-2026-146837 | 2.44-r38 | f60dcbc01a4c8be9431cb23800c56888ca42209f8c6913f12fb0fe99d89b14d9 |

## Publication remains blocked

The retained OSV results also contain a new, unresolved SQLite finding,
CVE-2026-152923 / GHSA-fv2q-r7jf-cppj. The matching records are
CGA-v77q-hrc9-ccv8 (amd64 sqlite), CGA-q8r4-w6px-5j89 (arm64 sqlite),
and CGA-wq6r-2g26-jrf9 (arm64 sqlite-libs). These are not covered by this
incremental review and remain unresolved in the release gate. No exclusion
or new applicability decision has been added. A dependency remediation or
separate evidence-backed assessment is required before publication.

Upstream advisory: https://github.com/advisories/GHSA-fv2q-r7jf-cppj
