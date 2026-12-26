# Upstream schema updates

Status: As-built
Code: `tools/upstream.py`, `tools/workflow-policy`, `.github/workflows/upstream.yml`
Verified against: main @ fbe8c39

## Problem and decision

Each generator ships the JSON Schemas of the software it targets in
`<generator>/schemas/`, and `schemas/sources.yaml` names the software,
version and pinned upstream URL of each schema group. Some also ship the
CRDs of their kinds in `schemas/<group>/crds/` under the same entry (QA-12
of the registry's [gate spec](https://github.com/kadet-hub/registry/blob/main/docs/specs/gate.md)).
The catalog's "Built for" comes from these entries. Nothing notices when
upstream releases a new version, so schemas, CRDs and "Built for" fall
behind until someone checks by hand.
Renovate cannot close the gap: a version bump in `sources.yaml` without
regenerated schema files is wrong, and the hosted Renovate app runs no
post-upgrade commands.

A weekly workflow compares every `sources.yaml` entry with the latest
upstream release. The groups whose schemas regenerate mechanically and pass
`./check` go into a pull request, the rest into an issue; one generator can
have both. The pull request is a proposal: the reviewer still checks the generator's
defaults and code against the new release, and sets the type in its title
to the release it needs before merging (UPD-14).

## Detection

- UPD-1: The workflow MUST run weekly and on manual dispatch, and MUST
  report every `sources.yaml` entry whose upstream has a newer release than
  the entry's `version`.

  Where the newer release comes from depends on the `source`:

  | Source | Newer release |
  |---|---|
  | GitHub `tree` or `blob` URL at a release tag, of CRD YAML or of an OpenAPI v3 JSON document | the repository's highest release that is neither pre-release nor draft |
  | kubernetes-json-schema at a commit | the highest Kubernetes release (`kubernetes/kubernetes`) |
  | Terraform Registry provider URL | the provider's highest version in the Terraform Registry |
  | GitHub URL at a commit (`version: main@<sha>`) | the repository's first release, if one exists by now |

  A repository without releases falls back to its tags, for example
  `keycloak/keycloak-k8s-resources`. Versions are compared as semantic
  versions after stripping the tag prefix the current ref uses (`v`,
  `edge-`, none); a tag with a pre-release suffix does not count.

  The highest version counts, not GitHub's latest flag, because some
  projects publish patch releases of older lines after a newer release
  (`tigera/operator` v1.40.16 after v1.44.0).

  A source of several space-separated URLs, with their versions separated
  by ` / ` in `version`, is checked per URL. A single `version` applies to
  every URL, and the label shows it once while all URLs share it. A source matching none of the
  rows is reported as unchecked in the workflow log.

  - Test: `tools/test_upstream.py`
  - Since: #39, #43, #56

## Regeneration

- UPD-2: The workflow MUST regenerate a schema group only if regenerating
  it at the entry's current ref reproduces the committed schema files and
  CRD files byte for byte.

  The schemas of the existing generators were produced by several hands:
  most carry top-level `$id`, `$schema` and `title` annotations or a
  rewritten `description`, and some are written without indentation to stay
  below the 1 MiB file limit (`installation_v1.json` of calico). Regeneration
  keeps these, and the reproduction check proves the tool reads the same
  upstream files and applies the same transformation before it is trusted
  with a new release. A group that does not reproduce becomes an issue
  (UPD-4).

  Regeneration reads the CRD YAML files under the source path at the new
  tag, takes the `openAPIV3Schema` of each `<kind>_<version>.json` already
  in the group directory, adds `apiVersion`, `kind` and `metadata` where
  missing and closes it like kubeconform strict mode (`additionalProperties:
  false` on every node with `properties`, except preserve-unknown-fields
  nodes and `allOf`/`anyOf`/`oneOf`/`not` branches). It adds no kinds and
  no versions; a kind or version missing at the new tag is an issue.
  CustomResourceDefinition documents without `spec.versions`, such as the
  conversion and CA-injection patches next to KServe's CRDs, are skipped.

  A source ending in `.json` is read as an OpenAPI v3 document instead. An
  aggregated API server such as IronCore's serves its kinds without CRDs
  and publishes one such document per API group version
  (`gen/v3/apis__<group>__<version>_openapi.json`). For each
  `<kind>_<version>.json` regeneration takes the component schema whose
  `x-kubernetes-group-version-kind` names that kind and version, copies
  every component it references, directly or through other components,
  under `definitions` sorted by name with `$ref` rewritten from
  `#/components/schemas/` to `#/definitions/`, and closes the schema and
  each definition as above. A JSON document without components, such as
  k3d's JSON Schema source, yields no schema and does not reproduce.

  Each schema file keeps the committed file's top-level `$id`, `$schema`,
  `title` and `description`, where present, and its layout: the same
  indent, or compact if the committed file is a single line. Keys are
  sorted if the committed file's keys are sorted at every level; otherwise
  they keep the upstream order, with the top level in the committed file's
  order.

  Each committed CRD file, `crds/<plural>.yaml` or `crds/<plural>.json`,
  is regenerated from the CustomResourceDefinition with the group as
  `spec.group` and that `spec.names.plural` in the YAML files under the
  source path, in the form QA-12 decides: the upstream file byte for byte when it holds no other
  document and is at most 1 MiB, otherwise the CRD as compact JSON with
  keys in upstream order, non-ASCII characters escaped and a final newline.
  Empty documents do not count, as in the gate. The form follows the
  upstream file at each tag, so a CRD that grows past 1 MiB or moves into a
  file with other documents replaces `<plural>.yaml` with `<plural>.json`,
  and the other way round. Regeneration adds no CRD files; a CRD missing at
  the new tag is an issue. An OpenAPI v3 source has no CRDs, so a CRD file
  in its group does not reproduce.

  A kubernetes-json-schema source names the `v<version>-standalone-strict`
  directory of one Kubernetes release at a commit. Its files are already
  closed and are copied byte for byte: the group's `<kind>_<version>.json`
  is the directory's `<kind>-<version>.json` for `core` and
  `<kind>-<first label of the group>-<version>.json` otherwise, such as
  `deployment-apps-v1.json`. At a newer release the source moves to the
  repository's newest commit and that release's directory. Until
  kubernetes-json-schema publishes the directory, every file is missing at
  the new release.

  A group directory can hold another entry's schemas next to these, as
  talos `core/` holds the Talos kinds next to `secret_v1.json`. A committed
  file that the directory lacks at the current commit belongs to the other
  entry and stays as it is. At least one file has to reproduce.

  A Terraform Registry source has one extract per provider version,
  `<namespace>_<type>_<version>.json` in `schemas/terraform/`, the
  directory all providers of a generator share (registry QA-8).
  Regeneration runs `terraform init` and `terraform providers schema
  -json` for the provider at the version in the `TERRAFORM_IMAGE` that
  the registry's `tf-schema-verify` workflow pins on `main`. QA-9
  recomputes the extract with that image, so both use the same Terraform
  version. Regeneration keeps the provider configuration and the resource
  and data source types of the committed extract and writes them as the
  registry's `sandbox/tf_schema.py extract` does: indent 1, sorted keys,
  final newline. At a newer version the extract takes that version's file
  name and replaces the old file. A type missing at the new version is an
  issue.

  The registry gate compares neither JSON Schemas nor CRD files with
  upstream, so the reproduction is what ties a committed CRD file to its
  source before a new release replaces it. CRDs that upstream keeps only
  in Go code or Helm templates, such as CDI's and Linkerd's, have no file
  to copy; their sources stay not regenerable (UPD-4).

  - Test: `tools/test_upstream.py`
  - Since: #39, #40, #43, #61, #158, #160

## Pull requests and issues

- UPD-3: For the groups of a generator that regenerate, the workflow MUST
  add one commit to the branch `upstream/batch` if `./check` passes with
  them, and MUST open one pull request from that branch per run, or push
  to its open one.

  A generator's commit changes those groups' schema and CRD files, their
  `version` and `source` in `sources.yaml`, and their versions in the
  README's "Built for" line. It does not bump the generator version or
  edit the CHANGELOG. The body has one section per generator with each
  group's version before and after and the tail of `./check`.

  While the pull request is open, a run starts from its branch. A
  generator it already proposes is up to date there, commits pushed to the
  branch stay, and a newer release becomes a new commit on top, with its
  section as a comment on the pull request. Without an open pull request
  the branch starts from `main` and is force-pushed. A run with
  `--dry-run` compares the checkout it runs in, not the open branch.

  One pull request per generator left 22 open at once on 2026-12-07. Under
  the `main` ruleset every merge left the others behind, and updating
  each one dismissed its approval, so each merge cost a review round of
  every other one.

  For a Terraform provider the pull request MUST also move the provider
  pin in the generator's code, so that `./check` validates the fixtures
  against the new extract (QA-8). With the old pin `./check` prints
  `review: ... no schema for <provider> <old version>` and validates
  nothing against it. The pull request replaces the old provider version
  everywhere in the generator's `__init__.py`, which holds the pin, and
  its `README.md`, and in the generator's row of the repository README.
  The replacement goes by the version string, so another version in these
  files that equals it moves too.

  - Test: `tools/test_upstream.py`
    (`test_pull_request_moves_the_provider_pin`); manual: dispatch the
    workflow
  - Since: #39, #61, #160; one pull request per run: #263

- UPD-4: For the groups of a generator whose newer release cannot be
  proposed in a pull request, the workflow MUST open one issue, or update
  its open one, titled `[upstream] <generator>: <software> <version>`.

  A generator can have this issue and the pull request of UPD-3 at the same
  time. Several software versions in one title are joined with `, `. The
  causes are: the group does not reproduce (UPD-2), its source is not
  regenerable (Go code, Helm templates), a kind, version, CRD or Terraform
  type is missing at the new tag, or `./check` fails with the regenerated
  groups. The body names the cause per group and, for a failing check, its
  tail.

  - Test: `tools/test_upstream.py`
  - Since: #39, #61, #158, #160

## Reviewing an upstream pull request

The pull request of UPD-3 proves only that the regenerated schemas accept
the generator's fixtures. It does not show whether the README, the code or
the fixtures still describe the new release, and it cannot see behaviour
that upstream changed outside the CRDs. The maintainer reviews it in the
order below and pushes the result to the `upstream/batch` branch.
A push does not start a new neat-bot review, so the maintainer requests
neat-bot again afterwards.

- UPD-9: Before the merge, the generator MUST NOT name the previous
  upstream version anywhere outside its CHANGELOG and its schema files,
  unless the sentence is about that version.

  The pull request moves only the "Built for" line. The old version
  remains in README prose, in upstream links pinned to a tag, in
  docstrings and code comments, in error messages, in comments in
  `sources.yaml` and in fixture values. Calico #217 still named 3.33.0
  in all of these.

  - Test: manual: `git grep -n -e <old version> -- <generator>
    ':!<generator>/schemas' ':!<generator>/CHANGELOG.md'` prints only
    lines about that version
  - Since: #233

- UPD-10: A README link pinned to the previous tag MUST move to the new tag
  only after its cited file and line range shows the same content at the
  new tag. Otherwise the claim it supports is checked again at the new tag
  and rewritten.

  `gh api repos/<owner>/<repo>/compare/<old>...<new>` lists the changed
  files, but its file list stops at 300 files. For a large release compare
  the cited line range of both raw files instead. A file that no longer
  exists at the new tag means the code moved or was removed, as
  `api/kyverno/v1` and `pkg/validation/policy` did in Kyverno 1.20.0.

  - Test: manual: for every pinned link, the line range at the old and the
    new tag is identical, or the claim was re-checked
  - Since: #233

- UPD-11: Fixture and README values that belong to one upstream release,
  such as image digests and release-named resources, MUST be taken from
  the new release.

  Calico's ImageSet must be named `calico-<release>` and lists that
  release's image digests. The digests are the image index digests that
  the registry returns for the release tag (`docker-content-digest` of the
  manifest list). Before replacing them, confirm that the old fixture
  values match the old tag under the same method.

  - Test: manual: the registry returns the fixture's digests for the new
    tag
  - Since: #233

- UPD-12: The maintainer MUST read the upstream release notes for kinds or
  versions that are removed, rejected at admission or no longer acted on,
  in addition to the schema diff.

  A CRD can stay served while upstream stops accepting or executing its
  objects. The schemas then regenerate, `./check` passes and the pull
  request looks harmless. Kyverno 1.20.0 keeps the `kyverno.io` CRDs but
  denies creates and spec updates of their policies (kyverno#17535) and no
  longer executes them (kyverno#18164).

  - Test: manual: the pull request names the release notes it read
  - Since: #233

- UPD-13: If the new release removes, rejects or stops acting on a kind
  the generator renders, the generator MUST get a major version that
  fails the compile with a `ValueError` for that kind's section. The error
  names the section and the upstream migration path.

  A section that is silently dropped removes a policy or a resource from
  the cluster without any message. Keeping the section renders objects
  the new release rejects or ignores. The CRDs and schemas of such a kind
  leave the generator in the same release, together with their
  `sources.yaml` entry.

  - Test: the generator's unit test for the rejected section
  - Since: #233

- UPD-14: Before the merge, the maintainer MUST set the type in the pull
  request's title to the release the update needs.

  The `release` workflow derives the version of every generator in the
  pull request from that title (PUB-6 in [published.md](published.md)). The
  workflow opens it as `fix(upstream)` and adds its commits as
  `fix(<generator>): update schemas to ...`, a patch release, which fits a
  change only to schemas, README or fixtures. The commits carry the type
  too, because GitHub proposes the title of a pull request's only commit
  for the squash commit (CHK-12). A new inventory key is
  `feat`, a minor release. UPD-13 requires `!`, a major release. A
  generator that needs a higher release than the rest of the batch moves
  to a pull request of its own. The pull request's description names the
  schema changes per kind, the README changes, and whether rendered output
  changes for inventories that do not use the change.

  - Test: `tools/test_upstream.py` for the title the workflow opens with;
    manual: the title of the merged commit on `main`
  - Since: #233; the title in place of a typed version: #301

## Credentials

- UPD-5: The workflow MUST authenticate with a token of the kadet-hub GitHub
  App, scoped to this repository with contents, pull requests and issues
  write, and MUST NOT use workflow caches.

  `GITHUB_TOKEN` cannot open pull requests here: the repository setting that
  allows it also lets Actions approve pull requests, which would satisfy the
  one-approval rule of the `main` ruleset. Pull requests opened with
  `GITHUB_TOKEN` also do not trigger the `check` workflow; App tokens do.
  The App's client ID and private key are the secrets `APP_CLIENT_ID` and
  `APP_PRIVATE_KEY` of the environment `upstream` (UPD-6); the token
  action's `app-id` input is deprecated in favour of `client-id`.

  `tools/upstream.py` reads the API through `gh` with that token, and the
  files on raw.githubusercontent.com with it as a Bearer header, which is
  sent only to that host. Anonymous reads get GitHub's tighter limit for
  unauthenticated requests. The upstream repositories already accept the
  token for the API reads of the weekly runs.

  - Test: manual: dispatch the workflow and confirm the pull request runs `check`;
    `tools/test_upstream.py` (`Get`) for the raw reads
  - Since: #39; raw reads with the token: #188

- UPD-6: The `upstream` job MUST name the environment `upstream`, whose
  deployment branch policy admits only the branch `main`, and the App's
  client ID and private key MUST be secrets of that environment, not of
  the repository.

  A repository secret reaches a workflow on any branch, and the maintainer
  and Renovate can push workflows. An environment secret reaches only a
  job that names the environment, and GitHub sends such a job to a runner
  only when its ref matches the policy. With the key, anyone holds the
  App's contents, pull request and issue write until the key is rotated.

  `tools/workflow-policy` fails the `check` workflow when a job that reads
  a secret other than `GITHUB_TOKEN`, or holds `contents`, `packages`,
  `id-token`, `attestations` or `pages` write, names no environment, names
  one whose policy admits anything but `main`, or is part of a
  `pull_request_target` workflow, where GitHub evaluates the policy
  against the default branch. A job reads a secret when an expression
  names one, in any case, or passes the whole `secrets` context, as
  `toJSON(secrets)` does. The check also fails when `yq` or `jq` cannot
  read a workflow. Where a secret is stored the check cannot see: listing
  secrets needs a permission `GITHUB_TOKEN` cannot hold.

  - Test: `tools/workflow-policy` in the `check` workflow,
    `tools/test_workflow_policy.py`; manual:
    `gh api repos/kadet-hub/generators/actions/secrets` lists neither secret
  - Since: #87

- UPD-8: The workflow MUST run `./check` and the Terraform providers of
  UPD-2 without `GH_TOKEN` and `GITHUB_TOKEN` in their environment.

  `./check` runs the registry's scripts from `REGISTRY_REF`, the commit
  the workflow pins (CHK-21), and builds and runs containers. With
  the App token in its environment, any of that could push to this
  repository and open pull requests and issues. `./check` needs no token,
  because it clones the public registry anonymously.

  A provider is third-party code, which the registry runs only in a job
  without write permissions (QA-9). Here it runs in the job that holds the
  App token, so `terraform` and the provider run in a container, which
  gets none of the job's environment and does not see its processes.

  - Test: `tools/test_upstream.py` (`test_check_runs_without_the_token`,
    `test_provider_runs_in_a_container_without_the_environment`)
  - Since: #136, #160

- UPD-15: The workflow MUST run `tools/upstream.py` with the dependency
  group `upstream` of `pyproject.toml` only, which holds PyYAML.

  The script runs with the App token and needs only PyYAML. Every other
  locked package could run code in that interpreter through a `.pth` file
  at start-up, and the default group `dev` holds 89 of them.

  - Test: manual: the log of the step installs one package
  - Since: this change

## Branches and tags

- UPD-7: Rulesets MUST restrict creating, updating and deleting branches
  other than `main` to the admin role, branches under `upstream/` to the
  `kadet-hub-upstream` App and the admin role, branches under `renovate/`
  to Renovate and the admin role, and creating tags to the `kadet-hub-bot`
  App and the admin role.

  Renovate holds `contents` and `workflows` write on every repository of
  the organization. The `renovate branches` ruleset admits it to
  `renovate/` only, as REV-3 does in kadet-hub/registry. A workflow it
  pushes there gets no App key, because the `upstream` environment admits
  only `main` (UPD-6). The App holds `contents` write without
  `workflows`; without the tag rule its key could create a release tag
  `<generator>-v<semver>` on any commit the repository holds, such as an
  unmerged branch, and the registry's Renovate would propose that tag as
  an entry bump. The `release` workflow creates the release tags with the
  key of a second App, `kadet-hub-bot`, which only its job `tag` reads
  (PUB-5 in [published.md](published.md)). The same job pushes the branch
  `chore/release` and opens the release pull request from it (PUB-7),
  which needs the approval and the `check` of the `main` ruleset like any
  other. The `release
  tags` ruleset, which blocks updating and deleting `*-v*` tags with no
  bypass, stays as it is, and so does the `main` ruleset.

  The rulesets do not limit the maintainer, and they do not stop the App
  from pushing what it likes to `upstream/` branches; the `main` ruleset's
  review is the control there.

  - Test: manual: `gh api repos/kadet-hub/generators/rulesets` lists
    `branches`, `upstream branches`, `renovate branches` and `tag creation`,
    and `gh api repos/kadet-hub/generators/rulesets/<id of branches> --jq
    .conditions.ref_name.exclude` lists `refs/heads/main`,
    `refs/heads/upstream/**/*` and `refs/heads/renovate/**/*`; `--jq
    .bypass_actors` on the id of `tag creation` lists the admin role and
    the App 5758807, `kadet-hub-bot`
  - Since: #87; `renovate/` branches: not met yet; tags by `kadet-hub-bot`:
    #292

## Open deviations

| Requirement | Deviation |
|---|---|
| UPD-7 | The `renovate/` clause, added in #185, fails its Test on 2026-11-07. The repository has no `renovate branches` ruleset, and the exclude list of `branches` lacks `refs/heads/renovate/**/*`, so Renovate cannot push to `renovate/`. The rulesets come from the organization's Terraform config. |
| UPD-7 | On 2026-12-24 the exclude list of `branches` also holds `refs/heads/fix/**/*`, `feat/**/*`, `chore/**/*` and `docs/**/*`, so everyone with write access creates, updates and deletes branches there. The `release` workflow's branch `chore/release` relies on that (PUB-7). |

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Script | `tools/upstream.py`. The `check` workflow runs its tests, `tools/test_upstream.py`, when `tools/`, `.github/` or a `<generator>/k8s.py` changes |
| Workflow | `.github/workflows/upstream.yml`, cron weekly Monday 03:00 UTC, `workflow_dispatch` |
| Terraform image | `TERRAFORM_IMAGE` in the registry's `.github/workflows/tf-schema-verify.yml` on `main`, run with docker |
| Branch | `upstream/batch` |
| Issue title | `[upstream] <generator>: <software> <version>` |
| Secrets | `APP_CLIENT_ID`, `APP_PRIVATE_KEY` (GitHub App) in the environment `upstream`, deployment branch `main` only |
| Rulesets, environment | `branches`, `upstream branches`, `renovate branches`, `tag creation` and the environment `upstream`, declared in the organisation's Terraform configuration |
| Workflow policy | `tools/workflow-policy`, run by the `check` workflow |
