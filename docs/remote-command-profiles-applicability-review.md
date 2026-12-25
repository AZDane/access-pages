# Remote command profile runtime applicability review

Reviewed 2026-12-03 for the `0.1.177` preview candidate in PR #148. The
complete image evidence is retained in [security run
47195410102](https://github.com/AZDane/access-pages/actions/runs/47195410102)
as `vulnerability-amd64-*` and `vulnerability-arm64-*` artifacts. This review
binds the existing bounded applicability decisions to these exact images; it
does not claim that their installed libraries are patched.

Compared with the previously reviewed [run
47158779457](https://github.com/AZDane/access-pages/actions/runs/47158779457),
the runtime evidence differs only in the application inventory. The changed
packaged Python files are `/app/ha.py`, `/app/ha_broker.py`, and
`/app/pages.py`; their hashes match the reviewed source files in PR #148.
The added imports refer to the fixed `REMOTE_COMMAND_PROFILES` table and the
only added call is `REMOTE_COMMAND_PROFILES.get`. The broker still accepts
only saved, individually approved synthetic actions, maps them to fixed
profile commands, and calls `remote.send_command`. Guest input does not choose
a command string. The new code introduces no cookie output,
`ssl.get_server_certificate`, or SQLite shell invocation. The `sqlite3`
command is absent from both complete command inventories.

The native ELF inventories, runtime library and configuration hashes, qURL
linkage evidence, collectors, and existing build and confinement controls are
unchanged on both architectures. The existing three bounded applicability
decisions and the review deadline of 2027-02-26 UTC remain unchanged.

The reviewed runtime evidence hashes are
`6205b4550583a01e9353d8f02cf65a1b52c749fdeb92f06231949f733a9d36f9`
for amd64 and
`06e7778bb90907afa89329cafff369cc58e22faa6f9f704581f0aceb2488e41c`
for arm64. The native evidence hashes remain
`79efa5db848beda1671db58478b50c2328be85697d267c8b15858c71c109b7c4`
and
`af6d8da4f213694cee174a740bbf57e3bb9acbf8e787d6be10f8da973027a6e8`,
respectively. The package gate must reproduce these exact observations from
fresh final images before the preview can be published.
