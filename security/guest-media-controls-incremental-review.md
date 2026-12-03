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

The final-head package security run must retain exact runtime and native
evidence for both architectures. Compare all runtime observations with the
previous approved candidate, pin only the newly reviewed application hashes,
and rerun the full protected-branch checks before merging. The existing
applicability decisions and review deadline remain unchanged.
