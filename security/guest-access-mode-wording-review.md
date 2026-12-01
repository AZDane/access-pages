# Guest access mode wording incremental review — 2026-12-01 UTC

PR candidate [run 46578156209](https://github.com/AZDane/access-pages/actions/runs/46578156209)
packaged amd64 and arm64 and stopped at the expected exact runtime hash gate.
Its retained evidence was compared with the reviewed Area grouping candidate
in [run 46574794778](https://github.com/AZDane/access-pages/actions/runs/46574794778),
now on `main`. The native inventories and all nonapplication runtime observations
are byte-identical. Packaged file changes are limited to `guest_service.py`,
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
`9e010110230be674bc24fc008713266eb45322d7b3aa49c4d2cc782ea8d2fa44`
and arm64
`2dcc3caa32086a178d6118ceedb9ed6bbbc3efcafa4282efaa6e513e327621fb`.
Final-head CI must reproduce these observations and pass the complete package,
vulnerability, AppArmor, and container checks before merge. This text does not
substitute for those results or for protected PR review.
