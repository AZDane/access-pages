# Wall Tablet guest workflow review — Preview 0.1.196

The backend changes are limited to admin.py, pages.py, schedule_routes.py,
server.py and wall_tablet.py. Enrollment now rejects a second authorization;
confirmed replacement performs one durable write under the page and access locks.
Broker reads reject legacy multi-tablet state until the owner reduces it to one.
No credential derivation, session cookie, pairing lifetime or guest capability
format changes. Existing broker freshness and action-time checks still apply.

Mode changes validate the full page and require explicit owner confirmation before
revoking enrollment, stopping schedules and durably revoking existing page grants.
Publish rollback reloads the post-revocation page so it cannot restore credentials.
Regular immediate invitations and email schedules are rejected on Wall Tablet pages.
Existing mixed Preview access remains visible through an owner review/revocation path.

The occupied-month endpoint is owner-only. It enumerates a bounded month plus the
existing maximum stay padding with the established occurrence/timezone/DST logic.
Already-issued windows remain visible when their source schedule changes. It does
not create invitations or change expiry. The QR presentation setting is returned
only in tablet cards and admin Preview; ordinary phones still receive no Wi-Fi data.

The added imports are the existing page validator, calendar helper and standard
zoneinfo. No XML parser, dynamic code, SQL statement, process launcher, native
consumer, TLS setting or dependency was introduced. The SQLite review verifier
passes against the expected application inventories for both architectures: all
194 SQL calls remain constant statements with bound data, and the existing sole
native SQLite binding is unchanged.

Runtime inventories were collected from both actual final-version images in CI
run 51261655457, with retained vulnerability/runtime artifacts for each architecture.
Both images passed the packaged tests, upstream runtime checks and observation
collection. All five changed source files match the reviewed source; all other
source hashes and native binaries match the prior reviewed Preview inventory.
The existing SQLite verifier also passes against these actual image inventories.

The initial locally derived expected inventory differed only in the AST text of
two pre-existing calls in schedules.py: local Python's ast.unparse used different
quotes for an f-string than the image's Python. The actual image output for those
calls is identical to the prior reviewed image inventory. No executable change,
new consumer, SQL statement or native binary explains or accompanies this formatting
difference. The fingerprints below bind the actual retained image evidence.
Collector hashes, control hashes, decisions, review expiry
and all fail-closed checks remain unchanged. The advisory refresh below changes
only the four explicitly reviewed SQLite fingerprints. Fresh CI and release collections must
match these fingerprints before publication.

| Architecture | Reviewed runtime.json | Unchanged native.json |
| --- | --- | --- |
| amd64 | `f4ba5cb300f18f7da86a8684777510ceb32b4a264f8078bb148090b404a1f133` | `346aaebb5a8c939c829e573ebd16390643f35079d843d091748ee273969181ff` |
| arm64 | `4e18a777adb75d0d926a5af9aca3c714b84b95885075c3773d8f2f9932cbbea0` | `846c474ee116c1b280832d75c4e69c5f1ff02ea95575378632db4ccad7a56e39` |

## Publisher advisory refresh

CI run 51262991812 passed the corrected runtime/native inventory bindings and
then detected changed publisher records for the already-reviewed SQLite FTS5
CVE-2026-152923. All four architecture/package records gained the same CVSS v4
rating: `AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:L/SC:N/SI:N/SA:N`.
Removing only the newly added severity field reproduces each prior reviewed
advisory fingerprint exactly. Package names, affected ranges, component versions,
upstream identifiers and all other decision-relevant facts are unchanged.

The existing decision depends on not executing the affected FTS5 auxiliary
function path, not on a severity threshold. The newly supplied local, low-privilege
vector does not alter that prerequisite. The unchanged verifier continues to
require image-matched source, constant SQL with no FTS/virtual-table operations,
no extension/deserialization path and only the reviewed SQLite native consumer.
All 194 application SQL calls remain within that verified scope. This review does
not claim SQLite is patched. The complete existing applicability verifier now
passes on both retained actual images and the updated publisher records.
Fresh CI/release runs must repeat these checks; no finding is suppressed and the
review expiry is not extended.

| Architecture | Publisher record | Reviewed fingerprint |
| --- | --- | --- |
| amd64 | CGA-v77q-hrc9-ccv8 | `05e4f1a7262529c539ea3f9384b16fe232abd8f421b0dfdd37c39660de70cc23` |
| amd64 | CGA-9353-957v-cmhp | `feea17f87ef552d1a9b50bf2525d2d953fdedc03ae078945bfaafe4c35b460ea` |
| arm64 | CGA-q8r4-w6px-5j89 | `c89d8cdc489122819d9101c6a730218d93f7f668ce593041049eea55734bcb2b` |
| arm64 | CGA-wq6r-2g26-jrf9 | `1ecf02ab565598c7c0c9ce12310250d18f83c7bf49513971c4fbd681269bc611` |
