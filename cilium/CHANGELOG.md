# Changelog

## 1.0.6

`allow_dns` or a rule's `ports` that is not a list, such as a string or a mapping, now fails the compile, and so does a rule that is no mapping. Before, the string was read character by character: `allow_dns: "*.example.com"` rendered `matchPattern: '*'` first, which allows every DNS name, and `ports: "443"` rendered the ports 4, 4 and 3. Output is unchanged for inventories that write lists.

## 1.0.5

Built for Cilium 1.20.5. The schemas of the four kinds it renders are unchanged from 1.20.4, and their CRDs differ only in the `controller-gen.kubebuilder.io/version` annotation. The upstream files the README and code cite are identical at v1.20.5, except `ciliumnetworkpolicies.yaml`, which differs only in that annotation, and their links move to that tag. Rendered output is unchanged.

## 1.0.4

Built for Cilium 1.20.4. The schemas and CRDs of the four kinds it renders are unchanged from 1.20.3. The upstream files the README and code cite are identical at v1.20.4, and their links move to that tag. Rendered output is unchanged.

## 1.0.3

Built for Cilium 1.20.3. The schemas and CRDs of the four kinds it renders are unchanged from 1.20.2; of the Cilium CRDs only CiliumLocalRedirectPolicy changed, which the generator does not render. Rendered output is unchanged.

## 1.0.2

Ships the CRDs of the custom resources it renders under `schemas/<group>/crds/`, so the kadet-hub gate dry-runs them on a kube-apiserver (QA-11). Rendered output is unchanged.

## 1.0.1

Fails the compile when metadata.name is not a valid label value (over 63 characters), instead of rendering output the API server rejects.

## 1.0.0

First release on kadet-hub, migrated from kapitan-generators.

- Built for Cilium 1.20.2. Ships the CRD schemas of that release under `schemas/`; the kadet-hub gate validates the compiled output against them (QA-7). CiliumLoadBalancerIPPool now comes from the Cilium CRD instead of a CRDs catalog snapshot.
- New shorthands, documented with their sources in the README. Precedence, lowest first: generator defaults, `spec`, flat keys and shorthands; a flat key that overrides `spec` logs a warning.
  - Policy rule `ports: [8080, 53/UDP]` expands to a `toPorts` entry with string ports.
  - Policy `allow_dns: true` or `allow_dns: [<pattern>]` adds the kube-dns egress rule with an L7 DNS rule that `toFQDNs` needs.
  - Pool `blocks` accept `"<cidr>"` and `"<start>-<stop>"` strings.
- A CiliumL2AnnouncementPolicy that sets neither `externalIPs` nor `loadBalancerIPs` gets `loadBalancerIPs: true`. Before, such a policy announced nothing.
- Fixture targets set `parameters.kapitan.vars.target`, as the gate requires.
