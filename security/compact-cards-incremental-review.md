# Compact cards incremental applicability review — 2026-11-30 UTC

Security run [46492697464](https://github.com/AZDane/access-pages/actions/runs/46492697464)
packaged the PR candidate on amd64 and arm64. The packaged application tests
passed on both architectures, and the policy stopped at the expected exact
runtime hash gate. Complete evidence artifacts were compared with passing
`main` run [46459951138](https://github.com/AZDane/access-pages/actions/runs/46459951138).

Both complete native inventories and all runtime observations outside
`application` are byte-identical to the reviewed baseline. Only packaged file
hashes for `ha_broker.py`, `pages.py`, and `server.py` changed. The collected
Python import and call sets did not change. The three edits carry an optional
boolean presentation setting to the guest response; HTML, CSS, and JavaScript
render smaller cards without adding a control or changing permissions. No
affected native, cryptographic, TLS, serialization, cookie, or network call
path is introduced. Existing bounded CVE dispositions and the February 26,
2027 UTC review deadline are unchanged; no component is claimed patched.

The candidate `runtime.json` hashes now pinned in `applicability.json` are
amd64 `9894f4439a99a5fbf18e4425bb05313ea7e5524a283e4b66a41e09b4a46ca4bf`
and arm64 `025a4e202c728572e6c60d345f48a5e62f7beb833bb400dec50608e5a6447c48`.
The native hashes remain amd64
`2b182938e38d6285ab0b135ea6e123561d91b482c7ac5fb9af35d580be71ee30`
and arm64 `cf1303ba7b5093a0c517d8785382ca3544ad5abfac26a2246696796ca7741976`.
Final-head CI must reproduce this evidence and pass all required checks before
merge. The owner adopts this proposed assessment only through review and the
protected PR flow.
