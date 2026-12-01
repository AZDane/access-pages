# Media player controls incremental review — 2026-11-30 UTC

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
hashes, and pass the full security and packaged test gates. The protected PR
review remains required.
