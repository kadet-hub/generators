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

  - Test: `tools/test_dependency_licenses.py`; manual: for each entry,
    `gh api repos/<owner>/<repo>/contents/?ref=<ref>` lists no NOTICE, or
    the group directory has one
  - Since: #131

On 2026-12-26 the 76 entries were 69 Apache-2.0, 6 MPL-2.0 and 1 MIT. Their
sources are 42 GitHub repositories at their pinned refs and the 4 Terraform
providers' repositories at the version's tag. The manual check above found a
root NOTICE in 5 of them, which cover the 6 groups of the implementation
inventory. The test holds these 6 groups and fails when a schema directory
has a NOTICE or LICENSE that no entry needs, or lacks one that an entry
needs. A NOTICE is needed for an MPL-2.0 entry, which must start with the
Exhibit A notice, and for an entry of these 6 groups. A LICENSE is needed
for an MIT entry and must hold the MIT permission text. talos's
`core/v1alpha1` and the Terraform extracts share a directory with other
files, so their notice is in `core/` and `terraform/`. `tools/upstream.py`
does not look for a NOTICE when it moves a ref, so a new upstream NOTICE
shows only in the manual check.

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
  row below with the licence its metadata declares.

  A licence is permissive when every term that must be met is on the allow
  list of CHK-19. In an SPDX expression one alternative of an `OR` has to
  qualify, and every term of an `AND` and the exception of a `WITH` count.
  Trove classifiers and the free-text `License` field count only when the
  metadata has no `License-Expression`, and then every classifier counts.
  An expression with parentheses or a term outside the list is refused. The
  licence is read from the installed packages' metadata.

  The owner decided on 2026-12-26 that software we only run unmodified and
  hand to no third party may carry any OSI licence. What we publish, this
  repository and the artefacts built from it, must be permissive, except
  unmodified MPL-2.0 or LGPL files whose licence notice ships with them
  (TP-2). The lock holds what the checks of this repository run (CHK-17).
  `pyproject.toml` builds no package from it (`package = false`) and no
  generator artefact contains it, so the packages below are run and not
  shipped. All five come in through Kapitan 0.36.3, the compiler the
  generators are written for, and run unmodified on CI runners and
  contributors' machines.

  | Package | Licence (metadata) | Why it is there | Why it is accepted |
  |---|---|---|---|
  | `certifi` | `Mozilla Public License 2.0 (MPL 2.0)` | CA bundle of `requests` | run unmodified in the checks, not shipped |
  | `jinja2-ansible-filters` | `GPL3` (GPL-3.0) | `copier` needs it, and Kapitan needs `copier` | run unmodified in the checks, not shipped |
  | `kapicorp-reclass` | `Artistic License` (Artistic-2.0) | Kapitan needs it | run unmodified in the checks, not shipped |
  | `pathspec` | `Mozilla Public License 2.0 (MPL 2.0)` | `copier` and `yamllint` need it | run unmodified in the checks, not shipped |
  | `yamllint` | `GPL-3.0-or-later` | Kapitan needs it | run unmodified in the checks, not shipped |

  The test compares the licence of each package with this column, so a
  licence change of a listed package fails it too. A package that would
  ship needs a permissive licence. The test fails when `package = false`
  is removed, and when a `sources.yaml` entry names a licence other than
  Apache-2.0, MIT or MPL-2.0. CHK-7 alone passes a GPL schema.

  This leaves out the tools the workflows download: shellcheck (GPL-3.0,
  inside actionlint's run), Renovate (AGPL-3.0, the image pinned by digest
  that the CHK-23 step runs unmodified in CI, not shipped) and, through
  `./check`, the registry's scanners, which the registry's `legal.md`
  covers.

  - Test: `tools/test_dependency_licenses.py`
  - Since: #303

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| MPL-2.0 groups | `rabbitmq/schemas/rabbitmq.com`, `talos/schemas/core` (`*_v1alpha1.json`), `terraform-{aws,azurerm,google,opentelekomcloud}/schemas/terraform` |
| MIT groups | `k3d/schemas/k3d.io` |
| Generator licence | `LICENSE` at the repository root, added to the artefact by the registry's `release/build.py` (registry PUB-15) |
| Upstream NOTICE carried | `prometheus-operator/schemas/monitoring.coreos.com`, `kyverno/schemas/kyverno.io`, `kyverno/schemas/policies.kyverno.io`, `multus/schemas/k8s.cni.cncf.io`, `crossplane/schemas/aws.m.upbound.io`, `rabbitmq/schemas/rabbitmq.com` |
