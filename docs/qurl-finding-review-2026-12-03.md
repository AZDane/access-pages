# qURL finding metadata review — 2026-12-03

Security run [47192115080](https://github.com/AZDane/access-pages/actions/runs/47192115080)
stopped both Home Assistant App image jobs because two pinned Trivy finding
fingerprints changed after the passing 0.1.176 run
[47184063335](https://github.com/AZDane/access-pages/actions/runs/47184063335).
The raw vulnerability and runtime reports for both architectures are retained
as `vulnerability-amd64-*` and `vulnerability-arm64-*` artifacts on those runs.

For `CVE-2026-78661` and `CVE-2026-97045`, the material change in each
scanner record is `VendorSeverity.amazon` from 2 to 3. Trivy still reports
the first as HIGH and the second as MEDIUM. Other scanner differences are the
per-image layer and finding fingerprints. The official Go advisory scopes
for `GO-2026-6860`, `GO-2026-6866`, and `GO-2026-5932` have the same
fingerprints as the prior passing run.

Both architecture reports show no linked qURL HTML or OpenPGP functions
(`html_functions` and `openpgp_functions` are empty), with 47,820 amd64 and
47,254 arm64 linked functions inventoried. The qURL binary and native
inventory hashes match the prior passing review. The two updated finding
fingerprints apply only to the pinned qURL rows on the binary and its two
license inventories. The runtime applicability verifier continues to require
those exact rows and official advisory scopes and will fail if a linked
affected function appears or any other material finding field changes.

The bounded decision remains **component absent** for those qURL findings.
This does not say the referenced Go packages are patched. The existing review
deadline of 2027-02-26 remains in force.
