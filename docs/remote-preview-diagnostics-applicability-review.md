# Remote preview diagnostics runtime applicability review

Reviewed 2026-12-03 for the `0.1.178` preview candidate in PR #148. The
complete amd64 and arm64 image evidence is retained in [security run
47212525600](https://github.com/AZDane/access-pages/actions/runs/47212525600)
as `vulnerability-*-e10cfa7fde4548a9d808cc7d9f491a97365cfff1` artifacts.
Both runtime inventories passed `validate_runtime`; their changed application
file hashes match the reviewed source at commit `9c17653d3ddd1f3e73c21af60f6dfbf7fc2e42cd`.

Compared with the previously reviewed `0.1.177` evidence in [run
47197019936](https://github.com/AZDane/access-pages/actions/runs/47197019936),
the only runtime inventory differences on either architecture are hashes for
`/app/actions.py` and `/app/ha_broker.py`, the `json` import in `actions.py`,
and the `broker_error.get`, `isinstance`, and `json.loads` calls in `actions.py`.
The broker now passes only the numeric upstream Home Assistant status to the
owner preview, without passing its response body. The owner preview parses
this bounded internal error to display a useful rejection status. Guest action
errors remain generic. The saved grant and fixed integration profile still
determine the command; guest input cannot select a command string.

The runtime scope, command inventory, Expat and TLS evidence, library and
configuration hashes, qURL linkage, and native ELF inventories are unchanged
on both architectures. The new code introduces no cookie output,
`ssl.get_server_certificate`, or SQLite shell invocation; `sqlite3` remains
absent from both complete command inventories. The existing three bounded
applicability decisions and the review deadline of 2027-02-26 UTC remain
unchanged. This review does not claim the installed libraries are patched.

The reviewed runtime evidence hashes are
`834bbb7bae56959a607ea609efbe4e96ac9d422d4abd3a90ca23736612a3a535`
for amd64 and
`87bf150ff553a723a723b4800089f86d1b95cb8ac6ed15b6abdc6dde91e360c0`
for arm64. The unchanged native evidence hashes are
`79efa5db848beda1671db58478b50c2328be85697d267c8b15858c71c109b7c4`
and
`af6d8da4f213694cee174a740bbf57e3bb9acbf8e787d6be10f8da973027a6e8`,
respectively. The package gate must reproduce these observations from fresh
final images before the preview can be published.
