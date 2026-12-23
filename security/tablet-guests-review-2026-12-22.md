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
Collector hashes, control hashes, advisory fingerprints, decisions, review expiry
and all fail-closed checks remain unchanged. Fresh CI and release collections must
match these fingerprints before publication.

| Architecture | Reviewed runtime.json | Unchanged native.json |
| --- | --- | --- |
| amd64 | `f4ba5cb300f18f7da86a8684777510ceb32b4a264f8078bb148090b404a1f133` | `346aaebb5a8c939c829e573ebd16390643f35079d843d091748ee273969181ff` |
| arm64 | `4e18a777adb75d0d926a5af9aca3c714b84b95885075c3773d8f2f9932cbbea0` | `846c474ee116c1b280832d75c4e69c5f1ff02ea95575378632db4ccad7a56e39` |
