# Third-party notices

This distribution includes the official qURL 4.11.2 binary (embedded Connector
0.14.13), the Access Pages Go guest endpoint, the lego v5.10.3 ACME client, the
Go standard library, Python 3.15, the local QR code library, and base-image
operating-system packages. The lego client is used only for optional
local-only TLS certificate provisioning. Its MIT license is supplied as
`third_party_licenses/lego-v5.8.1-LICENSE` and is unchanged in v5.10.3.

The complete license text shipped in the qURL release archive is
`third_party_licenses/qurl-4.11.2-LICENSE` (MIT). The qURL binary, guest endpoint
and lego all use Go 1.27.5. The BSD-3-Clause license is byte-identical to
the text in `third_party_licenses/Go-1.26.11-and-1.27.3-LICENSE`.

The unmodified upstream SPDX inventories for both shipped architectures are
`third_party_licenses/qurl-4.11.2-linux-{amd64,arm64}.spdx.json`. Their
module/version/license sets are identical. The archives and inventories were
checked against the release's signed checksums. The exact license and NOTICE
files from the corresponding pinned module archives follow below. These files
preserve each dependency's copyright, conditions, disclaimers, and notices.

`github.com/fatedier/yamux` is the MPL-2.0 component in the qURL binary.
Its exact pinned Source Code Form, including the license, is supplied in
`third_party_licenses/yamux-source/` in both the source distribution and
container image. Access Pages has not modified that source.

The Home Assistant runtime uses Chainguard Python 3.15.3 on Wolfi.
Its license at `/usr/lib/python3.15/LICENSE.txt` is byte-identical to
`third_party_licenses/Python-3.15.2-LICENSE`. The runtime removes pip
and ensurepip. The application uses the Python standard library.
The locally served
`static/vendor/qrcodegen.js` retains its complete MIT notice in its header.

| Embedded module | Version | SPDX license(s) | Supplied license/notice files |
| --- | --- | --- | --- |
| `cloud.google.com/go/auth` | `v0.24.1` | `Apache-2.0` | `LICENSE` |
| `cloud.google.com/go/auth/oauth2adapt` | `v0.3.0` | `Apache-2.0` | `LICENSE` |
| `cloud.google.com/go/compute/metadata` | `v0.10.0` | `Apache-2.0` | `LICENSE` |
| `cloud.google.com/go/iam` | `v1.14.0` | `Apache-2.0` | `LICENSE` |
| `cloud.google.com/go/kms` | `v1.37.0` | `Apache-2.0` | `LICENSE` |
| `cloud.google.com/go/longrunning` | `v1.5.0` | `Apache-2.0` | `LICENSE` |
| `github.com/Azure/go-ntlmssp` | `v0.1.1` | `MIT` | `LICENSE` |
| `github.com/armon/go-socks5` | `v0.0.0-20160902184237-e75332964ef5` | `MIT` | `LICENSE` |
| `github.com/aws/aws-sdk-go-v2` | `v1.49.1` | `Apache-2.0 AND BSD-3-Clause AND LicenseRef-a6e830174d62dafad3a718384772ea1f4c0e27989f050932dc442a5e3ddad080 AND LicenseRef-f19d6aac3a063b4ea43196472248ff68e277b7c2a9e0a193799134677d496cda` | `.github/workflows/license-check.yml`, `LICENSE.txt`, `NOTICE.txt`, `internal/sync/singleflight/LICENSE` |
| `github.com/aws/aws-sdk-go-v2/config` | `v1.33.30` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/credentials` | `v1.21.11` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/feature/ec2/imds` | `v1.20.13` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/internal/configsources` | `v1.5.16` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/internal/endpoints/v2` | `v2.8.16` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/internal/v4a` | `v1.5.16` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/service/internal/accept-encoding` | `v1.13.28` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/service/internal/presigned-url` | `v1.14.16` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/service/kms` | `v1.64.1` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/service/signin` | `v1.15.0` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/service/sso` | `v1.40.0` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/service/ssooidc` | `v1.45.0` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/aws-sdk-go-v2/service/sts` | `v1.56.1` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/aws/smithy-go` | `v1.29.0` | `Apache-2.0 AND BSD-3-Clause AND LicenseRef-d4290ed64c2edd0fce1d84e3f9dfb2881240fe534def76b8cd29ed6af683e287` | `LICENSE`, `NOTICE`, `internal/sync/singleflight/LICENSE`, `transport/http/protocol/internal/json/internal/stdlib/LICENSE` |
| `github.com/cespare/xxhash/v2` | `v2.3.0` | `MIT` | `LICENSE.txt` |
| `github.com/coreos/go-oidc/v3` | `v3.18.0` | `Apache-2.0 AND LicenseRef-dccd26c6fd9c296daf44d0bc56bb4efc566edd4880381b3331c9a63e6e471338` | `LICENSE`, `NOTICE` |
| `github.com/cpuguy83/go-md2man/v2` | `v2.0.6` | `MIT` | `LICENSE.md` |
| `github.com/fatedier/golib` | `v0.8.2` | `Apache-2.0` | `LICENSE` |
| `github.com/fatedier/yamux` | `v0.2.0` | `MPL-2.0` | `LICENSE` |
| `github.com/felixge/httpsnoop` | `v1.1.0` | `MIT` | `LICENSE.txt` |
| `github.com/go-jose/go-jose/v4` | `v4.1.6` | `Apache-2.0 AND BSD-3-Clause` | `LICENSE`, `json/LICENSE` |
| `github.com/go-logr/logr` | `v1.4.4` | `Apache-2.0` | `LICENSE` |
| `github.com/go-logr/stdr` | `v1.2.2` | `Apache-2.0` | `LICENSE` |
| `github.com/golang/snappy` | `v1.0.0` | `BSD-3-Clause` | `LICENSE` |
| `github.com/google/go-tpm` | `v0.9.8` | `Apache-2.0` | `LICENSE` |
| `github.com/google/s2a-go` | `v0.1.11` | `Apache-2.0` | `LICENSE.md` |
| `github.com/googleapis/enterprise-certificate-proxy` | `v0.3.23` | `Apache-2.0` | `LICENSE` |
| `github.com/googleapis/gax-go/v2` | `v2.27.0` | `BSD-3-Clause` | `LICENSE` |
| `github.com/gorilla/mux` | `v1.8.1` | `BSD-3-Clause` | `LICENSE` |
| `github.com/klauspost/cpuid/v2` | `v2.3.0` | `MIT` | `LICENSE` |
| `github.com/klauspost/reedsolomon` | `v1.12.0` | `MIT` | `LICENSE` |
| `github.com/layervai/frp` | `v1.0.12` | `Apache-2.0` | `LICENSE` |
| `github.com/layervai/qurl-connector` | `v0.14.13` | `Apache-2.0` | `LICENSE` |
| `github.com/layervai/qurl-go` | `v0.32.0` | `MIT` | `LICENSE` |
| `github.com/layervai/qurl-integrations` | `v1.8.1-0.20261219090131-893c572fcac3` | `MIT` | `LICENSE` |
| `github.com/pelletier/go-toml/v2` | `v2.4.3` | `MIT` | `LICENSE` |
| `github.com/pires/go-proxyproto` | `v0.15.0` | `Apache-2.0` | `LICENSE` |
| `github.com/pkg/errors` | `v0.9.1` | `BSD-2-Clause` | `LICENSE` |
| `github.com/quic-go/quic-go` | `v0.60.0` | `MIT AND LicenseRef-2c8d4ff4244edf09d99dcd428d278e47a059d24f0030b38c1ab38e93b1c8030c` | `LICENSE`, `assets/LICENSE.md` |
| `github.com/russross/blackfriday/v2` | `v2.1.0` | `BSD-2-Clause` | `LICENSE.txt` |
| `github.com/samber/lo` | `v1.47.0` | `MIT` | `LICENSE` |
| `github.com/songgao/water` | `v0.0.0-20200317203138-2b4b6d7c09d8` | `BSD-3-Clause` | `LICENSE` |
| `github.com/spf13/cobra` | `v1.10.2` | `Apache-2.0` | `LICENSE.txt` |
| `github.com/spf13/pflag` | `v1.1.0` | `BSD-3-Clause` | `LICENSE` |
| `github.com/templexxx/cpu` | `v0.1.1` | `BSD-3-Clause` | `LICENSE` |
| `github.com/templexxx/xorsimd` | `v0.4.3` | `MIT` | `LICENSE` |
| `github.com/tjfoc/gmsm` | `v1.4.1` | `Apache-2.0` | `LICENSE` |
| `github.com/vishvananda/netlink` | `v1.3.0` | `Apache-2.0` | `LICENSE` |
| `github.com/vishvananda/netns` | `v0.0.4` | `Apache-2.0` | `LICENSE` |
| `github.com/xtaci/kcp-go/v5` | `v5.6.13` | `MIT` | `LICENSE` |
| `go.opentelemetry.io/auto/sdk` | `v1.2.1` | `Apache-2.0` | `LICENSE` |
| `go.opentelemetry.io/contrib/instrumentation/google.golang.org/grpc/otelgrpc` | `v0.67.0` | `Apache-2.0 AND BSD-3-Clause` | `LICENSE` |
| `go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp` | `v0.69.0` | `Apache-2.0 AND BSD-3-Clause` | `LICENSE` |
| `go.opentelemetry.io/otel` | `v1.47.0` | `Apache-2.0 AND BSD-3-Clause` | `LICENSE` |
| `go.opentelemetry.io/otel/log` | `v1.47.0` | `Apache-2.0 AND BSD-3-Clause` | `LICENSE` |
| `go.opentelemetry.io/otel/metric` | `v1.47.0` | `Apache-2.0 AND BSD-3-Clause` | `LICENSE` |
| `go.opentelemetry.io/otel/trace` | `v1.47.0` | `Apache-2.0 AND BSD-3-Clause` | `LICENSE` |
| `go.yaml.in/yaml/v3` | `v3.0.5` | `Apache-2.0 AND MIT` | `LICENSE`, `NOTICE` |
| `golang.org/x/crypto` | `v0.61.0` | `BSD-3-Clause` | `LICENSE` |
| `golang.org/x/net` | `v0.64.0` | `BSD-3-Clause` | `LICENSE` |
| `golang.org/x/oauth2` | `v0.37.0` | `BSD-3-Clause` | `LICENSE` |
| `golang.org/x/sync` | `v0.25.0` | `BSD-3-Clause` | `LICENSE` |
| `golang.org/x/sys` | `v0.51.0` | `BSD-3-Clause` | `LICENSE` |
| `golang.org/x/term` | `v0.49.0` | `BSD-3-Clause` | `LICENSE` |
| `golang.org/x/text` | `v0.45.0` | `BSD-3-Clause` | `LICENSE` |
| `golang.org/x/time` | `v0.16.0` | `BSD-3-Clause` | `LICENSE` |
| `golang.zx2c4.com/wireguard` | `v0.0.0-20231211153847-12269c276173` | `MIT` | `LICENSE` |
| `google.golang.org/api` | `v0.304.0` | `BSD-3-Clause` | `AUTHORS`, `LICENSE`, `internal/third_party/uritemplates/LICENSE` |
| `google.golang.org/genproto` | `v0.0.0-20261012220534-4341edf3f941` | `Apache-2.0` | `LICENSE` |
| `google.golang.org/genproto/googleapis/api` | `v0.0.0-20261012220534-4341edf3f941` | `Apache-2.0` | `LICENSE` |
| `google.golang.org/genproto/googleapis/rpc` | `v0.0.0-20261012220534-4341edf3f941` | `Apache-2.0` | `LICENSE` |
| `google.golang.org/grpc` | `v1.84.0` | `Apache-2.0` | `AUTHORS`, `LICENSE`, `NOTICE.txt` |
| `google.golang.org/protobuf` | `v1.36.12` | `BSD-3-Clause` | `LICENSE` |
| `gopkg.in/ini.v1` | `v1.67.0` | `Apache-2.0` | `LICENSE` |
| `gopkg.in/yaml.v2` | `v2.4.0` | `Apache-2.0 AND MIT` | `LICENSE`, `LICENSE.libyaml`, `NOTICE` |
| `gopkg.in/yaml.v3` | `v3.0.1` | `Apache-2.0 AND MIT` | `LICENSE`, `NOTICE` |
| `k8s.io/apimachinery` | `v0.28.8` | `Apache-2.0 AND BSD-3-Clause` | `LICENSE`, `third_party/forked/golang/LICENSE` |
| `k8s.io/utils` | `v0.0.0-20230406110748-d93618cff8a2` | `Apache-2.0 AND BSD-3-Clause` | `LICENSE`, `inotify/LICENSE`, `internal/third_party/forked/golang/LICENSE`, `third_party/forked/golang/LICENSE` |
| `sigs.k8s.io/json` | `v0.0.0-20221116044647-bc3834ca7abd` | `Apache-2.0 AND BSD-3-Clause` | `LICENSE` |
| `sigs.k8s.io/yaml` | `v1.3.0` | `BSD-3-Clause AND MIT` | `LICENSE` |

## Noto Sans Thai

The guest interface bundles the unmodified Noto Sans Thai variable font from
Google Fonts at revision `8b0a1d0f5983c89bc2b93f1b5fb55f9e252744b5`, file
`ofl/notosansthai/NotoSansThai[wdth,wght].ttf`. It is served locally; no browser
request to Google Fonts is required. Licensed under the SIL Open Font License
1.1; the complete notice is in `third_party_licenses/NotoSansThai-OFL.txt`.
