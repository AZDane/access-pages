# Media player controls incremental review — 2026-12-01 UTC

PR candidate security run [46580509359](https://github.com/AZDane/access-pages/actions/runs/46580509359)
packaged both architectures and stopped at the expected exact runtime hash gate.
Its retained `applicability-app` evidence was compared with the reviewed compact
card candidate in [run 46577714899](https://github.com/AZDane/access-pages/actions/runs/46577714899),
now on `main` along with Area grouping. Both native inventories are
byte-identical to that baseline. All runtime observations outside
`application` are identical. The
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
`2a03dd48c3dbb9c2cf2370b63257d128fc44068fae8b05a023b6462862f29c9b`
and arm64
`b471a1545bedd516e26f31b82f070fcfb05fb2b77e0186b40e8b0976b85d2980`.
Final-head CI must reproduce these observations and pass the complete package,
vulnerability, AppArmor, and container checks before merge. The protected PR
review remains required.
