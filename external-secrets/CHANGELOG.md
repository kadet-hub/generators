# Changelog

## 2.0.0

**Breaking:** `deny_cluster_scoped` also fails the compile on an ExternalSecret with a `sourceRef` in `data` or `dataFrom` that names a ClusterSecretStore or a ClusterGenerator. Before, only `secretStoreRef` was checked, and such an item read from the cluster-wide store although the flag was on. To migrate, point the `sourceRef` to a SecretStore or a namespaced generator.

Without the flag, rendered output is unchanged.

## 1.3.0

- A misspelled `deny_cluster_scoped` or `namespace_key_prefix`, such as `deny_cluster_scope`, fails the compile. Before, it was ignored and the guard was off.
- Any other unknown key of `generators.external_secrets` or of an entry of its sections logs a warning that names it.

Rendered output is unchanged.

## 1.2.0

Two entries of one section that render the same output file, such as two with the same `name` in one namespace, now fail the compile. Before, the later one replaced the earlier without a message. Output of inventories without such entries is unchanged.

## 1.1.1

Built for External Secrets Operator 2.15.0. The SecretStore and ClusterSecretStore schemas and CRDs reword the descriptions of the `nebiusmysterybox` provider fields for its new name, Nebius SecretStash. The field names are unchanged. The schemas and CRDs of ExternalSecret, ClusterExternalSecret, PushSecret and Password are unchanged. Validation and rendered output are unchanged.

## 1.1.0

Renders PushSecret from `pushsecrets` and the Password generator from `passwords`. `namespace_key_prefix` also applies to the remote keys of a PushSecret and `deny_cluster_scoped` to its stores and to a ClusterGenerator in its `selector`. The README shows an ExternalSecret and a PushSecret that read a generator. Ships the schemas and CRDs of both kinds at External Secrets Operator 2.14.0. Output of inventories without the new keys is unchanged.

## 1.0.6

Built for External Secrets Operator 2.14.0. The SecretStore and ClusterSecretStore schemas and CRDs rewrite six CEL rules on mutually exclusive provider fields (`crd` auth, `onepasswordSDK`, `openBao` auth and CA) from a filtered list to a sum of `has()` terms with the same limits. The ExternalSecret and ClusterExternalSecret CRDs change only in their controller-gen annotation. Validation and rendered output are unchanged.

## 1.0.5

Built for External Secrets Operator 2.13.0. The upstream CRDs in `config/crds/bases` are unchanged against 2.12.0, so the shipped schemas, CRDs and rendered output are unchanged.

## 1.0.4

Built for External Secrets Operator 2.12.0. The SecretStore and ClusterSecretStore schemas and CRDs gain the Conjur `auth.azure`, `auth.gcp` and `auth.iam` authenticators; nothing was removed or renamed, and the ExternalSecret and ClusterExternalSecret schemas are unchanged. Provider blocks pass through as before, so the new authenticators work without a generator change. Rendered output is unchanged.

## 1.0.3

Ships the CRDs of the custom resources it renders under `schemas/<group>/crds/`, so the kadet-hub gate dry-runs them on a kube-apiserver (QA-11). Rendered output is unchanged.

## 1.0.2

Fails the compile when metadata.name is not a valid label value (over 63 characters), instead of rendering output the API server rejects.

## 1.0.1

Ships the upstream CRD schemas under `schemas/`; the kadet-hub gate validates the compiled output against them (QA-7).

## 1.0.0

First release on kadet-hub.
