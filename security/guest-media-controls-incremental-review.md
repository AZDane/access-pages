# Guest media controls incremental review — 2026-12-03 UTC

This change adds the fixed Home Assistant media-player actions `select_source`,
`media_previous_track`, and `media_next_track`. Discovery requires each service
and its live `supported_features` bit. A page owner must select each action;
existing saved pages acquire no new grants. Both guest broker dispatch and
administrative preview recheck the current entity state before dispatch.

`select_source` accepts only a string in the target entity's current
`source_list`. Unknown payload keys, other entities, arbitrary services, media
URLs, and media browsing remain unavailable. The guest page receives the
bounded source choices only when `select_source` is granted. The current mute
state is sent only when `volume_mute` is granted. The already exposed current
source, title, and artist remain as described in the earlier
[media controls review](media-controls-incremental-review.md).

The guest UI uses the same saved actions to show contextual playback and mute
controls, 5% volume steps, and an input selector. Its slider still requires an
explicit Apply for larger changes. New source and track actions do not change
the feature flags or permissions of existing pages. No native dependency,
database consumer, new network route, or dynamic service dispatch is added.

The first [PR #141 security run](https://github.com/AZDane/access-pages/actions/runs/47143187267)
built both architectures and stopped at the expected exact runtime hash gate.
Its retained `applicability-app` evidence was compared with the last passing
[main security run](https://github.com/AZDane/access-pages/actions/runs/47138414812).
For both architectures, the native inventories are byte-identical. Every
runtime observation outside `application` is identical. The only changed
packaged application files are `actions.py`, `ha.py`, and `ha_broker.py`; each
candidate file hash matches the source tree. The import inventory is unchanged.
The only new call inventory entries are source-capability lookup in preview and
broker, plus list construction for the bounded guest source choices. There are
no removed calls. The raw vulnerability reports have the same advisory IDs,
packages, installed versions, and severities on both architectures as the
baseline.

The exact candidate `runtime.json` hashes pinned in `applicability.json` are
amd64 `a96542f4897d7480e278fcfb272637090c392558e9a3249807833e87c45b08d5`
and arm64 `6e3c0913d1deb8ebb60ee869be76d2eb7dd4530fe8820226d5d048a236514c1e`.
Both candidate `native.json` hashes match the existing policy. The existing
applicability decisions and review deadline remain unchanged. Final-head CI
must reproduce these exact observations and pass the full package, vulnerability,
AppArmor, and container checks before merge.
