# Production security maintenance policy

Every production build retains unfiltered Trivy and publisher reports and fresh
image-bound evidence from native amd64 and arm64 jobs. The gate blocks missing
or stale evidence, changed reviewed application/runtime/native inputs, new
unassessed publisher advisories, and new unassessed HIGH/CRITICAL scanner
findings. Approved applicability and exact-backport decisions remain bounded to
the verified technical assumptions. A material advisory change (affected
package/range, fix, exploit conditions, impact, or unknown field) requires a new
assessment immediately. Timestamps, references and scanner scoring metadata
that do not change severity or technical scope do not renew or invalidate a
review. Ambiguous changes fail closed.

The owner reviews unchanged accepted risks at most every 90 days. The current
November 28, 2026 assessments expire exclusively on February 26, 2027 at
00:00 UTC. This calendar policy change was approved for the already reviewed
production v0.1.166 scope; it is not a new vulnerability disposition. The
weekly alert starts 14 days before expiry. Prefer an official vendor fixed
runtime; remove each custom backport only after native defect probes and
upstream tests establish that the installed vendor module fixes it. The
production native package jobs provide the required evidence once per
architecture; duplicate candidate builds have been removed.
The existing weekly Dependabot schedule proposes Docker base, GitHub Actions,
and browser dependency updates; each proposal must pass the same native gates.

The December 10, 2026 publisher feed reassessment adds bounded application-path
decisions for three newly reported Expat/libstdc++ CVEs and records SQLite's
new fixed-version event. The exact-image review timestamp advances to December
10; the February 26 deadline and all runtime, native, scanner, and control
checks remain unchanged. See `minimal-applicability-review.txt` for the
retained CI evidence, affected code paths, and remaining library exposure.

## Historical reviews

One unfiltered Trivy vulnerability report per architecture is retained for 90
days. The hardened image uses `minimal_advisories.py` for the combined scanner,
publisher, backport and applicability decision. `check_vulnerabilities.py` and
its Debian baseline remain as historical policy for the older runtime.
Image secret/configuration checks and repository/history checks remain separate.
No finding is deleted, hidden, or assigned a lower severity by this policy.

## Candidate runtime refresh (2026-12-19)

The [qURL 4.11.0 review](qurl-4.11.0-review.md) retires the 4.2.0 decisions.
The [qURL 4.11.2 review](qurl-4.11.2-review.md) verifies the subsequent
controller-recovery update and preserves the bounded runtime assessments.
All HIGH and CRITICAL scanner findings block the candidate. The
[runtime review](minimal-applicability-review.txt) covers the signed Chainguard
refresh and distinguishes unchanged application-path decisions from upstream
fixes in the installed packages. The February 26 deadline stays in effect.
Both native container jobs must reproduce the inventories and behavior.

## Production runtime refresh in PR #109 (2026-11-28)

The merged maintenance PR pins a newer official Chainguard Python runtime. Its
vendor-fixed HTTP module replaces the hardened HTTP backport after exact-file,
defect-probe and upstream regression checks on native amd64 and arm64. The IMAP
backport remains necessary. Current OSV and publisher records yield 52 runtime
advisories and 20 CVEs on each architecture: one exact IMAP backport, 16
previously bounded application-path decisions, and three new glibc decisions.
Six older bounded decisions and the HTTP backport are retired by verified
publisher fixed events and installed versions. The complete unfiltered scan
and publisher evidence remain separate. The maintainer approved the 19 bounded
runtime dispositions and three qURL component-absence dispositions for the
exact reviewed application, runtime, binaries, and confinement scope. The
applicability review was dated November 28. Its current deadline is February 26,
2027 at 00:00 UTC under the approved 90-day policy. This is not a patch claim for the
still vulnerable components. See `minimal-applicability-review.txt` and PR
#109's retained native artifacts for the technical evidence and limitations.
The official `python:3.15.2-alpine` and `python:3.15-alpine` tags still resolve
to the pinned standalone digest; 3.15.3 is not published. The three exact
standalone patch inputs and outputs were replayed against that official arm64
base in a local-only test image. Its 15 defect probes and pinned upstream suite
passed under QEMU (396 tests, 5 skips); a cached amd64 standalone image passed
the same tests. This test-only replay does not satisfy the native production
package gate. The maintainer approved renewal of the standalone assessment,
dated November 28 and now expiring exclusively at February 26, 2027 00:00 UTC, subject
to successful native production packaging and image-bound verification. See
`standalone-review-2026-11-28.md` for identities, hashes, procedure and limits.

## Hardened release candidate (2026-11-19)

PR #100 proposes the evaluated Chainguard runtime for version 0.1.164. Both
native jobs and the read-only release workflow retain the full Trivy inventory,
original publisher records, exact installed-module probes and applicability
evidence. Two Python defects are patched; fourteen other runtime CVEs have
bounded component-absent or unreachable assessments, not vendor fixes. qURL's
three findings have separate exact-binary package-absence evidence. All reviews
expire at 2026-11-26 00:00 UTC and changed source, binaries, advisory scope or
missing/stale evidence blocks publication. See `minimal-applicability-review.txt`
and `../docs/hardened-runtime-qurl420-review.txt` for the evidence and limits.

The production and evaluation Dockerfiles use the same runtime instructions.
The release publisher recollects official advisory and inventory evidence for
both immutable retained images before any registry write. The standalone Alpine
image uses the same upstream Python hunks with its own exact manifest; both
architectures must pass the defect and upstream compatibility suites.

The historical Debian assessments below describe the earlier image. They do not
waive findings in the hardened image and their deadlines have not been extended.

## Scanner metadata review (2026-11-17)

CI [run 44170631266](https://github.com/AZDane/access-pages/actions/runs/44170631266)
blocked both architectures after Trivy added Bitnami CVSS v4 metadata to
SQLite CVE-2026-119373, CVE-2026-119374 and CVE-2026-119379. Comparison with
the last passing [main run 44017877141](https://github.com/AZDane/access-pages/actions/runs/44017877141)
shows the only fingerprinted advisory change is an additional score of 8.5
and vector `CVSS:4.0/AV:L/AC:L/AT:N/PR:N/UI:P/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N`.
The Red Hat v3 score/vector remains present; package, version, HIGH severity,
description, fix information, CWE, source and primary URL are unchanged.

Both retained architecture probes match the existing application hashes,
SQLite binary hashes, version, constant-SQL schema evidence and session-binding
evidence. The additional local-input scoring does not introduce an application
path to FTS5 or session changesets. The current Debian descriptions still
require [FTS5 prefix queries](https://security-tracker.debian.org/tracker/CVE-2026-119373),
[corrupted FTS5 indexes](https://security-tracker.debian.org/tracker/CVE-2026-119374),
or [crafted session changesets](https://security-tracker.debian.org/tracker/CVE-2026-119379).
Those paths remain excluded by the existing bounded assessments below. The
native SQLite library remains affected.

Only the three exact advisory fingerprints and this document's control hash
are updated. Existing review dates and the November 26 expiry are retained.
No scanner filter, severity, binary/source/property pin, reachability probe,
or branch protection is relaxed. Fresh native packaged validation, including
mandatory AppArmor enforcement on amd64, is still required before merging.

## Python base image reassessment (2026-11-17)

PR [#94](https://github.com/AZDane/access-pages/pull/94) updates the pinned
Python 3.15.2 Alpine and Trixie images without changing the Python version.
The App runtime moves from Trixie index `197f6622a70b` to `65a65fc7b30b`.
The runtime-pin check correctly blocked the candidate until this review.

Both native architecture artifacts from candidate
[run 44175369098](https://github.com/AZDane/access-pages/actions/runs/44175369098)
were compared with passing main
[run 44175190287](https://github.com/AZDane/access-pages/actions/runs/44175190287).
All 359 scanned package entries have the same names and versions. Every
fingerprinted advisory field is unchanged, including severity, fix information,
CVSS and description. Both scans retain 46 HIGH, zero CRITICAL, 94 MEDIUM,
64 LOW and 18 UNKNOWN findings; no finding is filtered or downgraded.

The complete per-architecture reachability probes are identical: packaged
application hashes, SQLite and qURL binary hashes, the 187 constant SQL calls
and schemas, SQLite session-binding evidence, and linked JOSE/OIDC and HTML
function inventories. The existing policy accepts each candidate report with
its own image-bound evidence. Image identities and report hashes differ as
expected for the rebuilt images; evidence from main is not reused as candidate
evidence. Application code, confinement and permission-repair controls are
unchanged.

Update only the reviewed runtime pin and this document's control hash. Preserve
all dispositions, binary/source/property/advisory pins, review dates and the
November 26 expiry. Fresh native packaged checks on both architectures,
mandatory amd64 AppArmor enforcement, standalone stable-Python smoke checks
and release-image validation remain required before merging this update.

## Bounded unreachable dispositions

The existing baseline now also accepts `unreachable`. Each record contains an
exact CVE, package/version, scanner-target/advisory fingerprints, both supported
architectures' binary SHA-256 values, reproducible properties, technical evidence,
an accountable owner, review date, UTC expiry and invalidation conditions.
Expiry is exclusive at midnight UTC and cannot exceed 30 days after review.
`component_absent` and `mitigated` retain their previous behavior: an available
fix blocks them. Only an exact, current, reproduced `unreachable` assessment may
cover an available upstream fix. Unknown or changed HIGH/CRITICAL findings block.

`image_evidence.py` hashes the retained OCI graph, relates its index, architecture
manifest and configuration digests to the original scan, and runs
`verify_unreachable.py` inside that exact local image without networking. The
checker binds the resulting evidence to the complete report and architecture.
Binary, application-source, probe, confinement or advisory changes require
reassessment. Merely copying an old evidence JSON to another build does not work.

AZDane owns the policy. A baseline change is proposed in an ordinary feature PR;
the owner adopts it by reviewing and merging that PR through existing checks.
The technical review date records the investigation, not independent human
approval. This is owner-controlled risk acceptance, not independent security
review. An owner who controls code and workflow settings can change the policy.
There is no second manifest, external reviewer service or approval infrastructure.

The approved *properties* are reused only while their exact inputs remain valid;
every image gets fresh evidence and an artifact identity. This deliberately avoids
manual approval of every rebuilt image digest. Updating a dependency is not an
automatic renewal, and refreshing dates without repeating evidence is prohibited.

### SQLite CVE-2026-119373

Affected library: Debian `libsqlite3-0` `3.46.1-7+deb13u2`, SQLite 3.46.1.
The library includes FTS5; this assessment does not claim the library is fixed.
The upstream reproducer requires an FTS5 virtual table with `detail=none`,
negative rowids and a prefix `MATCH` query:
https://sqlite.org/bugs/info/2026-08-04T08:49:27Z

All 187 SQL calls in `activity.py`, `verification.py`, `guest_resources.py`,
`upstream_cleanup.py`, `layerv_broker.py` and `schedules.py` use constant SQL. Values are bound
as parameters. There is no FTS table, MATCH query, extension loading or database
deserialization. The probe executes the declared CREATE statements with the
packaged SQLite and records every schema. It rejects new/dynamic SQL and changes
to the reviewed schemas. The reviewed schedule v3 migration additionally renames
and drops its old occurrence table after copying records, in statement order.
All packaged Python modules and the runner are hashed.

Guest HTTP inputs are values, not SQL or uploaded database files. Session,
activity and cleanup stores are owned by their dedicated services; the runner's
descriptor-based permission repair and packaged permission/isolation tests remain
mandatory. The application does not offer a guest database-import endpoint.
The scope is remote application inputs and databases created by Access Pages.
Arbitrary malicious database replacement, untrusted backups, privileged local
compromise, added SQLite consumers or new search/import features invalidate this
assessment. This is not a claim that an arbitrary restored database is safe.

### qURL / go-jose CVE-2026-116587

Affected module: `github.com/go-jose/go-jose/v4` `v4.1.4`, embedded in official
qURL 3.6.0. The upstream fix is 4.1.6:
https://github.com/go-jose/go-jose/security/advisories/GHSA-mgcc-cww5-fp2q

Both official release archives were independently downloaded and verified against
the Dockerfile's SHA-256 pins. The resulting executable hashes are recorded in
the baseline. Both ELF Go function tables contain only go-jose initialization
and JSON helpers and go-oidc initialization. Neither contains JSONWebKey parsing,
RSA JWK construction, ParseSigned/ParseEncrypted, or the OIDC verifier. The probe
requires the exact binaries, a complete recognizable function table and this
exact linked-function inventory; absence of a plain text string is not the test.

Access Pages uses `qurl login`, externally supervised `daemon run`, publication
and deletion (`guest_resources.py`). The integrated FRP client uses admission
tokens; the server-side OIDC verifier is not linked into these shipped binaries.
Module inventory alone cannot establish reachability of an eliminated parser.
The two bundled architecture SBOMs additionally report the same module; they are
retained with explicit target matching, not removed to reduce scan counts.

This assessment cannot transfer to a newer qURL binary, changed CLI operations,
new linked JOSE/OIDC functions or changed vulnerability characteristics. Prefer
a supported official fixed release when available; never rebuild qURL locally.

## Home Assistant compatibility reassessment (2026-11-04, America/Phoenix)

The compatibility change modifies four fingerprinted modules: `ha.py`,
`ha_broker.py`, `actions.py`, and `server.py`. Review of their changes confirms
that they add fixed HA metadata templates, entity-feature validation, narrowed
guest action serialization, and preservation of explicit read-only page grants.
They introduce no SQL consumer, uploaded database, SQLite extension, database
deserialization, or qURL operation. Metadata remains JSON over the existing HA
transport; naming is separate from authorization. New actions require explicit
page policy, and the broker retains its final grant/deadline checks after the
new live-state read.

The unchanged reachability probe reproduces all 115 constant SQL calls and the
five consumer schemas. The container bases, bundled binary pins, confinement,
SQL consumers, runner, and reachability probe are unchanged. Only these four
application hashes and this evidence-document hash are refreshed. Existing
advisory decisions, binary fingerprints, review dates, and expiration dates are
not renewed or relaxed. CI must still produce fresh image-bound evidence and
pass native packaged tests on both architectures before the PR is mergeable.
See [compatibility validation](../docs/home-assistant-compatibility.md) for the
real-Core test scope and outstanding HAOS acceptance limits.

## PR #68 restore repair reassessment (2026-11-04, America/Phoenix)

The guest-session startup repair changes the runner's reviewed source hash.
The retained amd64 and arm64 evidence from
[Security run 41954946349](https://github.com/AZDane/access-pages/actions/runs/41954946349)
was compared with the baseline: only `homeassistant-app/app_runner.py` differs.
Both SQLite and qURL binary hashes, all 115 constant SQL calls and schemas,
the JOSE/OIDC linked-function inventory, advisory fingerprints, and confinement
remain identical to the reviewed inputs.

The runner now uses the existing descriptor-based permission repair for the
broker-private session tree before starting services. It neither changes SQL
nor introduces a database import endpoint or new qURL operation. It preserves
database bytes, refuses symlinks and special files, and restores directory
0700/file 0600 ownership to UID/GID 2102. The packaged permission probe checks
restored SQLite contents, broker read/write access, and denied guest access
using the actual service IDs. Arbitrary malicious database replacement and
untrusted backups remain outside the assessment above.

The runner hash is updated after this reassessment; existing review dates and
the November 26 UTC expiry are unchanged. Fresh image-bound evidence and native
packaged tests are still required for both architectures.

The same CI scan also found the newly available
[APT fix for CVE-2026-109518](https://security-tracker.debian.org/tracker/CVE-2026-109518).
The runtime explicitly upgrades only `apt` and `libapt-pkg7.0` from 3.0.3 to
3.0.4, and the packaged probe enforces that minimum. This is a package fix,
with no new vulnerability disposition or scanner exclusion.

## Dependency remediation reassessment (2026-11-09, America/Phoenix)

The unmodified main scan [42678630300](https://github.com/AZDane/access-pages/actions/runs/42678630300)
reported two new SQLite findings, two zlib findings, and an x/net finding.
The runtime now installs Debian's fixed zlib1g
`1:1.3.dfsg+really1.3.1-1+deb13u1` and both the build and packaged probe enforce
that minimum. This fixes [CVE-2026-76844 and CVE-2026-85091](https://security-tracker.debian.org/tracker/CVE-2026-76844)
without a disposition. The runtime base, SQLite and qURL binaries are unchanged.

### SQLite CVE-2026-119374 and CVE-2026-119379

Debian's [FTS5 advisory](https://security-tracker.debian.org/tracker/CVE-2026-119374)
and [session advisory](https://security-tracker.debian.org/tracker/CVE-2026-119379)
list the shipped Trixie package as affected with no stable fix. Mixing in sid's
SQLite would change the supported runtime and is not used as a remediation.

CVE-2026-119374 requires a corrupted FTS5 index and FTS5 secure-delete processing.
The existing packaged probe reproduces all 115 constant SQL calls and schemas:
none creates an FTS virtual table or accepts SQL. CVE-2026-119379 requires calling
`sqlite3changeset_apply()` with an attacker-controlled session changeset. Access
Pages uses Python's stdlib sqlite3 binding, which exposes no session/changeset
API. Review of all packaged Python modules found no ctypes, cffi, APSW, native
session call, changeset import, dynamic native loader or uploaded-database path.
The new probe records the absence of a session/changeset binding and rejects
native bridge imports; exact application hashes bind the remaining source review.
This does not claim the SQLite library lacks the affected native code.

Both decisions retain the existing SQLite binary hashes and schema fingerprint,
add exact scanner-advisory fingerprints, and expire November 26 UTC. They cover
remote application inputs and service-owned databases only. Malicious database
replacement, untrusted backups, a new SQLite consumer, binding, native bridge or
import feature invalidates them. Packaged isolation and permission tests remain
required on both architectures.

### qURL x/net/html CVE-2026-78661

[GO-2026-6860](https://pkg.go.dev/vuln/GO-2026-6860) identifies the HTML parser's
Parse/ParseFragment entry points and quadratic text-node coalescing before
x/net v0.62.0. This is not a finding in x/net's HTTP transport. The affected module
is in the downloaded qURL binary and its two retained architecture SBOMs, not the
stdlib-only guest-endpoint module compiled by our Go builder.

Both official qURL 3.6.0 archives were downloaded again and matched their
Dockerfile checksums. Their binaries match the existing baseline hashes. Parsing
the ELF Go function tables found 46,060 functions on amd64 and 45,494 on arm64,
with no `golang.org/x/net/html` function, wrapper or type symbol. The probe now
requires that empty inventory in addition to the existing complete-function-table
checks and exact binary hashes. No affected parser is linked into these exact
artifacts; a missing arbitrary string alone is not accepted as evidence.

The latest official release inspected, qURL 3.7.1, still lists x/net v0.61.0 in
its published amd64 SBOM, so it does not supply the upstream fix. Keep the reviewed
official binaries rather than rebuilding qURL. Prefer an official fixed release
when available. Preserve all three scanner targets and their exact advisory
fingerprints. New binary bytes, linked HTML code, changed advisory characteristics
or expiry invalidate the assessment. This new disposition expires November 26 UTC.

The reachability probe and this document were reassessed and their control hashes
updated. Existing application hashes, binary hashes, dispositions and expiry dates
are unchanged. Every candidate must reproduce fresh image-bound evidence; the
previous CI evidence is only the investigation input, never a substitute for it.

## qURL lifetime default reassessment (2026-11-12, America/Phoenix)

The 30-day default changes three fingerprinted modules: `config.py`,
`layerv_broker.py`, and `homeassistant-app/app_runner.py`. Their only changes
replace the omitted-setting fallback of 3 days with 30 days. Explicit limits,
duration validation, grant deadlines, admission-duration bounds, SQL statements,
database schemas, SQLite bindings, qURL operations, and confinement are unchanged.

Both retained native architecture artifacts from
[Security run 43301606782](https://github.com/AZDane/access-pages/actions/runs/43301606782)
reproduce the existing binary, schema, binding, linked-function, and advisory
properties. Their packaged source fingerprints differ only for those three
modules and match the reviewed source bytes. Rechecking both complete reports
with these three updated hashes passes the existing policy. Refresh only those
source hashes and this evidence-document hash; do not renew or relax advisory
decisions, review dates, expiration dates, or binary fingerprints. CI must still
produce fresh image-bound evidence and pass packaged tests for both architectures.

## Release flow

Prepare the next numeric beta version in `homeassistant-app/config.yaml`, the
Dockerfile default and changelog. Pull requests changing the release path run it
without registry login, publication or signing. Native amd64 and ARM64 Security
jobs retain the same packaged regression coverage; release ARM64 execution uses
QEMU on the single release runner.

The release runner retains both final-version images in Docker's containerd image
store with SBOM/provenance attestations. Both scans, reachability evidence and
packaged tests must pass before any registry write. `publish_validated.py`
rechecks policy/expiry and both immutable test identities before pushing. It
pushes the retained indices without rebuilding or `docker push --platform`,
verifies their registry digests, verifies the merged index's exact image and
attestation children, then signs the versioned index. Stable-release `latest`
updates happen last; GitHub prereleases do not update `latest`.

Registry updates are not atomic across tags. A network/signing failure after
validation can leave some validated version tags present, but a failed security
or packaged test cannot publish an image. A published GitHub release is the
existing trigger; its Git tag alone is not proof an installable image exists.
Report a release complete only after image signing and the existing byte-for-byte
App Store repository synchronization in AGENTS.md. No private staging is needed.

Before beta publication, record native CI, the release dry run, failure-path tests
and live acceptance results. Synthetic tests do not replace real LayerV enrollment,
external guest admission/revocation, SMTP verification or Home Assistant restore
acceptance. Do not call an untested live workflow beta-ready.

### Scheduled invitations reassessment — 2026-11-14

App 0.1.152 adds `schedules.py` as a sixth SQLite consumer. Review covers all
147 constant SQL calls and the new schedules, occurrences, schedule_meta and
work-index schema. Guest inputs cannot select SQL or upload databases; all
schedule administration requires the existing admin authentication. The database,
outbox recipient/link material, and authorization permit are in Admin's private
0700 directory with 0600 files. The packaged probe checks guest denial and Admin
write access after permission repair. This is not a safe-import claim for
untrusted backups or malicious database replacement.

Creation journals precede remote calls; unknown outcomes retire broker-owned
resources, and SMTP retries reuse one invitation. Restore recovery removes
scheduled local grants before starting guests. The permit is excluded from HA
cold backups; manual copies must omit it. Timezone support adds read-only access
to `/usr/share/zoneinfo`, not executable access or a new native bridge.

The schema probe, source fingerprints, and AppArmor fingerprint are updated to
this reviewed implementation. No FTS tables, MATCH queries, dynamic SQL, extension
loading, session/changeset binding, ctypes/cffi/APSW bridge, or database-upload
path was added. Existing qURL and SQLite binary fingerprints, advisory evidence,
and the November 26 review deadline remain mandatory. Both architectures still
must reproduce the evidence and pass native packaged checks before publication.

### Schedule form timezone list — 2026-11-14

App 0.1.153 adds the installed IANA timezone names to the authenticated schedule
listing for the owner's selector. The route's reviewed source hash is refreshed;
this uses the existing read-only timezone data and introduces no SQL, schema,
permission, native-library or guest-route changes. Existing vulnerability
assessment scope, binary fingerprints and expiry dates remain unchanged.

### Guest identities and retained timelines (0.1.154)

The six SQLite consumers now contain 173 reviewed constant SQL calls. The
schedule store adds page-scoped guest identities and a transactionally migrated
guest association; the activity store adds a metadata-only association table and
a first-visit flag. Timeline queries use bound page/guest/window/cursor parameters,
fixed CTEs and UNION ALL, with bounded results. They do not grant access or expose
invitation links. Retention deletes expired activity and retired schedule metadata;
cleanup work is retained until local denial and durable upstream handoff.

These changes add no FTS, virtual table, MATCH, uploaded database, extension, native
bridge, or session/changeset interface. The packaged schema evidence is refreshed
for these tables and indexes. Binary pins, confinement, advisory assessments and
the existing review deadline remain unchanged. Migration, identity isolation,
pagination, cleanup outages, and once-only first-login behavior have focused tests;
the packaged probe also verifies timeline associations under the shipped runtime.

### Guest-wide revocation (0.1.155)

The six SQLite consumers now contain 178 reviewed constant SQL calls. Five new
statements atomically verify a page-scoped guest, pause that guest's non-deleted
schedules, and journal cancellation of all its outstanding occurrences, including
those on deleted schedules. The authenticated owner route holds the page lock
through local denial; the existing worker retains remote cleanup for retry. The
queries bind guest/page identifiers and introduce no new tables, SQL consumers,
FTS, virtual tables, extensions, native bridges, or session/changeset APIs.

Source and SQL-call evidence fingerprints are refreshed. Runtime binaries,
confinement, advisory scope and the November 26 review deadline are unchanged.
Tests cover authentication, cross-page and same-contact isolation, pending email,
multiple schedules, deleted schedules, retries, and retained history.


### Distinct revoked schedule state (0.1.156)

The same 178 constant SQL calls now persist a distinct revoked status and include
it in retired schedule retention. No SQL calls, tables, permissions, native APIs,
or binaries are added. Revocation still journals cancellation and denies access
under the existing page lock; paused schedules are preserved on upgrade. Source
hashes are refreshed, while schema evidence, binary fingerprints, confinement,
advisory scope and the November 26 review deadline remain unchanged. Regression
tests cover restart persistence, explicit resumption, cleanup outages, retention,
and separation from intentionally paused guests.


### Advance invitations and qURL 4.2.0 (2026-11-14)

The official signed 4.2.0 release replaces 3.6.0 because new resource publication
requires the public name supported by `publish --name`. Both architecture archives
and their retained SPDX inventories were verified against the signed checksums.
The new binaries embed go-jose 4.1.6, fixing the earlier 4.1.4 finding. Both ELF Go
function inventories were inspected again: neither links the x/net/html parser,
although x/net 0.61.0 remains in module inventories and CVE-2026-78661 remains
visible in the unfiltered report. Exact new binaries and advisory fingerprints
are bound to that bounded unreachable assessment; the November 26 expiry is not
extended. CLI protocol 6, native enrollment, sealed-key storage, external daemon
supervision and ownership checks remain covered by packaging tests.

The 187 SQL calls remain constant, with bound values. Schedule migration adds
send time and revision and rebuilds the occurrence uniqueness constraint. The
probe reproduces the reviewed rename/drop migration in order and inventories
the resulting schemas. There are no new FTS consumers, extension loaders, native
bridges, imported databases or guest-controlled SQL. Local start/end admission
checks and synchronous cancellation cleanup do not expand confinement. Updated
source and control hashes require fresh evidence from each final image.
