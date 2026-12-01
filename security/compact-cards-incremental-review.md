# Compact cards incremental applicability review — 2026-12-01 UTC

Security run [46577714899](https://github.com/AZDane/access-pages/actions/runs/46577714899)
packaged the PR candidate on amd64 and arm64. The installed Python behavior
gate passed on both architectures, and the policy stopped at the expected
exact runtime hash gate. The later packaged application validation was skipped
by this candidate run and must pass on final-head CI. Complete evidence
artifacts were compared with passing
the passing Area source run [46575668431](https://github.com/AZDane/access-pages/actions/runs/46575668431),
whose source was merged into `main` at `0bc5b45`.

Both complete native inventories and all runtime observations outside
`application` are byte-identical to the reviewed baseline. Only packaged file
hashes for `ha_broker.py`, `pages.py`, and `server.py` changed. The collected
Python import and call sets did not change. The three edits carry an optional
boolean presentation setting to the guest response; HTML, CSS, and JavaScript
render smaller cards without adding a control or changing permissions. The
combined Area and compact browser journey checks grouping, desktop grids,
mobile height, button size and a successful HA action. All three browser
journeys and 640 Python tests passed locally. No
affected native, cryptographic, TLS, serialization, cookie, or network call
path is introduced. Existing bounded CVE dispositions and the February 26,
2027 UTC review deadline are unchanged; no component is claimed patched.

The candidate `runtime.json` hashes now pinned in `applicability.json` are
amd64 `ca4f16cc3c6502fb3dbd631b229b27b8302b23a89d19ae98fb4c4abd87eee70b`
and arm64 `cde60f6b6a08b83aec23b9e87e4577440c3e47b4c46af40442f59e6e97da515a`.
The native hashes remain amd64
`2b182938e38d6285ab0b135ea6e123561d91b482c7ac5fb9af35d580be71ee30`
and arm64 `cf1303ba7b5093a0c517d8785382ca3544ad5abfac26a2246696796ca7741976`.
Final-head CI must reproduce this evidence and pass all required checks before
merge. The owner adopts this proposed assessment only through review and the
protected PR flow.
