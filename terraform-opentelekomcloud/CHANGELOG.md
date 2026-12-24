# Changelog

## 0.2.1

A bucket key without a value keeps its default. Before, `versioning:` with nothing after it rendered `null`, which Terraform reads as not set, so the provider's default applied in place of `true`. An empty `kms.create_key:` rendered no KMS key for the bucket. `noncurrent_expiration_days` and `abort_multipart_days` still read `null` as "no rule".

Output is unchanged for inventories without empty bucket keys.

## 0.2.0

An unknown inventory key logs a warning that names it and where it is. Before, it was ignored without a message and the default applied. Rendered output is unchanged.

## 0.1.5

Pins opentelekomcloud/opentelekomcloud 1.37.14 instead of 1.37.12 in `providers.tf.json` and ships its provider schema extract under `schemas/terraform/`, so the catalog shows "Built for opentelekomcloud/opentelekomcloud 1.37.14". The extracts of both versions are the same, and the release notes of 1.37.13 and 1.37.14 name none of the seven resource types the generator emits. The 1.37.13 fix that always reads the default WORM retention policy during bucket refresh concerns `worm_policy`, which the generator does not set. Rendered output differs only in the provider version.

## 0.1.4

Pins opentelekomcloud/opentelekomcloud 1.37.12 instead of 1.37.11 in `providers.tf.json` and ships its provider schema extract under `schemas/terraform/`, so the catalog shows "Built for opentelekomcloud/opentelekomcloud 1.37.12". The extracts of both versions are the same, and the 1.37.12 release notes name none of the seven resource types the generator emits. Rendered output differs only in the provider version.

## 0.1.3

Pins opentelekomcloud/opentelekomcloud 1.37.11 instead of 1.37.10 in `providers.tf.json` and ships its provider schema extract under `schemas/terraform/`, so the catalog shows "Built for opentelekomcloud/opentelekomcloud 1.37.11". The extracts of both versions are the same, and the 1.37.11 release notes name none of the seven resource types the generator emits. `schemas/terraform/NOTICE` no longer names the extract's version. Rendered output differs only in the provider version.

## 0.1.2

Ships the upstream licence and copyright notice of its provider schema extract: `license: MPL-2.0` in `schemas/sources.yaml` and `schemas/terraform/NOTICE`. Rendered output is unchanged.

## 0.1.1

- Ships the opentelekomcloud/opentelekomcloud 1.37.10 provider schema extract under `schemas/terraform/`, so the kadet-hub gate checks every argument of the output against it (QA-8) and the catalog shows "Built for opentelekomcloud/opentelekomcloud 1.37.10".

## 0.1.0

- First release: `network` (VPC, subnets, NAT gateway, EIP, SNAT rules) and `bucket` (OBS bucket with KMS key and lifecycle rule). Pins opentelekomcloud/opentelekomcloud 1.37.10.
