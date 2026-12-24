# Changelog

## 1.1.6

A rule's `ports` that is not a list, such as a string or a mapping, now fails the compile. So does a rule that is no mapping, and `ingress` or `egress` that is no list. Before, the string was read character by character, so `ports: "8080"` rendered the ports 8, 0, 8 and 0. Output is unchanged for inventories that write lists.

## 1.1.5

Built for Calico 3.33.1 (Tigera operator 1.44.1). The Installation schema changes only the description of `flexVolumePath`. The BGPPeer schema has a rewritten `peerIP` rule. The NetworkPolicy and GlobalNetworkPolicy schemas limit `serviceAccounts.names` items to 253 characters in the DNS-1123 subdomain pattern and `serviceAccounts.selector` to 1024 characters. The upstream files the README and code cite are identical at v1.44.1, except `core_controller.go`, where only the `FlexVolumePath` defaults changed, and their links move to that tag. The ImageSet fixture and the README example use the image digests of v3.33.1. Rendered output is unchanged.

## 1.1.4

Republished so the artefact carries the repository's LICENSE, which the kadet-hub registry adds to every artefact it builds since kadet-hub/registry#418. The artefacts of 1.1.3 and earlier have no LICENSE although they declare Apache-2.0. Rendered output is unchanged.

## 1.1.3

Ships the CRDs of the custom resources it renders under `schemas/<group>/crds/`, so the kadet-hub gate dry-runs them on a kube-apiserver (QA-11). Rendered output is unchanged.

## 1.1.2

Namespaced `projectcalico.org/v3` resources without their own `namespace` get the namespace of the target being compiled. Before, they could get the default namespace of another target compiled earlier in the same Kapitan worker, so the output depended on target order.

## 1.1.1

Fails the compile when metadata.name is not a valid label value (over 63 characters), instead of rendering output the API server rejects.

## 1.1.0

- Renders the `projectcalico.org/v3` NetworkPolicy, GlobalNetworkPolicy, NetworkSet, GlobalNetworkSet, IPPool, BGPPeer and BGPConfiguration from new sections under `parameters.generators.calico`, with their Calico 3.33.0 schemas. They come from the `calico-resources` generator, which is no longer listed: move `generators.calico_resources` to `generators.calico` and compile `lib/calico`. Output keys and rendered documents are unchanged; the Installation is rendered in those targets as well.

## 1.0.0

First release on kadet-hub, migrated from kapitan-generators.

- Built for Calico 3.33.0 (Tigera operator 1.44.0). Ships the Installation, APIServer, ImageSet, Goldmane and Whisker CRD schemas of that release under `schemas/`; the kadet-hub gate validates the compiled output against them (QA-7). The ImageSet schema now comes from the operator CRD instead of a CRDs catalog snapshot.
- `variant` is no longer defaulted to `Calico`; without it the operator fills in the variant it runs as.
- A `cni` block without `type` gets the operator's default for `kubernetes_provider` (`AzureVNET` for AKS, `AmazonVPC` for EKS, `GKE` for GKE, `Calico` otherwise) instead of always `Calico`.
- `calico_network.linux_dataplane` accepts `Nftables`, as the CRD does.
- Keys in a flat `cni` block that the generator does not model, such as `specVersion` or `installMode`, pass through verbatim like those in `calico_network`. Before, they were dropped. A `cni.type` from `spec.cni` now ranks above the provider default.
- New opt-in `goldmane` and `whisker` keys render the Goldmane and Whisker resources; `whisker` without `goldmane` logs a warning.
- Whisker `notifications` defaults to `Disabled` (upstream `Enabled` calls an external API for banner text); a value from the flat key or `spec` wins.
- Fixture targets set `parameters.kapitan.vars.target`, as the gate requires. The ImageSet fixture uses the v3.33.0 image names and digests; `calico/cni` no longer exists in that release.
