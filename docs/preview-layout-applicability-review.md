# Preview layout source review

The layout candidate changes only `/app/admin.py` among installed Python
sources, compared with the previously reviewed Items 1–3 runtime inventory.
The new owner-only route validates an exact resource permutation and layout
settings under the existing page action lock, preserves all current resource
permissions and grants, and uses the existing policy publisher and rollback.
It adds no imports, network client, XML parser, cookie handling, TLS helper,
subprocess, or native-library use. New source call names are `all`, `isinstance`, `runtime.PageConfigError`,
and the chained path `removesuffix` call.

Expected runtime inventories below reuse the reviewed architecture-specific
runtime evidence and update only the source hash and AST call inventory for
`admin.py`. These are source-derived expectations, not newly collected image
evidence. CI must reproduce them from each actual final image before the
preview is published. Native inventories, vendor fixes, advisory decisions,
collector hashes, and review deadline remain unchanged.

- arm64: `e9df5e9c2bae784f1c58aea669646406bbb5a72f0e3225828ad9394aa2e89701`
- amd64: `bfd2f7f0014d24f6a704642484f854df5cbbed80cfcded8110e5c3a426efc958`

## Publisher closure reviewed on 2026-12-21

Preview 0.1.189 publication stopped when the publisher closed the HTTP advisory
for the Python version already installed in the pinned base image. Direct
publisher records and retained Preview 0.1.187 records were compared using the
existing material-scope fingerprint. The only material differences in both
records are `latest_event_status: fixed` and an affected-range fixed boundary
of `3.15.3_git20261218-r0`. The failed candidate's package inventory has that
exact version; its installed HTTP/IMAP hashes and runtime regression gate pass.
No package, CVE, description, exploit condition, or other material field changed.

Reviewed publisher records:

- [amd64 HTTP advisory](https://advisories.cgr.dev/chainguard/v3/osv/CGA-p76g-c237-jqf3.json):
  `bd4f6a2daffb2d1b6715455689f770372bb3d4c756cec26369535d3be8b6b345`
- [ARM64 HTTP advisory](https://advisories.cgr.dev/chainguard/v3/osv/CGA-fh8c-8553-wx8j.json):
  `0dc11a11242ab17ceeece8a5c6c07fde500fa4fec10cfc4a452cfe62ec5bf11d`

Only these two expected publisher fingerprints are updated. The advisory watch
list, exact installed module checks, runtime checks, manifest, review deadline,
and fail-closed handling remain unchanged. Original publisher records are
retained in release artifacts. The updated commit must pass fresh validation
of both final images before publication.

## Guest presentation settings source review

The added `guest_language` and `show_language_selector` fields change
`/app/pages.py`, `/app/server.py`, and `/app/ha_broker.py`. They validate a
supported language/Automatic and a strict boolean, persist them through the
existing page store, and expose them as presentation fields in both guest
response paths. There are no new imports or AST call names, network clients,
parsers, subprocesses, or native-library calls. Authorization and resource
selection are unchanged.

Source-derived expected runtime inventories update only those three file
hashes relative to the previously validated layout inventory. Fresh collection
from each final image must match before publication:

- amd64: `02ce0ee5082efdd156b832b55d2e73c96d20fd9170724d12ed96725aad33dfec`
- arm64: `4577c96b9ffa7e84ff94473f0189be4052050111f85827ed736137b12ee5fcf6`

Other inventory entries, collector hashes, native evidence, decisions and
review deadlines remain unchanged.

## Retained publisher variants during closure

CI run 50880425487 retained the previously reviewed pre-closure HTTP record
for both architectures, while the direct publisher endpoint returned the
closure record reviewed above. Both versions describe the same vulnerability
and installed module; only the vendor-fixed status/range differs. Recognize
these two exact reviewed fingerprints during the existing review period:

- amd64 pre-closure: `ad17873dac37d92be346f41992f0449075b658e3337061351ea7533249985d0a`
- arm64 pre-closure: `81b51f7261a787d84c1055932f4e570c4566b90ec95c46d024022e1e12e7a056`

This is a finite record match, not automatic acceptance of fixed-status claims.
Any other scope fingerprint still blocks publication. Exact module hashes,
fresh image-bound runtime proof, scope/package checks, watch-list checks and
the existing review deadline are required for either record. A regression test
accepts only the two reviewed states and rejects an altered fixed boundary.

## Closed advisory feed transition

Final-commit CI run 50882268572 confirmed that OSV now omits the reviewed fixed
HTTP advisory for the installed package (`watch_missing_from_osv` contained
only the corresponding HTTP record). Remove only `CGA-p76g-c237-jqf3` and
`CGA-fh8c-8553-wx8j` from the open-advisory watch list, following the explicit
closure review above. Every other watched advisory retains the missing-record
gate. The collector now unconditionally fetches all `PATCHED_IDS` in addition
to feed/watch records, so removing these closed entries does not remove their
publisher evidence or exact fingerprint/module/runtime verification. Missing
publisher records still fail; this is covered by a regression test. No scan
finding or unresolved advisory is suppressed by this change.

## Stable release language selector default

The final presentation adjustment changes the missing `show_language_selector`
default from true to false in pages.py, server.py and ha_broker.py. Explicit
settings are preserved. Only those source hashes change in the expected runtime
inventories; imports and AST calls are identical. Fresh final-image collection
must match these inventories before publication:

- amd64: `e9606fa7f2ef0756f07e3940d09556c07f4d6fe00d7aa5a57b3de2ea2fdeb874`
- arm64: `2305d512d76ecc7b8c6e22629f8f7b1f7279a81d9fb621aa7e7928e600f6138a`

Native evidence, advisory decisions, collector hashes and review deadlines
remain unchanged.
