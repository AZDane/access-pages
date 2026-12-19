#!/usr/bin/env bash
set -euo pipefail
destination=${1:?verification output directory required}
mkdir -p "$destination"
issuer=https://token.actions.githubusercontent.com
identity=https://github.com/chainguard-images/images/.github/workflows/release.yaml@refs/heads/main
repository=cgr.dev/chainguard/python
index=sha256:1dca1874f8172e0dcd241189a0677e59295b9615983dd29eed68a012d33d3613
amd64=sha256:e13f9443a1d9627cb25af659ac554ec5c67b2144ef6f0b1b30e175c70e4e20f9
arm64=sha256:d92d42a04bcb04fea81f32691c331fcdfd0f05ef3c13cae974e873fd393a9dbf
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
