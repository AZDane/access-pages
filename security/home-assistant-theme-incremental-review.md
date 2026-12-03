# Home Assistant-inspired theme: incremental review

Scope: add one allowlisted appearance value for the existing admin, preview,
and guest shells. Existing themes and the default remain unchanged. The new
theme uses static CSS, fixed decorative SVG outlines, and the device color
preference for light or dark mode. SVG paths come from an internal domain map;
entity names and states are still inserted as text. It does not load Home
Assistant frontend code, styles, theme definitions, or user-provided CSS.

Trust boundaries: `ACCESS_PAGES_THEME` is still checked against `THEMES` before
insertion into HTML. The App schema allows only named values. Guest URLs and
guest requests cannot choose a theme. The theme changes no guest routes,
authorization, grants, credentials, device actions, or response data. The
icon and card domain attributes are produced only when this theme is selected;
other themes keep their existing card markup and styling.

Review checks: retain the untrusted-value fallback test; verify admin, preview,
and scoped guest HTML, stylesheet delivery, and both browser color modes.
Confirm filled guest actions remain visually prominent, readable, and focusable
in both modes. A Home Assistant user profile theme or accent color cannot be
read by Access Pages, so the appearance is deliberately independent.

The first PR image run (46598126451) stopped at the exact runtime applicability
fingerprint. Its retained evidence for both native architectures reproduces
the prior reviewed `runtime.json` byte for byte after replacing only the
`/app/themes.py` source hash with its `main` value. The new source hash is
`9384b84b99b158001d00742004c586b8c1a08e194ec62d1061c2d67a39cfec57`.
Imports, call inventory, native binaries, qURL linkage, TLS and Expat observations
remain identical. The arm64 and amd64 runtime hashes in
`packaging/minimal/applicability.json` are updated to the retained exact image
evidence. The existing advisory dispositions and review deadline are unchanged;
both native image checks must rerun successfully before merge.
