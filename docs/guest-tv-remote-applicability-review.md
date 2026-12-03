# Guest TV remote runtime applicability review

Reviewed 2026-12-03 17:15 UTC for PR #143's two final Home Assistant App
images. The exact observations are retained in [Security run
47158779457](https://github.com/AZDane/access-pages/actions/runs/47158779457)
as `vulnerability-amd64-*` and `vulnerability-arm64-*` artifacts. This is a
bounded review of the changed application, not a claim that the packaged
libraries are patched or that every device integration behaves alike.

The only changed installed Python source files in this candidate are
`/app/config.py`, `/app/ha.py`, `/app/ha_broker.py`, and
`/usr/local/bin/app_runner.py`. The new broker path checks a saved per-key
grant, accepts no guest command parameter, and sends a fixed short key to
Home Assistant's `remote.send_command` service. The changed code introduces
no cookie output, `ssl.get_server_certificate`, or SQLite command-line shell
invocation. `sqlite3` remains absent from both image command inventories.
The native ELF inventory hashes are unchanged on both architectures; the
reviewed AppArmor profile, build controls, collectors, qURL binary provenance,
and publisher advisory fingerprints are unchanged. Both qURL inventories
still show no linked affected HTML or OpenPGP functions.

The observed runtime hashes are `6f8196f5f28e437d17889afafab915a2d09f6ba37dd67f03df1596d085ad4027`
for amd64 and `7d20af7ac2ab7f89ea32d0167fb5afd37cbfffcc877079d06b0436cade89a7e1`
for arm64. The native hashes remain `79efa5db848beda1671db58478b50c2328be85697d267c8b15858c71c109b7c4`
and `af6d8da4f213694cee174a740bbf57e3bb9acbf8e787d6be10f8da973027a6e8`,
respectively. The three existing bounded applicability decisions in
`packaging/minimal/applicability.json` still apply to this image. The
next review deadline remains 2027-02-26 UTC.
