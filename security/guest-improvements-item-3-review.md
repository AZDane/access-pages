# Guest languages: incremental applicability review

Proposed review for PR #172; adoption remains subject to owner review and all
protected-branch checks.

The [candidate image run](https://github.com/AZDane/access-pages/actions/runs/50780081769)
retains the exact packaged evidence for both native architectures. Their native
inventories are byte-identical to the existing reviewed inventories. Replacing
the candidate `application` observation with main's reviewed source hashes and
AST import/call inventories reproduces the prior pinned runtime bytes on each
architecture. All non-application observations remain identical. Call expressions
are compared as ASTs to account for Python-version formatting differences, while
retaining the packaged formatting when reproducing the old fingerprint.

The cumulative candidate changes actions.py, email_delivery.py, guest_service.py,
ha.py, ha_broker.py, internal.py, invitations.py, pages.py, schedules.py and
server.py, and adds localization.py. New imports are internal capability helpers,
localization functions, and the standard-library functools, json, pathlib and re
modules. No XML parser, native bridge, dynamic execution, SQLite extension,
schema or SQL statement is added. Command capability changes have separate
owner approvals and bounded validation; language selection never grants access.

localization.py loads one fixed, packaged JSON catalog; request data cannot select
a file path. Browser language negotiation considers at most 20 entries and six
allowlisted languages. Owner translations have bounded fields and use text-only
DOM insertion. Email substitutions preserve escaping. Verification language
comes from the owner's stored grant, not a caller-selected recipient or message.
The guest service adds only explicit static assets and translated error text.
Existing cookie, TLS, authorization, credential and parser usage is preserved.

The only changed pinned build control is Dockerfile.ha-app, which copies
localization.py into /app. No base image, runtime dependency, native binary,
confinement or collector changes accompany it. The font is a browser-consumed
static asset, not a native runtime library. Its source and SIL OFL notice are
recorded in THIRD_PARTY_NOTICES.md; the bundled file SHA-256 is
`5a1c559bb539583c8a1fd99d1c5b9491e5e14478c9cd2bd0970d5c3096cc9ef8`.

The existing verifier passes against both retained image evidence directories
and their publisher advisory records with these exact updates. All advisory
fingerprints, dispositions, native inventory hashes, collector hashes, other
controls and the 2027-02-26 deadline are unchanged. Final-head CI must reproduce
the candidate evidence and pass every required check before merge.

- amd64 runtime: `038d75a1537c3767a23b50114ecd6c54bbfa73da2d65d28191874eab743e24c7`
- arm64 runtime: `3751d6e731c7fdf7d46e12c9e801b2ec3ce647225311570f6d4006ca129e28df`

## Danish addition

The [Danish candidate run](https://github.com/AZDane/access-pages/actions/runs/50838071499)
retains both architecture observations for source commit bddea23. Compared with
[the previous passing language run](https://github.com/AZDane/access-pages/actions/runs/50782039906),
the only changed runtime observation is the source hash of /app/localization.py.
That source adds `da` to the fixed language allowlist and removes the hardcoded
language count from one validation message. Imports, call inventories, every
other application file, all non-application observations and both native
inventories are identical. The fixed catalog path, bounded owner fields,
authorization, escaping, and email recipient selection are unchanged.

The browser catalog and selectors now support seven languages. All 269 Danish
entries pass key and placeholder checks. The full Python suite (677 tests) and
27 browser tests pass, including automatic da-DK selection, manual persistence,
expiry, both appearances, phone/tablet sizes and enlarged text. Danish wording
still requires fluent-speaker review before stable release.

The existing evidence verifier passes against both exact candidate image
identities with only these runtime fingerprints updated. Collector and control
hashes, advisory records and dispositions, native inventories and the existing
review deadline are unchanged. Final-head CI must reproduce these observations.

- amd64 runtime: `d8650515b42ec551bf95bd4781ae9f09b7d6206cb1812dc7b1e3101608cbc36b`
- arm64 runtime: `10096041a2f18a2f9cec573d9213d5740301b7b60b9f5bc27acd09ee680be972`
