# Changelog

## 2.0.0

Built for Kyverno 1.20.0. The sections of the legacy `kyverno.io` kinds are removed, because Kyverno 1.20.0 denies creates and updates of ClusterPolicy, Policy, ClusterCleanupPolicy, CleanupPolicy and PolicyException (`kyverno.io/v2`) (kyverno#17535) and no longer executes the stored ones (kyverno#18164, kyverno#18187, kyverno#18195).

- A non-empty `cluster_policies`, `policies`, `policy_exceptions`, `cluster_cleanup_policies` or `cleanup_policies` section stops the compile with a `ValueError` that names the section, the `policies.kyverno.io` section to use and the migration guide. 1.1.4 rendered them as `kyverno.io/v1` and `kyverno.io/v2`. Empty or absent sections are accepted. Kyverno names ImageValidatingPolicy for `verifyImages` rules as well, which this generator has no section for.
- The classes and helpers of these kinds, their CRDs and schemas under `schemas/kyverno.io/` with the NOTICE, and the `kyverno.io` entry of `schemas/sources.yaml` are removed. At 1.20.0 these CRDs only gained the annotation `helm.sh/resource-policy: keep`.
- Schemas of the `policies.kyverno.io` kinds, in the CRDs of every served version and in the `v1beta1` schemas: ValidatingPolicy, NamespacedValidatingPolicy, MutatingPolicy and NamespacedMutatingPolicy gain `spec.autogen.podControllers.enabled` and a description of `controllers`, also under `status.autogen.configs`. PolicyException gains `spec.validations`, compensating controls that Kyverno honours only for exceptions that reference a ValidatingPolicy (kyverno#17690); it has no flat key and is set under `spec`. GeneratingPolicy, DeletingPolicy and their namespaced variants are unchanged.
- The README drops the keys, shorthand, defaults and deprecated-key mappings of the legacy kinds with the note on `=` anchors in rule patterns, and documents the `ValueError` with the replacement sections. `v1beta1` is still the storage version of the `policies.kyverno.io` kinds at 1.20.0, so the generator keeps emitting it.
- README links: the links pinned to v1.19.2 move to v1.20.0 where the cited lines are unchanged. The links into kyverno/api move to the commit that Kyverno 1.20.0 builds against; the cited lines are unchanged except `reportResult` in `policy_exception.go`, which moved down by nine lines for the new `validations` field. The links into `api/kyverno/v1`, `pkg/engine/api/engineresponse.go` and `pkg/validation/policy` are removed with the claims about the legacy kinds. The first and last file are gone at 1.20.0, and the cited lines of `engineresponse.go` changed when Kyverno removed its `kyverno.io` handling (kyverno#18265).
- Rendered output is unchanged for inventories that use only the `policies.kyverno.io` sections.

## 1.1.4

Built for Kyverno 1.19.2. The ClusterPolicy and Policy schemas and CRDs gain an optional `filter` on `imageExtractors` entries, in rules and in the autogen status; `image_extractors` passes it through. The `policies.kyverno.io` schemas are unchanged. Rendered output is unchanged. The upstream lines the README cites are unchanged at v1.19.2, and their links move to that tag.

## 1.1.3

Ships the upstream NOTICE of the schemas and CRDs it vendors in their group directory (Apache-2.0 section 4(d)). Rendered output is unchanged.

## 1.1.2

Ships the CRDs of the custom resources it renders under `schemas/<group>/crds/`, so the kadet-hub gate dry-runs them on a kube-apiserver (QA-11). Rendered output is unchanged.

## 1.1.1

Fails the compile when metadata.name is not a valid label value (over 63 characters), instead of rendering output the API server rejects.

## 1.1.0

- Renders the `policies.kyverno.io` kinds of Kyverno 1.19.1 at their storage version `v1beta1`: ValidatingPolicy, MutatingPolicy, GeneratingPolicy and DeletingPolicy with their namespaced variants under `validating_policies`, `namespaced_validating_policies`, `mutating_policies`, `namespaced_mutating_policies`, `generating_policies`, `namespaced_generating_policies`, `deleting_policies` and `namespaced_deleting_policies`, and PolicyException under `cel_policy_exceptions`. Their schemas ship under `schemas/policies.kyverno.io/`.
- `match_kinds` on these kinds expands to `matchConstraints.resourceRules` for the GA built-in kinds of Kubernetes 1.37.1. No Kyverno defaults are added; the README lists them with sources.
- ClusterPolicy and Policy render the deprecated `failure_policy` and `webhook_timeout_seconds` as `webhookConfiguration.failurePolicy` and `webhookConfiguration.timeoutSeconds`, and `validation_failure_action` as each validate rule's `failureAction`, unless a validate rule sets its own `failureAction` or the policy has `validation_failure_action_overrides` or a `verifyImages` rule. Output changes only for inventories that set these keys, with the same effect in Kyverno.
- `failure_policy` or `webhook_timeout_seconds` together with the same field in `webhook_configuration` now stops the compile; Kyverno's admission already rejected such a policy.
- `generate_existing_on_policy_update` renders as `generateExisting` in each generate rule that sets none. 1.0.0 emitted `spec.generateExistingOnPolicyUpdate`, which Kyverno 1.19.1 rejects even when it is `false`.
- A key that a `policies.kyverno.io` kind does not take, such as `match_kinds` on a PolicyException, stops the compile.

## 1.0.0

First release on kadet-hub, migrated from kapitan-generators.

- Built for Kyverno 1.19.1. Ships the CRD schemas of that release under `schemas/`; the kadet-hub gate validates the compiled output against them (QA-7).
- Emits the storage versions `kyverno.io/v1` and `kyverno.io/v2`, which Kyverno 1.19.1 marks deprecated in favour of the `policies.kyverno.io` CEL kinds; the API server prints a deprecation warning, and the CEL kinds are planned as a follow-up.
- `match_kinds: [<kind>, ...]`, so far only accepted on rules, now also works on PolicyException, ClusterCleanupPolicy and CleanupPolicy and expands to `match.any[].resources.kinds`. It overrides `spec.match` and logs a warning.
- No defaults are added; `validationFailureAction` stays at Kyverno's default `Audit` unless set.
- The README documents that the reclass-rs backend strips the `=` of Kyverno equality anchors such as `=(field)`.
- Fixture targets set `parameters.kapitan.vars.target`, as the gate requires.
