# Scheduled invitation replacement incremental applicability review — 2026-12-04 UTC

[PR #152's candidate security run](https://github.com/AZDane/access-pages/actions/runs/47272595458)
built both architectures and stopped at the expected exact runtime hash gate.
The retained image evidence was compared with the passing
[PR #151 security run](https://github.com/AZDane/access-pages/actions/runs/47266423870).
Both native inventories are byte-identical to the reviewed baseline. Every
runtime observation outside `application` is identical. The only changed
packaged application file hashes are `schedule_routes.py` and `schedules.py`.
The route gains `contextlib.nullcontext`; neither changed file imports an XML
parser or adds dynamic imports or execution. The new constant SQL statements
reserve a replacement for an accepted, page-scoped occurrence, with parameterized
lookups and no new schema, virtual table, extension, or dynamic SQL. The
`verify_unreachable.py` SQL statement count is updated from 187 to 190 so
future additions still fail closed.

The replacement path revokes the old local grant and sessions before issuing a
new grant; LayerV retirement must complete before a new qURL can be created.
The original expiration and recipient remain fixed. The source, schedule, local
guest, and recovery tests exercise the new path. The raw vulnerability reports
retain the same nine finding IDs, packages, installed versions, and severities
on both architectures. No bounded CVE disposition or review deadline changes.

The exact candidate `runtime.json` hashes pinned in `applicability.json` are
amd64 `12797f33f0501240f7b61a882c8976687bdfacf4edc353f6f4b031607039a0fd`
and arm64 `aa8c6e4e2a52c0a002f95836de3db0f21f9874be42f3c433e7b30d62e7c1fbd7`.
Both `native.json` hashes remain unchanged. The updated collector hash for
`verify_unreachable.py` is
`4f7bfffc89cf99cd5c776428482611084bba82fd2bd7252071edf21cd2665f0b`.
Final-head CI must reproduce these exact observations and pass every required
check before merge. The owner adopts this proposed assessment through the
protected PR flow.
