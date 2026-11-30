# Area grouping incremental applicability review — 2026-11-30 UTC

Security run [46495656594](https://github.com/AZDane/access-pages/actions/runs/46495656594)
packaged the PR candidate on amd64 and arm64. The packaged application tests
passed on both architectures, and the policy stopped at the expected exact
runtime hash gate. Complete evidence artifacts were compared with passing
`main` run [46459951138](https://github.com/AZDane/access-pages/actions/runs/46459951138).

The full native inventories are byte-identical to the reviewed baseline:
amd64 `2b182938e38d6285ab0b135ea6e123561d91b482c7ac5fb9af35d580be71ee30`;
arm64 `cf1303ba7b5093a0c517d8785382ca3544ad5abfac26a2246696796ca7741976`.
All runtime observations outside `application` are identical. Packaged file
hashes changed only for `ha.py`, `ha_broker.py`, `pages.py`, and `server.py`.
The new Python imports are `collections.OrderedDict`, `threading.Lock`, and
the internal Area response helper; collected calls add bounded cache operations,
the selected Area lookup, and the `areas.values` fallback check. Static HTML,
CSS, and JavaScript change only
the entity picker label and optional guest presentation.

The lookup uses the already authorized HA template API. It sends only saved
page entity IDs, limits responses and cache entries, and falls back to the
ungrouped view on failure. The new broker route requires the existing admin
token and an existing page with grouping enabled. Guest Service gains no
route or permission. Area names are guest-visible only for resources already
on the authorized page. The changes add no native consumer, new TLS mode,
QUIC/DTLS/DANE/CMS/PKCS7/AES-GCM-SIV path, affected iconv encoding,
native glob, cookie Morsel output, or `ssl.get_server_certificate` call.
The existing bounded CVE dispositions and February 26, 2027 UTC review
deadline are unchanged; no component is claimed patched.

The candidate `runtime.json` hashes now pinned in `applicability.json` are
amd64 `244c324bd38f768262e9e11b63f8ca14f641c26b3214b709b3cf64ddb7744986`
and arm64 `5647fec39a770f226d2e90d0d101cd5b6d3a45de35699183efaf463b42d25ba9`.
Final-head CI must reproduce these exact observations and pass the complete
package, vulnerability, AppArmor, and container checks before merge. The owner
adopts this proposed assessment only through review and the protected PR flow.
