# Third-party licences and notices

Status: As-built
Code: `uv.lock`, `tools/test_dependency_licenses.py`, `*/schemas/sources.yaml`, `*/schemas/<group>/NOTICE`, `*/schemas/<group>/LICENSE`, `LICENSE`
Verified against: main @ fbe8c39

## Problem and decision

The JSON Schemas, CRDs and Terraform provider schema extracts under
`<generator>/schemas/` are copies or derivatives of upstream files, and
they ship: the registry packs the generator directory into the artefact
consumers pull. The registry gate checks the generator's own licence
(QA-2) but not the licence of schema files (QA-12), so nothing here kept
the upstream licences and notices with the copies.

On main @ 1ea7e4e, 70 of the 74 `sources.yaml` entries named a `license`.
The four Terraform provider entries did not, although all four providers
are MPL-2.0 at the pinned tags. Five upstream repositories carry a NOTICE
at the pinned ref. rabbitmq already carried the substance of its NOTICE.
prometheus-operator, kyverno, multus and crossplane did not.

A notice lives next to the files it covers, in the group directory, as
rabbitmq, talos and k3d already do. A NOTICE in the generator root would
cover groups under other licences. The notice text names no upstream
version, so a schema update does not leave it stale. The version is in
the group's `sources.yaml` entry.

## Licence field

- TP-1: Every `sources.yaml` entry MUST name `license`, the SPDX
  identifier of the upstream licence at the pinned ref.

  For a GitHub source, the upstream licence is what
  `gh api repos/<owner>/<repo>/license?ref=<ref>` reports. Where that is
  `NOASSERTION`, the licence text decides (`yannh/kubernetes-json-schema`
  is Apache-2.0). For a Terraform Registry source, the provider's
  repository at the version's tag decides.

  - Test: CHK-7 (presence and allow list); manual: compare each entry
    with the API at its ref
  - Since: #131

## Notices

- TP-2: A schema group MUST carry the upstream notice in its directory
  when its upstream is MPL-2.0 or MIT, or holds a NOTICE file at the
  pinned ref.

  MPL-2.0 groups get a `NOTICE` that starts with the Exhibit A notice and
  names the upstream source and the modification. MIT groups carry the
  upstream `LICENSE` (k3d). An upstream NOTICE is carried with its
  attribution lines. Lines that list upstream's own dependencies, which
  the schemas do not contain, are left out (kyverno). crossplane carries
  provider-upjet-aws's CC0 note, although it attributes the provider's
  Terraform components rather than the CRDs. Its last paragraph names the
  CRDs' Apache-2.0 licence, so the note's own CC0 header is not read as
  theirs.

  - Test: `tools/test_dependency_licenses.py` (partial: MIT and MPL-2.0
    groups only); manual: for each entry, `gh api
    repos/<owner>/<repo>/contents/?ref=<ref>` lists no NOTICE, or the
    group directory has one
  - Since: #131

## Generator licence

No generator directory holds a LICENSE. The registry gate accepts the one
at the repository root (QA-1), and since kadet-hub/registry#418, merged on
2026-10-30, the registry build adds it to the root of every artefact
(registry PUB-15). The registry never rebuilds a published version
(registry PUB-2), so the artefacts of versions published before carry no
licence text. Each of them declares Apache-2.0, whose section 4(a) requires
a copy of the licence with every redistribution. Only a new version ships
the LICENSE. Its tree needs no change beyond the version and the CHANGELOG
entry.

- TP-3: The artefact of every generator's latest version MUST contain the
  repository's `LICENSE` at its root.

  In index serial 108 the latest version of 16 of the 38 generators was
  published before kadet-hub/registry#418, and its artefact has no
  LICENSE. grafana 1.0.3 and velero 1.0.3 replace two of them. k3d 1.0.1,
  kind 1.0.1, docker 1.0.2, ironcore 1.0.2, loki 1.0.2, calico 1.1.4,
  keda 1.0.4, kmcp 1.0.3, kserve 1.0.3, thanos 1.0.3, strimzi 1.1.1,
  keycloak 1.1.1, cloudnative-pg 1.1.2 and ocm 0.1.1 replace the other 14.

  - Test: manual: pull the index's latest version with `oras pull
    ghcr.io/kadet-hub/<name>@<digest>`; `tar -tf <name>.tar LICENSE`
    succeeds
  - Since: #179 (grafana, velero); #180 (the other 14)

## Licences of the check environment

- TP-4: A package of `uv.lock` whose licence is not permissive MUST have a
  row below.

  The lock holds what the checks of this repository run (CHK-17). Nothing of
  it ships in a generator artefact. All five come in through
  Kapitan 0.36.3, the compiler the generators are written for, so none can
  be removed or swapped while the unit tests compile with Kapitan. Licences
  are read from the installed packages' metadata.

  | Package | Licence | Why it is there |
  |---|---|---|
  | `certifi` | MPL-2.0 | CA bundle of `requests` |
  | `jinja2-ansible-filters` | GPL-3.0 | `copier` needs it, and Kapitan needs `copier` |
  | `kapicorp-reclass` | Artistic-2.0 | Kapitan needs it |
  | `pathspec` | MPL-2.0 | `copier` and `yamllint` need it |
  | `yamllint` | GPL-3.0-or-later | Kapitan needs it |

  This leaves out the tools the workflows download: shellcheck (GPL-3.0,
  inside actionlint's run) and, through `./check`, the registry's scanners,
  which the registry's `legal.md` covers.

  - Test: `tools/test_dependency_licenses.py`
  - Since: this change

## Open questions

- OQ-1: Keep the five copyleft packages of TP-4 for commercial use? Removing
  them means testing the generators without Kapitan. Owner decision; kadet-hub/registry
  asks the same for its sandbox image.

## Implementation inventory

| Item | Value |
|---|---|
| MPL-2.0 groups | `rabbitmq/schemas/rabbitmq.com`, `talos/schemas/core` (`*_v1alpha1.json`), `terraform-{aws,azurerm,google,opentelekomcloud}/schemas/terraform` |
| MIT groups | `k3d/schemas/k3d.io` |
| Generator licence | `LICENSE` at the repository root, added to the artefact by the registry's `release/build.py` (registry PUB-15) |
| Upstream NOTICE carried | `prometheus-operator/schemas/monitoring.coreos.com`, `kyverno/schemas/kyverno.io`, `kyverno/schemas/policies.kyverno.io`, `multus/schemas/k8s.cni.cncf.io`, `crossplane/schemas/aws.m.upbound.io`, `rabbitmq/schemas/rabbitmq.com` |
