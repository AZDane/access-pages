#!/usr/bin/env bash
# Verify the publisher's signed checksum list, the build inputs and the SPDX files.
set -euo pipefail
out=${1:?evidence directory required}
mkdir -p "$out"
release=https://github.com/layervai/qurl-integrations/releases/download/v4.11.0
fetch() {
  curl -fsSL --retry 3 --proto '=https' --proto-redir '=https' --max-time 180 "$release/$1" -o "$out/$1"
}
fetch checksums.txt
fetch checksums.txt.sigstore.json
cosign verify-blob --bundle "$out/checksums.txt.sigstore.json" \
  --certificate-identity https://github.com/layervai/qurl-integrations/.github/workflows/release-please.yml@refs/heads/main \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com "$out/checksums.txt"
echo "3a8a25302b01028a0a0987c581f216bf30b511a535ef979b490ae7f89726d958  $out/checksums.txt" | sha256sum -c -
for arch in amd64 arm64; do
  archive=qurl_4.11.0_linux_$arch.tar.gz
  fetch "$archive"
  cp "third_party_licenses/qurl-4.11.0-linux-$arch.spdx.json" "$out/$archive.sbom.json"
  for file in "$archive" "$archive.sbom.json"; do
    sum=$(awk -v file="$file" '$2 == file {print $1}' "$out/checksums.txt")
    [[ "$sum" =~ ^[a-f0-9]{64}$ ]]
    echo "$sum  $out/$file" | sha256sum -c -
  done
  tar xOf "$out/$archive" LICENSE | cmp - third_party_licenses/qurl-4.11.0-LICENSE
  hash=$(tar xOf "$out/$archive" qurl | sha256sum | cut -d' ' -f1)
  grep -Fq "'$arch': '$hash'" Dockerfile.ha-app
  grep -Fxq "ADD --checksum=sha256:$(sha256sum "$out/$archive" | cut -d' ' -f1) $release/$archive /qurl.tar.gz" Dockerfile.ha-app
  printf '%s  %s\n' "$hash" "qurl-$arch" > "$out/$arch.sha256"
  rm "$out/$archive"
done
