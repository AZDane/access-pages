# SQLite FTS5 applicability reassessment — 25 December 2026

Scheduled Security runs [51617911728](https://github.com/AZDane/access-pages/actions/runs/51617911728)
and [51809879777](https://github.com/AZDane/access-pages/actions/runs/51809879777)
stopped on four newly reported SQLite vulnerabilities. The publisher reports
both `sqlite` source-package and `sqlite-libs` records for each architecture.
All 16 current publisher records are retained in
`tests/fixtures/publisher-2026-12-25/` and pinned by semantic fingerprint.

## Scope of the four findings

| CVE | Required application path | Primary upstream evidence |
| --- | --- | --- |
| CVE-2026-154739 | FTS5 NEAR queries and position-list processing | [SQLite fix](https://github.com/sqlite/sqlite/commit/2f98790dd224128726c92a5771334d50fbab5f3a), [advisory](https://github.com/advisories/GHSA-p39x-cf59-8p6v) |
| CVE-2026-154740 | FTS5 prefix-index merging, including crafted indexes/databases | [SQLite fix](https://github.com/sqlite/sqlite/commit/2e21a28e8d6f579abceae3e995797a866e83356e), [advisory](https://github.com/advisories/GHSA-7hgg-ggrc-55cr) |
| CVE-2026-154741 | FTS5 auxiliary cursor callbacks and highlight functions | [SQLite fix](https://sqlite.org/src/info/e9fd3210bc), [advisory](https://github.com/advisories/GHSA-xqx2-9qfq-r79g) |
| CVE-2026-154742 | FTS5 secure-delete and vocabulary/index processing | [SQLite fix](https://github.com/sqlite/sqlite/commit/2e21a28e8d6f579abceae3e995797a866e83356e), [advisory](https://github.com/advisories/GHSA-xx68-7q25-qx4g) |

These are bounded unreachable-application-path decisions. The installed
SQLite 3.55.0 library is not claimed patched, and FTS5 is not claimed absent.
They do not apply to Home Assistant Core, arbitrary SQL, imported databases,
or an attacker who already controls the application's database files.

## Evidence and enforced conditions

Reviewed main `4f7216e265ed1168d0449f6d1e662f7956959c3c` against retained
AMD64 evidence from run 51617911728 and ARM64 evidence from run 51809879777.
Both `runtime.json` and `native.json` fingerprints exactly match the current
policy. Each inventory includes 35 packaged Python sources and 144 ELF files.
All packaged source hashes match the checkout. The unchanged
`verify_sqlite_fts` verifies all 194 SQL calls in seven modules: literal SQL,
ordinary tables, no FTS/virtual-table/search expressions, no database ATTACH,
deserialization or extension loading, and no ctypes/cffi/apsw bridge.
The sole native SQLite consumer remains the CPython binding; no SQLite CLI
is present. The earlier [SQL review](sqlite-fts5-review-2026-12-22.md) describes
the application-owned database paths and parameter binding.

The reviewed upstream changes are confined to FTS5. None supplies an alternate
path through the application's ordinary-table SQL. Existing checks reject a
changed source/native inventory or SQL consumer. Additional negative coverage
replaces an existing SQL statement with FTS creation, MATCH, highlight, and
fts5vocab statements while preserving call counts and rebinding source hashes;
the semantic checks must still reject every case.

The current publisher records were fetched independently from Chainguard after
OSV queries for both installed package names. The extra AMD64 library records
were not yet in the December 24 artifact, so all eight records per architecture
are included explicitly. Current records retain the same installed package
version and four upstream CVE identities. Unknown or changed records still
block promotion. Historical evidence was rechecked at its recorded collection
time; that is not a claim of a fresh build. Fresh native CI on the final commit
must reproduce the complete checks before merge.

No runtime/native fingerprints, collectors, SQL consumer checks, scanner
severity gates, raw findings, or review deadlines change. Expiry remains
February 26, 2027. The HIGH/CRITICAL scanner gate remains independent and may
block future builds even when an applicability decision exists.

## Transient upstream download failure

The December 25 AMD64 job also received HTTP 503 while downloading a pinned
CPython regression-test file. The three HTTPS downloads now permit three
bounded retries for transient curl failures. Their pinned commits, SHA-256
checks, installed-runtime execution and final failure behavior remain required.
