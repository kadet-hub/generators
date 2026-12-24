# Changelog

## 1.0.8

`identities` or `identity_refs` of a MeshTLSAuthentication, `networks` of a NetworkAuthentication or `required_authentication_refs` of an AuthorizationPolicy that is not a list, such as a string or a mapping, now fails the compile. So does `spec.requiredAuthenticationRefs`. Before, the string was read character by character, so `identity_refs: web` trusted the ServiceAccounts `w`, `e` and `b`. Output is unchanged for inventories that write lists.

## 1.0.7

Built for Linkerd `edge-26.12.4`. The `linkerd-crds` chart and the policy controller files the README cites are unchanged since `edge-26.12.1`, so the shipped schemas and the rendered output stay the same. The README links move to `edge-26.12.4`. This build covers `edge-26.12.2` and `edge-26.12.3` too.

## 1.0.6

Built for Linkerd `edge-26.12.1`. The `linkerd-crds` chart and the policy controller files the README cites are unchanged since `edge-26.11.1`, so the shipped schemas and the rendered output stay the same. The README links move to `edge-26.12.1`. This build covers `edge-26.11.2` and `edge-26.11.3` too; neither changed a CRD, so neither needs a release of its own.

## 1.0.5

Built for Linkerd `edge-26.11.1`. The `linkerd-crds` chart and the policy controller files the README cites are unchanged since `edge-26.10.2`, so the shipped schemas and the rendered output stay the same. The README links move to `edge-26.11.1`. The tag `edge-26.10.3` that 1.0.4 names no longer exists in linkerd/linkerd2, so its links there do not resolve. `edge-26.11.1` holds the three changes 1.0.4 described for it.

## 1.0.4

Built for Linkerd `edge-26.10.3`. The `linkerd-crds` chart and the policy controller files the README cites are unchanged since `edge-26.10.2`, so the shipped schemas and the rendered output stay the same. The README links move to `edge-26.10.3`.

## 1.0.3

Built for Linkerd `edge-26.10.2`. The `linkerd-crds` chart and the policy controller files the README cites are unchanged since `edge-26.10.1`, so the shipped schemas and the rendered output stay the same. The README links move to `edge-26.10.2`.

## 1.0.2

Built for Linkerd `edge-26.10.1`. The `linkerd-crds` chart is unchanged since `edge-26.6.3`, so the shipped schemas and the rendered output stay the same.

## 1.0.1

Fails the compile when metadata.name is not a valid label value (over 63 characters), instead of rendering output the API server rejects.

## 1.0.0

First release on kadet-hub, migrated from kapitan-generators.

- Built for Linkerd 2.20 (`edge-26.6.3`). Ships the CRD schemas of that release under `schemas/`, taken from the `linkerd-crds` chart instead of the CRDs catalog; the kadet-hub gate validates the compiled output against them (QA-7).
- New flat keys and shorthands, documented with their sources in the README. Precedence, lowest first: generator defaults, `spec`, flat keys and shorthands; a flat key that overrides `spec` logs a warning.
  - AuthorizationPolicy `target_ref: <server>` and `required_authentication_refs: [<name>]`, which resolves names against the generator's own `meshtls_authentications` and `network_authentications`.
  - MeshTLSAuthentication `identities` and `identity_refs: [<service account>]`.
  - NetworkAuthentication `networks: [<cidr>]`.
- AuthorizationPolicy refs of kind `Server`, `MeshTLSAuthentication` or `NetworkAuthentication` without `group` get `group: policy.linkerd.io`, also in `spec`. Before, Linkerd read them as core group refs and rejected the policy.
- Server and HTTPRoute are emitted as `policy.linkerd.io/v1beta3`, the storage versions; Server `v1beta1` is deprecated upstream and HTTPRoute `v1beta3` only adds `timeouts`. The inventory keys and shorthands are unchanged.
- Fixture targets set `parameters.kapitan.vars.target`, as the gate requires.
