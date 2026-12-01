# Guest access mode wording incremental review — 2026-11-30 UTC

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
hashes, and pass the full security and packaged test gates. This text does not
substitute for those results or for the protected PR review.
