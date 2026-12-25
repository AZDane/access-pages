# SQLite FTS5 applicability review — 22 December 2026

CVE-2026-152923 / GHSA-fv2q-r7jf-cppj affects an exhausted FTS5 cursor
passed to an auxiliary function. SQLite upstream fixes that condition in
`ext/fts5/fts5_main.c` at commit
[3504ed01978e059f6cdc1610d91e6ce77b59cd2b](https://github.com/sqlite/sqlite/commit/3504ed01978e059f6cdc1610d91e6ce77b59cd2b)
(Fossil c4b3ee0d699a02c2e4018d2880bb57eafb68418aa2ca33a1873bebc2e02bc7f5).
The [advisory](https://github.com/advisories/GHSA-fv2q-r7jf-cppj)
and upstream change both identify the FTS5 auxiliary-function path.

This is a bounded **unreachable application path** assessment, not a claim
that the shipped SQLite 3.55.0 is patched or that FTS5 is compiled out.
Do not reuse it for arbitrary SQL, imported databases or another application.

## Exact application scope

Reviewed Preview 0.1.194 against the two Preview image inventories retained by run
51131577543 and the source hashes in their applicability runtime records.
The image identities are listed in guest-assets-dns-review-2026-12-22.md.
All 35 packaged Python sources match this checkout byte for byte. SQL calls
exist only in seven modules, with the following counts:

| Module | Constant SQL calls |
| --- | ---: |
| activity.py | 27 |
| verification.py | 25 |
| guest_resources.py | 56 |
| upstream_cleanup.py | 6 |
| layerv_broker.py | 7 |
| schedules.py | 69 |
| wall_tablet.py | 4 |

All 194 SQL statements are literal strings. Guest and owner values are bound
as data rather than executable SQL. The application creates ordinary tables
and indexes; it does not create or query FTS virtual tables, call highlight,
snippet or bm25, attach external databases, deserialize databases or load
extensions. Database paths are application-owned state paths. Page imports
are configuration, not SQLite database or SQL imports. Database file tampering
by an already privileged host administrator is outside this guest input scope.

The additional tablet statements set synchronous mode, create the ordinary
`tablets` table, insert a consumed pairing/session record, and select its hashes.
All input values use placeholders. The broker supplies the fixed
`tablets.sqlite3` path beside its existing guest-session database; browser input
does not select a database file. Scheduling retains 69 literal SQL calls.

The complete native inventories show only the CPython `_sqlite3` binding
linked to libsqlite3. The SQLite CLI is absent. Python sources contain no
ctypes/cffi/apsw bridge. Native binaries, dependencies and source bytes remain
pinned separately; there is no newly allowed native caller.

## Enforced conditions

`security/sqlite_fts_review.py` compares every packaged Python source hash
against the checkout before inspecting its SQL. It rejects nonliteral SQL,
FTS/virtual-table/search expressions, extension loading, deserialization,
ATTACH, native bridges, changed per-module SQL counts, a SQLite CLI or a new
native library consumer. Its own source hash is a required policy control.
Tests cover each of these rejection paths, including source/evidence mismatch.

The existing exact image identity, complete runtime/native inventory hashes,
collector provenance, publisher fingerprint and review deadline checks remain
required. No CVE suppression, scanner filtering or deadline extension is used.
The original publisher findings remain in the retained evidence. These records
are explicitly fetched even if OSV later drops them:

- CGA-v77q-hrc9-ccv8: amd64 sqlite
- CGA-q8r4-w6px-5j89: arm64 sqlite
- CGA-wq6r-2g26-jrf9: arm64 sqlite-libs

Raw publisher records are retained in tests/fixtures/publisher-2026-12-22.
Any new publisher scope, application source, SQL consumer or native identity
requires reassessment. Review expires with the unchanged applicability policy.

This assessment must still pass on fresh native CI images and the final
release images. Local verification against retained evidence is not sufficient
to publish by itself.

## Additional amd64 publisher package record

Release run 51148234744 discovered CGA-9353-957v-cmhp for amd64
`sqlite-libs` 3.55.0-r0, the same CVE-2026-152923 / GHSA-fv2q-r7jf-cppj
FTS5 issue already assessed above. The record covers the Chainguard and Wolfi
x86_64 package identities, not a new vulnerability or library consumer.
Both complete amd64 runtime/native inventories are byte-for-byte identical to
the reviewed Preview inventories from run 51131577543. The exact SQLite
library, sole Python binding and all 194 constant SQL calls remain checked.
The raw record is retained and its full scope fingerprint is pinned;
unknown or changed records still stop publication.
