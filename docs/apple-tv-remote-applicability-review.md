# Apple TV remote runtime applicability review

Reviewed 2026-12-03 for the `0.1.178` preview candidate in PR #148. The
complete amd64 and arm64 image evidence is retained in [security run
47214857140](https://github.com/AZDane/access-pages/actions/runs/47214857140)
as `vulnerability-*-00fc5e6cdf63985110ee36557c2baebd7097f573` artifacts.
Both runtime inventories passed `validate_runtime`; their changed application
file hashes match the reviewed source at commit
`55fe4175` (the PR head before this evidence update).

Compared with the previously reviewed preview diagnostics evidence in [run
47212525600](https://github.com/AZDane/access-pages/actions/runs/47212525600),
the only runtime inventory differences on either architecture are hashes for
`/app/ha.py`, `/app/ha_broker.py`, and `/app/pages.py`. The application call
and import inventories are unchanged. `ha.py` adds a fixed Apple TV command
profile using commands demonstrated by the owner's working Home Assistant
card. `pages.py` rejects actions absent from that profile, and `ha_broker.py`
checks the profile before translating a saved synthetic action into one fixed
command. Apple TV mute is excluded; guest input still cannot supply a command
string, text, activity, or long press.

The runtime scope, command inventory, Expat and TLS evidence, library and
configuration hashes, qURL linkage, and native ELF inventories are unchanged
on both architectures. The new code introduces no cookie output,
`ssl.get_server_certificate`, or SQLite shell invocation; `sqlite3` remains
absent from both complete command inventories. The existing three bounded
applicability decisions and the review deadline of 2027-02-26 UTC remain
unchanged. This review does not claim the installed libraries are patched.

The reviewed runtime evidence hashes are
`fe802f16888c7e30800b528b196802d7bdf1598ff4441c31bf00961c6e66a379`
for amd64 and
`de2df21a4864f57683e858efe88cb24419d16b8abffecbbb6ce83023200334b9`
for arm64. The unchanged native evidence hashes are
`79efa5db848beda1671db58478b50c2328be85697d267c8b15858c71c109b7c4`
and
`af6d8da4f213694cee174a740bbf57e3bb9acbf8e787d6be10f8da973027a6e8`,
respectively. The package gate must reproduce these observations from fresh
final images before the preview can be published.
