#!/usr/bin/env bash
set -euo pipefail
destination=${1:?verification output directory required}
mkdir -p "$destination"
issuer=https://token.actions.githubusercontent.com
identity=https://github.com/chainguard-images/images/.github/workflows/release.yaml@refs/heads/main
repository=cgr.dev/chainguard/python
index=sha256:54479ac01996bc9a46d6766cbc7986d7f33f53cd57b1d50fba7b288ee7f06a2d
amd64=sha256:000481dc8c0792af1b8f1d6ef8d75acc95bda5f716e03c86f77d9ce3d6870fb0
arm64=sha256:cfb227eb174d77d8e48e02cb8b84036b62eeba646e8842883b323ea4cb8126aa
# A pin update must update the reviewed manifest mapping as well.
grep -Fx "FROM $repository:latest@$index" Dockerfile.ha-app
docker buildx imagetools inspect --raw "$repository@$index" > "$destination/index.json"
python3 - "$destination/index.json" "$amd64" "$arm64" <<'PY'
import json, sys
index = json.load(open(sys.argv[1]))
actual = {m['platform']['architecture']: m['digest'] for m in index['manifests']
          if m['platform']['os'] == 'linux'}
assert actual == dict(zip(('amd64', 'arm64'), sys.argv[2:])), actual
PY
for platform in index amd64 arm64; do
  digest=${!platform}
  cosign verify --certificate-identity "$identity" --certificate-oidc-issuer "$issuer" \
    --output json "$repository@$digest" > "$destination/$platform-signature.json"
  if [[ "$platform" != index ]]; then
    cosign verify-attestation --type spdxjson --certificate-identity "$identity" \
      --certificate-oidc-issuer "$issuer" "$repository@$digest" > "$destination/$platform-sbom.json"
  fi
done

bash packaging/minimal/verify-qurl.sh "$destination/qurl"
