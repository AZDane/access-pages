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
hashes, and pass the full security and packaged test gates. The earlier candidate
`runtime.json` hashes were amd64
`2a03dd48c3dbb9c2cf2370b63257d128fc44068fae8b05a023b6462862f29c9b`
and arm64
`b471a1545bedd516e26f31b82f070fcfb05fb2b77e0186b40e8b0976b85d2980`.
After merging the Home Assistant theme from `main`, only the packaged
`themes.py` source hash changes from this candidate. The theme's earlier image
review found no changed import or call inventory. Replacing that file hash in
the retained PR image evidence yields combined `runtime.json` hashes of
`9fb368c09bb9fb8e616583c89787be4dfdb026452d30d687830a2c653eb904a2`
for amd64 and `80d4a3fcb5721e7a44876fad1c9d8156dc7f2d0efd9df3ad6741b200fafbb97c`
for arm64. These were pinned before the guest access wording PR merged.

After that merge, the final green image evidence from PR #124 and this PR was
compared for both architectures. All runtime observations outside `application`
are identical. The combined application inventory takes the media action files
from this PR and the guest-service, server, theme, and onboarding files from
merged `main`. Every recorded packaged Python source hash matches the combined
working tree. The resulting `runtime.json` hashes are amd64
`051002a58488501c292fd0e1cf41cc4f439d04187008c912d26c48e5ae824659`
and arm64
`f3681f607c072af82d013539f4028e695752abe1c255a1640e29ab`.
These are now pinned in `applicability.json`.

The final-head package run also detected newly published
`CVE-2026-107784` for the pinned Python package on both architectures.
Its Linux-specific exposure assessment and publisher fingerprints are recorded
in `security/minimal-applicability-review.txt` and the applicability policy.

Final-head CI must reproduce these observations and pass the complete package,
vulnerability, AppArmor, and container checks before merge. The protected PR
review remains required.
