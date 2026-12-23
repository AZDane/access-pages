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

Expected runtime inventories were derived from the previously reviewed Preview
inventories (run 51131577543), first verifying their runtime/native hashes match
0.1.195's policy. Only the five changed Python sources and their parsed imports/calls
were substituted. All other observations and native files are byte-identical.
These are source-reviewed expectations, not claimed execution of new images.
Fresh CI and release-image collection on both architectures must match them before
publication. Collector hashes, control hashes, advisory fingerprints, decisions,
review expiry and all fail-closed checks remain unchanged.

| Architecture | Expected runtime.json | Unchanged native.json |
| --- | --- | --- |
| amd64 | `f507080fec8f7196f9732eece658fabf785fe8f8bc8eeefbda1f579b4c9948ee` | `346aaebb5a8c939c829e573ebd16390643f35079d843d091748ee273969181ff` |
| arm64 | `bb9a78468e9d0e3f5b66d849b821816c4af1dfcb98ad7aa629bd7952ebdba5b1` | `846c474ee116c1b280832d75c4e69c5f1ff02ea95575378632db4ccad7a56e39` |
