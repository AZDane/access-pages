# Media player controls incremental review — 2026-12-01 UTC

PR candidate security run [46578037483](https://github.com/AZDane/access-pages/actions/runs/46578037483)
packaged both architectures and stopped at the expected exact runtime hash gate.
Its retained `applicability-app` evidence was compared with the reviewed Area
grouping candidate in [run 46574794778](https://github.com/AZDane/access-pages/actions/runs/46574794778),
which is now on `main`. Both native inventories are byte-identical to that
baseline. All runtime observations outside `application` are identical. The
only changed packaged application files are `actions.py`, `ha.py`, and
`ha_broker.py`. The new action dispatch branch is the only changed call
inventory; the import inventory is unchanged.

Power and mute services are added to the fixed `media_player` action list.
Each remains individually selected on a page, checked against the entity's
current Home Assistant `supported_features`, and dispatched through the
existing entity-scoped broker. Mute accepts only a literal boolean
`is_volume_muted`; unknown fields and missing values fail. No arbitrary
service, app launch, media URL, or source-selection path is introduced.

The existing guest state allowlist already exposes `media_title`,
`media_artist`, and `source` for an approved media player, even if the page
grants no media control action. These may disclose currently playing content
or the active input to guests. This PR does not add, remove, or change that
disclosure. A separate product and security decision should determine whether
per-page metadata visibility or narrower defaults are needed. Artwork URLs,
media content IDs, app IDs, source lists, and browsing remain outside the
allowlist.

This change adds no native dependency, database consumer, dynamic SQL,
new network route, or new guest state attribute. Existing applicability
dispositions and review deadlines are unchanged. Final-head CI must rebuild
both architectures, collect fresh image-bound evidence, verify updated source
hashes, and pass the full security and packaged test gates. The candidate
`runtime.json` hashes now pinned in `applicability.json` are amd64
`3d4f8820991707a94ebc8ea6456645432f5a40bbab081e9815c99507bc54d8b7`
and arm64
`aef9e41953f8e97be70a05b41f97e7b8df0b67545f7333b833947cafea1784eb`.
Final-head CI must reproduce these observations and pass the complete package,
vulnerability, AppArmor, and container checks before merge. The protected PR
review remains required.
