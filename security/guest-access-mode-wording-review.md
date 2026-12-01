# Guest access mode wording incremental review — 2026-12-01 UTC

PR candidate [run 46580461252](https://github.com/AZDane/access-pages/actions/runs/46580461252)
packaged amd64 and arm64 and stopped at the expected exact runtime hash gate.
Its retained evidence was compared with the reviewed compact-card candidate
in [run 46577714899](https://github.com/AZDane/access-pages/actions/runs/46577714899),
now on `main` along with Area grouping. The native inventories and all
nonapplication runtime observations are byte-identical. Packaged file changes
are limited to `guest_service.py`,
`server.py`, `themes.py`, and the onboarding HTML in `onboarding.py`. The changed
call and import inventories are limited to the two shell renderers.

This change updates setup and administrator wording to state the supported
private-network boundary for local-only mode. The guest footer is selected from
the configured `local` or `layerv` mode in both the Guest Service shell and the
administrator preview. Both outputs use fixed markup; neither interpolates
guest or administrator input. The local footer contains no LayerV link or
wordmark. No routing, admission, grant, session, listener, or provider API
behavior changes.

The new helper does not add a native dependency, database consumer, dynamic
SQL, crypto primitive, or external request. The existing applicability
dispositions and review deadline are unchanged. Final-head CI must build both
architectures, collect fresh image-bound evidence, verify the affected source
hashes, and pass the full security and packaged test gates. The candidate
`runtime.json` hashes now pinned in `applicability.json` are amd64
`19e29112a8c8c352e5eaa1ffffe86fb804c7edd791671895b7c3657c07ee9570`
and arm64
`b77fc6d4ca3b5272696727f4c085663a19db53e72f22969541313f8011e70cdb`.
Final-head CI must reproduce these observations and pass the complete package,
vulnerability, AppArmor, and container checks before merge. This text does not
substitute for those results or for protected PR review.
