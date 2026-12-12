# Changelog

## 1.1.8

Built for Prometheus Operator 0.95.2. Its CRDs change only in the `operator.prometheus.io/version` annotation, so the shipped schemas and rendered output are unchanged. The release fixes the container images for platforms other than `linux/amd64`. The upstream files the README cites are unchanged at v0.95.2 apart from version labels in the RBAC guide, and their links move to that tag. The kube-prometheus-stack links move to chart 94.5.0, the newest that ships 0.95.2. The selector values the README cites are the same as in 93.1.1, now at lines 4799 to 4898 of `values.yaml`, and the template lines are unchanged. Rendered output is unchanged.

## 1.1.7

Built for Prometheus Operator 0.95.1. Its CRDs add fields and remove none, and their kinds, versions and short names are unchanged, so the flat keys, shorthands and output keys still apply. New fields such as `extraScrapeMetrics` on Prometheus, PrometheusAgent, ServiceMonitor, PodMonitor, Probe and ScrapeConfig, or `alertmanagerConfigFileSystemMode` on Alertmanager, go into `spec`. In the CRDs, `clientAuthType` of `web.tlsConfig` and of Alertmanager `clusterTLS.server` only accepts the five Go `tls.ClientAuthType` names. A Webex receiver in an AlertmanagerConfig needs `httpConfig.authorization` or `httpConfig.bearerTokenSecret`. With `alertmanagerConfigFileSystemMode` and `alertmanagerConfigMatcherStrategy` unset, the operator now rejects an AlertmanagerConfig that references a file in the Alertmanager container, such as a Telegram `botTokenFile`, unless `alertmanagerConfiguration` names it. The upstream files the README cites say the same at v0.95.1, and their links move to that tag. The kube-prometheus-stack links move to chart 93.1.1, the newest that ships 0.95.1. The selector values and template lines the README cites are the same as in 92.3.0. Rendered output is unchanged.

## 1.1.6

Ships the Kubernetes 1.37.2 ServiceAccount, ClusterRole and ClusterRoleBinding schemas instead of 1.37.1. kubernetes-json-schema has the same files for both releases. The three files no longer end in a newline, so they match upstream byte for byte. Rendered output is unchanged.

## 1.1.5

Built for Prometheus Operator 0.94.2. Its CRDs change only in the `operator.prometheus.io/version` annotation, so the shipped schemas and rendered output are unchanged. The upstream files the README cites are unchanged at v0.94.2 apart from version labels in the RBAC guide, and their links move to that tag.

## 1.1.4

Ships the upstream NOTICE of the schemas and CRDs it vendors in their group directory (Apache-2.0 section 4(d)). Rendered output is unchanged.

## 1.1.3

Ships the Kubernetes 1.37.1 ServiceAccount, ClusterRole and ClusterRoleBinding schemas instead of 1.35.0, matching the kube-apiserver v1.37.1 the gate dry-runs against (QA-10). Apart from descriptions, the only schema change is that ClusterRoleBinding `roleRef.apiGroup` is no longer required; the generator still sets it. Rendered output is unchanged.

## 1.1.2

Ships the CRDs of the custom resources it renders under `schemas/<group>/crds/`, so the kadet-hub gate dry-runs them on a kube-apiserver (QA-11). Rendered output is unchanged.

## 1.1.1

Fails the compile when metadata.name is not a valid label value (over 63 characters), instead of rendering output the API server rejects.

## 1.1.0

- New sections `service_monitors`, `pod_monitors` and `prometheus_rules` render ServiceMonitor, PodMonitor and PrometheusRule (`monitoring.coreos.com/v1`), so the generator covers every `monitoring.coreos.com` kind the kube-prometheus-stack chart installs. Their Prometheus Operator v0.94.1 CRD schemas are added under `schemas/`.
- New shorthands (sources in README.md):
  - `selector` given as a label map becomes `{matchLabels: ...}`, like the existing `*_selector` keys;
  - `endpoints` and `pod_metrics_endpoints` accept a port name or a list of port names and endpoint objects; each name becomes `{port: <name>}`;
  - `namespace_selector: [<namespace>, ...]` becomes `{matchNames: [...]}`. Without it a monitor only discovers its own namespace; all namespaces need an explicit `{any: true}`;
  - PrometheusRule `rules: [...]` becomes one group named after the resource. Setting both `rules` and `groups` fails the compile.
- New generator-wide key `release_label` adds `release: <value>` to ServiceMonitor, PodMonitor, Probe, ScrapeConfig and PrometheusRule, the label the kube-prometheus-stack chart (92.3.0) selects them by. No default; existing inventories compile to the same output.

## 1.0.0

First release on kadet-hub, migrated from kapitan-generators.

- Ships the upstream Prometheus Operator v0.94.1 CRD schemas and the Kubernetes 1.35.0 ServiceAccount, ClusterRole and ClusterRoleBinding schemas under `schemas/`; the kadet-hub gate validates the compiled output against them (QA-7).
- Fixture targets set `parameters.kapitan.vars.target`, as the gate requires. New target `precedence` covers the merge order `spec` < flat keys and shorthands.
- New shorthands, each a plain value where the CRD needs a nested object; the full forms still pass through unchanged (sources in README.md):
  - any `*_selector` given as a label map becomes `{matchLabels: ...}`;
  - `storage: <size>` on Prometheus, PrometheusAgent and Alertmanager becomes a `volumeClaimTemplate` with that storage request;
  - Probe `prober: <host:port>` becomes `{url: ...}` and Probe `targets: [...]` becomes `{staticConfig: {static: [...]}}`.
- No defaults are added: the fields the generator could fill are already defaulted by the CRDs or the operator, or are deployment decisions such as selectors (see README.md).
