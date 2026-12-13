# Producer: l9-ci-sdk

`l9-ci-sdk` is the sole Release-zero producer contract. It emits canonical `l9.observation/v1` records for six registered checks.

The checked-in production registry (`registry/producers.yaml`, embedded as `src/l9_assurance/protocol/release-zero/registry/producers.yaml`) trusts `l9-ci-sdk` for `>=2.0.0 <3.0.0` (D-009). Observations from a version outside that range, or from a producer the registry does not trust, are quarantined, not silently trusted. A producer `buildDigest` is optional in the observation contract and is not required for admission. Trusting the producer authorizes evidence admission only; it promotes no Assurance decision to an authority.

Assurance does not import or execute SDK check code. The integration boundary is schema-valid observation artifacts.
