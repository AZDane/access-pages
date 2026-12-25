#!/usr/bin/env bash
# Compile the exact upstream tests; execute against the installed candidate libc.
set -euo pipefail
image=${1:?image required}
architecture=${2:?architecture required}
output=${3:?evidence directory required}
case "$architecture:$(uname -m)" in amd64:x86_64|arm64:aarch64) ;; *) echo 'Native runner required' >&2; exit 1 ;; esac
mkdir "$output"
workspace=$(mktemp -d)
trap 'rm -rf "$workspace"' EXIT
archive_sha=14689b4931e80c3a3a47a8b68b8ad269c919de8295a34cb53e981a376e0b24fc
curl --fail --location --proto '=https' --proto-redir '=https' --max-time 180 \
  https://tarballs.cgr.dev/g/9390037ac2ec26cf74ce7c6709d852e0ce67205355e04fbdb9b9549f47a5bb40-ee48e27846ae649d15d995b2acd74449ee697138.tar.gz \
  -o "$workspace/source.tar.gz"
printf '%s  %s\n' "$archive_sha" "$workspace/source.tar.gz" | sha256sum -c -
mkdir "$workspace/source" "$workspace/run"
tar -xzf "$workspace/source.tar.gz" -C "$workspace/source" --strip-components=1
source_root="$workspace/source"
run_root="$workspace/run"
mkdir -p "$run_root/catgets/de" "$run_root/locales"
gcc -D_GNU_SOURCE -O0 -fno-builtin -I tests/glibc_support \
  "$source_root/posix/tst-regexec-regs-free.c" -ldl -o "$run_root/regex-test"
gcc -D_GNU_SOURCE -O0 -I tests/glibc_support \
  "$source_root/catgets/tst-catopen-path-traversal.c" -o "$run_root/catopen-test"
# The path tests need real readable catalogs, including the upstream message
# checked by the C-locale fallback. Their text need not be a German translation.
gencat "$run_root/catgets/test2.cat" "$source_root/catgets/test2.msg"
gencat "$run_root/catgets/de/libc.cat" "$source_root/catgets/test2.msg"
localedef --no-archive -i de_DE -f ISO-8859-1 "$run_root/locales/de_DE.ISO-8859-1"
identity=$(docker image inspect --format '{{.Id}}' "$image")
test "$(docker image inspect --format '{{.Architecture}}' "$image")" = "$architecture"
status=0
for test_name in regex-test catopen-test; do
  timeout 60s docker run --rm --pull=never --platform "linux/$architecture" \
    --network none --read-only --user 2103:2103 --cap-drop=ALL \
    --security-opt=no-new-privileges --tmpfs /tmp:rw,nosuid,nodev,mode=1777 \
    --env LOCPATH=/glibc-tests/locales --volume "$run_root:/glibc-tests:ro" \
    --entrypoint "/glibc-tests/$test_name" "$identity" > "$output/$test_name.log" 2>&1 || status=1
done
python3 - "$output" "$identity" "$architecture" "$status" "$archive_sha" "$run_root" <<'PY'
import hashlib
import json
from pathlib import Path
import sys
output, identity, architecture, status, archive_sha, run_root = sys.argv[1:]
root = Path(output)
evidence = {
    'image_id': identity, 'architecture': architecture, 'passed': status == '0',
    'archive_sha256': archive_sha,
    'tests': ['posix/tst-regexec-regs-free.c', 'catgets/tst-catopen-path-traversal.c'],
    'support_sha256': {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted(Path('tests/glibc_support').rglob('*')) if p.is_file()},
    'binary_sha256': {name: hashlib.sha256((Path(run_root) / name).read_bytes()).hexdigest()
                      for name in ('regex-test', 'catopen-test')},
    'logs_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.glob('*.log')},
}
(root / 'evidence.json').write_text(json.dumps(evidence, indent=2, sort_keys=True) + '\n')
print(json.dumps(evidence, indent=2, sort_keys=True))
PY
exit "$status"
