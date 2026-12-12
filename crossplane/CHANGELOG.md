# Changelog

## 1.0.4

Built for Crossplane 2.5.0 and Crossplane Provider AWS 2.10.0. The Composition schema and CRD gain `spec.deletionPolicy` and `spec.unusedRevisionHistoryLimit`, the pipeline step field `function` and `resolvePolicy` on step credentials. `function` references a function package by digest, and a step takes exactly one of `function` and `functionRef`. The first three fields are alpha upstream and need a Crossplane feature flag. The Provider and Function schemas and CRDs accept an empty `package`, the Provider CRD requires a non-empty one in a separate rule, and the Function status gains `externalRevisionRefs`. The generator still fails the compile without a package. The CompositeResourceDefinition schema is unchanged, and the ProviderConfig CRDs change only in their controller-gen annotation. The upstream files the README cites support the same claims at v2.5.0 and at provider-upjet-aws v2.10.0, so their links, the Provider AWS version of the example and the fixture move to those tags. Rendered output of existing inventories is unchanged.

## 1.0.3

Built for Crossplane 2.4.3. The CompositeResourceDefinition, Composition, Provider and Function CRDs are unchanged from 2.4.2, so the shipped schemas, the `spec.package` CEL rule and rendered output are unchanged. The upstream files the README and code cite are identical at v2.4.3, and their links move to that tag.

## 1.0.2

Ships the NOTICE of provider-upjet-aws with the `aws.m.upbound.io` schemas and CRDs it vendors, in their group directory. Rendered output is unchanged.

## 1.0.1

Ships the CRDs of the custom resources it renders under `schemas/<group>/crds/`, so the kadet-hub gate dry-runs them on a kube-apiserver (QA-11). Rendered output is unchanged.

## 1.0.0

First release on kadet-hub. Renders Crossplane v2 Providers, Functions, CompositeResourceDefinitions (`apiextensions.crossplane.io/v2`), Compositions and ProviderConfigs; ships the CRD schemas of Crossplane 2.4.2 and of the `aws.m.upbound.io` ProviderConfigs of Crossplane Provider AWS 2.9.0 for QA-7. Claims are not rendered, since v2 XRDs do not support them.
