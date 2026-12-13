# Changelog

## 0.1.6

Pins hashicorp/aws 6.74.0 instead of 6.72.0 in `providers.tf.json` and ships its provider schema extract under `schemas/terraform/`, so the catalog shows "Built for hashicorp/aws 6.74.0". Of the 15 resource types the generator emits, the release notes of 6.73.0 and 6.74.0 name `aws_route`, `aws_subnet`, `aws_vpc` and `aws_s3_bucket`. The first three gain the computed `igw_firewall`, `network_firewall_connectivity_type` and `network_firewall_association`, which the generator does not set. `aws_s3_bucket` sends the configured `region` as the `CreateBucket` `LocationConstraint` for a custom S3 endpoint with a non-standard region, and the generator configures no endpoint. Between the two extracts only these three attributes and the provider's `endpoints` entry `continuum` differ. Rendered output differs only in the provider version.

## 0.1.5

Pins hashicorp/aws 6.72.0 instead of 6.71.0 in `providers.tf.json` and ships its provider schema extract under `schemas/terraform/`, so the catalog shows "Built for hashicorp/aws 6.72.0". The extracts of both versions are the same, and the 6.72.0 release notes change none of the 15 resource types the generator emits. Rendered output differs only in the provider version.

## 0.1.4

Pins hashicorp/aws 6.71.0 instead of 6.69.1 in `providers.tf.json` and ships its provider schema extract under `schemas/terraform/`, so the catalog shows "Built for hashicorp/aws 6.71.0". The release notes of 6.70.0 and 6.71.0 change none of the 15 resource types the generator emits. Between the two extracts only the provider's `endpoints` block gains `bedrockdataautomation` and `securityir`. `schemas/terraform/NOTICE` no longer names the extract's version. Rendered output differs only in the provider version.

## 0.1.3

Ships the upstream licence and copyright notice of its provider schema extract: `license: MPL-2.0` in `schemas/sources.yaml` and `schemas/terraform/NOTICE`. Rendered output is unchanged.

## 0.1.2

- Pins hashicorp/aws 6.69.1 instead of 6.68.0 in `providers.tf.json` and ships its provider schema extract under `schemas/terraform/`, so the catalog shows "Built for hashicorp/aws 6.69.1". The release notes of 6.69.0 and 6.69.1 change none of the 15 resource types the generator emits; between the two extracts only the provider's `endpoints` block gains `pricingplanmanager`. Rendered output differs only in the provider version.

## 0.1.1

- Ships the hashicorp/aws 6.68.0 provider schema extract under `schemas/terraform/`, so the kadet-hub gate checks every argument of the output against it (QA-8) and the catalog shows "Built for hashicorp/aws 6.68.0".

## 0.1.0

- First release: `vpc` and `s3_bucket` bundles. Pins hashicorp/aws 6.68.0.
