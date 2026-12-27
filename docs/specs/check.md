# Gate check

Status: As-built
Code: `check`, `tools/release.py`, `.github/workflows/check.yml`, `.github/workflows/request-review.yml`, `pyproject.toml`, `uv.lock`, `.python-version`, `ty.toml`, `.pre-commit-config.yaml`, `renovate.json`, `tools/test_dependency_licenses.py`
Verified against: main @ fbe8c39

## Problem and decision

The registry gate ([gate spec](https://github.com/kadet-hub/registry/blob/main/docs/specs/gate.md))
judges a generator only once its tag is pinned in an entry pull request, so
every finding there costs a new tag. docker 1.0.0 was tagged and failed SEC-2:
GuardDog flagged the emitted `rm -rf` of the apt lists as
`threat-filesystem-destruction`, and `./check` ran no GuardDog.

`./check <generator>` runs the gate's own scripts from a kadet-hub/registry
checkout at `REGISTRY_REF` (default `main`, what the gate runs; CI pins it,
CHK-21), and copies
none of their logic. What it cannot reproduce is what needs gVisor or the
registry entry: the syscall trace (SEC-10) and exceptions (SEC-14). No entry
has an exception today; a finding the maintainers excepted still fails
`./check`.

## Static scan

- CHK-1: `./check` MUST run the registry's `scan/static-scan` on the
  generator tree and fail on any finding.

  `static-scan` covers SEC-1 to SEC-6 and QA-3: the tree and import checks
  in the sandbox image, gitleaks, semgrep, ruff, GuardDog and ClamAV. Its
  `review:` and `warning:` lines are printed and do not fail, as in the gate.

  - Test: manual: plant a GuardDog `threat-*` string and a gitleaks token in
    a throwaway copy of a generator; `./check` fails on each
  - Since: #50

- CHK-2: `./check` MUST install the scanners at the registry's pins under its
  temporary directory, without global installs.

  gitleaks is the release tarball of `GITLEAKS_VERSION`, verified against
  `GITLEAKS_SHA256`, both read from the registry's
  `.github/actions/setup-gate/action.yml`. `GITLEAKS_VERSION` is the release tag
  with its leading `v`, as the registry pins it since registry #292; the
  tarball name carries the version without it. semgrep, GuardDog and ruff go into
  a uv virtual environment from `scan/requirements.txt` with
  `--require-hashes --no-deps`, for the Python version that file was
  compiled for. The gitleaks pin is the Linux x86-64 build and the pinned
  ClamAV image is amd64 only, so `./check` runs on Linux x86-64, like the
  gate.

  - Test: manual (as CHK-1)
  - Since: #50, #92

- CHK-9: With `GH_TOKEN` in its environment, `./check` MUST download from
  GitHub with that token. The `check` workflow MUST give it the job's
  read-only `GITHUB_TOKEN`.

  gitleaks then comes through the REST API with `gh release download`,
  because github.com ignores a token on a release download URL, and the
  sandbox image build gets the token as the secret `GH_TOKEN` for its own
  downloads from GitHub (registry GI-6). Without `GH_TOKEN`, as in a local
  run and in the `upstream` job (UPD-8), both stay anonymous and `gh` is
  not needed. GitHub rate-limits anonymous requests more tightly, and on
  2026-11-08, during its timeouts for unauthenticated users, the same
  anonymous downloads failed registry and recipes CI with HTTP 504. The
  clone of the registry stays anonymous: git sends credentials only when
  the server asks for them, which GitHub does not for a public
  repository.

  - Test: the `check` workflow on a pull request that changes `check`
    (every generator is checked, CHK-4)
  - Since: #188

ClamAV runs as in the gate, because `static-scan` runs it unconditionally and
skipping it would mean changing or copying that script. The first run pulls
the digest-pinned `clamav/clamav` image (about 390 MB); each run updates the
signatures with `freshclam`, or warns and scans with the shipped database.

## Compile

- CHK-3: `./check` MUST compile the fixture project with the registry's
  `sandbox/gate-compile`, in the sandbox image built from the registry's
  `sandbox/`, with `SANDBOX_TRACE=0`.
  - Test: manual: a fixture target that does not compile fails `./check`
  - Since: #28

## Workflow

- CHK-4: The `check` workflow MUST run `./check` for each generator a pull
  request or a push to `main` changes, and for every generator when `check`,
  `conftest.py` or `.github/workflows/check.yml` changes. A generator that
  fails its unit tests or `./check` MUST NOT stop the checks of the others.

  No other file under `.github/` reaches `./check` or the unit tests of a
  generator. It only runs the tests of `tools/`. The other workflows scan
  images, update schemas, request reviews and set the `published` status.
  Until this change any file there checked all 38 generators. #185 and
  #135 changed `images.yml` and no other workflow, and their runs took 24
  and 31 minutes. `conftest.py` sets the target that the unit tests run
  from the repository root import with (CHK-10).

  What a pull request changes is the diff between the merge commit that
  `actions/checkout` checks out and its first parent, the `main` commit
  GitHub merged the pull request into. `pull_request.base.sha` is the
  `main` commit the pull request was last synchronised with. On a pull
  request behind `main` it is older, and the diff against it also holds
  everything `main` changed since, up to every generator when that
  touches `check` or `check.yml` (#142). A push to `main` diffs against
  `github.event.before`. The step that runs the tests of `tools/` uses
  the same base.

  - Test: manual: the job log names the generators it checks
    (`generators: ...`); on a pull request behind `main` only those the
    pull request changes; on a pull request that changes only
    `request-review.yml`, none; with two broken generators, the `failed:`
    line names both
  - Since: #28, #159; `check.yml` and `conftest.py` in place of `.github/`:
    this change

- CHK-12: A pull request MUST fail the `check` workflow when its title is
  not a Conventional Commit title, or when it changes a version heading of
  the `CHANGELOG.md` or the `__version__` of a generator that the base
  holds.

  The title becomes the title of the squash commit, and the `release`
  workflow derives the generator's version from it (PUB-6 in
  [published.md](published.md)). A title is `<type>(<scope>)!: <text>`
  with the scope and the `!` optional. The type is one of `build`,
  `chore`, `ci`, `docs`, `feat`, `fix`, `perf`, `refactor`, `revert`,
  `style` and `test`, so a mistyped `feat` does not release a patch
  version unnoticed. The step reads the title through the API when it
  runs. An edited title starts no run, so the job is re-run after the edit.

  The `release` workflow writes the headings and `__version__` (PUB-7). A
  version typed in a pull request would be tagged as it stands (PUB-4), in
  place of the one the titles give. The text under a heading may change,
  and a new generator brings its first heading. The pull request of the
  `release` workflow is checked by CHK-16 instead. A push to `main` is not
  checked. The step runs last, so that it does not hide the results of the
  other checks.

  For a pull request with a single commit GitHub proposes that commit's
  title as the squash title, not the pull request's, as long as the
  repository setting `squash_merge_commit_title` is `COMMIT_OR_PR_TITLE`.
  The step does not see that title.

  - Test: `.github/workflows/check.yml`, step for CHK-12; the script:
    `tools/test_release.py` (`PullRequest`)
  - Since: #283; the title and typed versions in place of a required
    version: #301

- CHK-16: A pull request opened by the App `kadet-hub-bot` from the
  branch `chore/release` MUST fail the `check` workflow unless it changes
  exactly the files, with exactly the content, that `tools/release.py`
  computes for its base.

  This pull request merges without a person: `neat-bot` approves it and
  auto-merge lands it (PUB-7 in [published.md](published.md)). The check
  makes its content a function of `main`. Anything else on the branch
  `chore/release`, which everyone with write access can push to, fails.
  So does a pull request that is behind `main`, because the check computes
  the versions for the newest commit of `main`. The step tells the pull
  request by its author `kadet-hub-bot[bot]`, a login that only the App's
  token gets, and by its branch. The App has opened other pull requests,
  #269 for one, and CHK-12 checks those like any other. A push that changes the check itself is left to the review,
  as in every pull request.

  - Test: `.github/workflows/check.yml`, step for CHK-12; the script:
    `tools/test_release.py` (`PullRequest`)
  - Since: #301

- CHK-13: Once a week the `check` workflow MUST check every generator on
  `main`.

  The weekly run uses the newest registry `main` (CHK-21) and the newest
  scanner signatures, so a generator that passed can fail later without a change of
  its own. The weekly run shows this before the next pull request of that
  generator does. It diffs against git's empty tree, so every file counts
  as changed (CHK-4). GitHub mails a failed scheduled run to the person who
  last changed its cron line.

  - Test: manual: the job log of a scheduled run names every generator
  - Since: #280

- CHK-14: actionlint and zizmor MUST pass on `.github/` when a pull request
  or a push to `main` changes it.

  Both are release downloads at a pinned version and SHA-256, like trivy
  (IMG-2). actionlint also runs shellcheck on the `run` scripts. The
  registry lints its workflows with the same two tools (registry GI-11).

  - Test: manual: a workflow with an unquoted variable in `run` fails
    actionlint, and one with an action pinned by tag only fails zizmor
  - Since: #280

- CHK-11: A newer commit of a pull request MUST cancel the `check` run of
  its older commit. A run on a push to `main` MUST NOT be cancelled.

  The workflow's `concurrency` group is `check-<pull request number>` with
  `cancel-in-progress: true`, and any other run takes its run ID as the
  group. Before, a superseded run that checked every generator went on for
  up to 32 minutes. The run on `main` checks the merged tree, which a
  release tag is cut from.

  - Test: manual: on the pull request that introduced this, the second
    commit cancelled the run of the first
  - Since: this change

- CHK-10: The `check` workflow MUST run the unit tests of each generator
  it checks (CHK-4) that has `tests/test_*.py`, before `./check`, and fail
  when a test fails.

  Each suite runs with the command of its spec's implementation inventory,
  in the locked environment (CHK-17). A change to `pyproject.toml`, `uv.lock`
  or `.python-version` runs every suite. ocm and mutate import their
  modules by top-level name, so their suites run from the generator's
  directory. Generators with a hyphen in
  their name run with `--import-mode=importlib`, because their directory
  names are no Python identifiers. `PYTHONDONTWRITEBYTECODE=1`
  and `-p no:cacheprovider` keep bytecode and the pytest cache out of the
  tree, which the scan of the following `./check` would fail (SEC-5).

  - Test: manual: the job log names each suite it runs
    (`unit tests: <generator>`); a broken assert fails the step; a pull
    request that changes only generators without tests runs none
  - Since: #209

- CHK-15: The `k8s.py` copies of the generators MUST run the same code.
  The `body` methods of certmanager, rook-ceph and strimzi MAY differ.

  A generator ships alone and carries its own copy of the base class, so a
  fix has to reach every copy. The comparison leaves out comments,
  docstrings and type annotations. They differ today, and making them equal
  would need a new version of 14 generators without any effect.
  certmanager's `body` adds the entry's labels and annotations, rook-ceph's
  has no `rendered_name`, and strimzi's does not check the name as a label
  value, so strimzi needs no `import re`. The test checks that each of the
  three imports `re` exactly when its `body` uses it.

  - Test: `tools/test_k8s_copies.py`, run when a `k8s.py` changes
  - Since: #278

- CHK-5: The `check` workflow MUST NOT use workflow caches, as the
  registry's GI-10 requires for its own workflows.
  - Test: manual: review of `.github/workflows/check.yml`
  - Since: #39

- CHK-8: The `check` workflow MUST run `docker compose config` on
  `docker/tests/golden/compose.yml` and fail when Compose rejects it.

  The golden is the Compose file the docker generator writes for its
  fixture ([docker.md](docker.md)). The gate validates no Compose file,
  because QA-7 covers documents with `apiVersion` and `kind` only. The
  step uses the Docker Compose that the `ubuntu-24.04` runner image ships,
  so its version follows the image and is not pinned. It takes about a
  second and runs on every pull request and push.

  - Test: manual: the step's log; a golden with an unknown service key
    fails it
  - Since: #183

- CHK-6: Every pull request MUST request a review from `neat-bot`. That
  review MUST NOT be a condition for merging.

  The `request review` workflow requests `neat-bot` with the repository's
  own token when a pull request is opened, reopened or marked ready. It
  skips drafts, pull requests opened by bots, and pull requests from forks,
  whose token is read-only; on a fork the reviewer is requested by hand after
  a look at it. The `release` workflow requests `neat-bot` for its own pull
  request with the App's token, and again after every update of the
  branch, because a push dismisses the approval (PUB-7).

  `neat-bot` has write access, so its approval counts as the one approval
  the `main` ruleset requires, and a pull request can merge without an
  approval by a person. #267 did. UPD-5 keeps `GITHUB_TOKEN` from giving
  that approval.

  - Test: manual: on a new pull request the `request review` run succeeds and
    `gh pr view <n> --json reviewRequests` lists `neat-bot`;
    `gh api repos/kadet-hub/generators/collaborators/neat-bot/permission`
    reports `write`; `gh pr view 267 --json reviews` lists `neat-bot` as the
    only approval
  - Since: #105 (CODEOWNERS), #108 (workflow), #277 (write access); the
    release pull request: #301

## Pinned inputs and repository checks

- CHK-17: The Python checks of this repository MUST run in the environment
  that `uv.lock` resolves, on the interpreter `.python-version` names.

  These are the unit tests (CHK-10), the tests of `tools/`, `ty` (CHK-18)
  and `tools/upstream.py`. CI and the documented commands use
  `uv run --locked`, which fails when the lock is stale. `tools/upstream.py`
  runs with `--only-group upstream --no-default-groups`, which installs PyYAML alone in the
  interpreter that holds the App token (UPD-15). The lock holds
  development tools only; no generator ships it. `./check` installs the
  scanners from the registry's own lock (CHK-2), with `--no-config`, so
  this repository's uv settings do not apply to it. Renovate moves the direct
  pins and keeps Python on 3.12 and omegaconf on 2.4.0.dev4, the last
  version Kapitan 0.36.3 works with.

  Renovate also re-resolves the whole lock once a week (lock file
  maintenance). That update carries no release timestamp, so it does not
  wait for Renovate's `minimumReleaseAge`. `exclude-newer = "3 days"` in
  `pyproject.toml` holds the same floor instead: uv resolves no version
  published in the last three days, for direct and transitive packages
  alike.

  - Test: workflow job `check` (`uv run --locked`)
  - Since: #303

- CHK-18: The `check` workflow MUST run `ty check` on every pull request
  and push, and fail on an error.

  `ty.toml` leaves out the tests. It switches off two rules that report
  optional values of parsed YAML and regex matches. The generator files
  whose classes use attributes kadet sets at run time switch off
  `missing-attribute`, so `tools/` keeps it. Single files switch off
  further rules for findings on dynamically shaped dicts, because a fix
  there would release the generator. A rule is switched
  on again for a file when its findings are fixed.

  - Test: workflow step "Type check"; manual: a call with a wrong argument
    type in `tools/` fails it
  - Since: #303

- CHK-19: The `check` workflow MUST fail when `uv.lock` holds a package
  without a permissive licence that [third-party.md](third-party.md) does
  not list with that licence (TP-4).

  The allow list is positive: MIT, MIT-0, Apache-2.0, BSD-2-Clause,
  BSD-3-Clause, ISC, Zlib and PSF-2.0, and the classifier and free-text
  names for MIT, Apache-2.0, BSD and the PSF licence that packages of the
  lock declare.
  TP-4 says how an expression is read. A missing, unknown or compound
  licence with a term outside the list fails, such as
  `Apache-2.0 WITH Commons-Clause`.

  - Test: `tools/test_dependency_licenses.py`, run when `tools/`,
    `.github/`, `pyproject.toml`, `uv.lock` or a schema changes
  - Since: #303

- CHK-20: gitleaks MUST scan the history of the checked out commit in the
  `check` workflow, and the staged changes in the pre-commit hook.

  The workflow downloads the release at a pinned version and SHA-256, and
  redacts findings in the public log. It reads the whole history, which
  held no finding when the step was added. The hook in
  `.pre-commit-config.yaml` is pinned by commit SHA. The gate's scan of a
  generator tree (CHK-1) stays as it is.

  - Test: workflow steps "Secret scan" and "Secret scan hook", which commits
    a clean file and then a generated private key through the installed hook;
    manual: a commit that adds a private key fails the "Secret scan" step
  - Since: #303

- CHK-23: The `check` workflow MUST validate `renovate.json` with
  `renovate-config-validator --strict`, and MUST fail when Renovate extracts
  no frozen `rev:` from `.pre-commit-config.yaml` or no registry commit
  (CHK-21).

  `tools/renovate-check` runs both in the Renovate image, pinned by digest,
  with Renovate's `local` platform and `--dry-run=extract`. It needs no token
  and looks up no new versions, so it does not show that an update would be
  proposed. Renovate is AGPL-3.0 and runs unmodified in CI only
  ([third-party.md](third-party.md)).

  - Test: workflow step "Renovate config"
  - Since: #303

- CHK-21: On a pull request or a push, the `check` workflow MUST run
  `./check` with the registry commit pinned in the workflow. The `upstream`
  workflow MUST do the same. The weekly run (CHK-13) MUST use registry
  `main`.

  `./check` executes the registry's scripts, so a pull request runs reviewed
  code. Renovate proposes the new commit once a week. Until it is merged, a
  change to the gate shows only in the weekly run, in a local run of
  `./check` and in the gate itself.

  - Test: manual: the job log of a pull request prints `registry <pinned
    short SHA>`; `tools/test_workflow_policy.py` does not cover this
  - Since: #303

- CHK-22: The `check` workflow MUST upload a CycloneDX SBOM of `uv.lock`
  as the artifact `sbom` of every run.

  `uv export --format cyclonedx1.5` writes it from the lock, with every
  dependency group. The format is experimental in uv 0.13, hence
  `--preview-features sbom-export`. Dependency-Track imports the SBOM from
  the operator's side by pulling the artifact. This repository holds no
  Dependency-Track credential and uploads nothing. Registering it with the
  operator's Dependency-Track pull happens outside this repository.

  - Test: workflow step "SBOM"; manual: the artifact `sbom` of a run holds
    `sbom.cdx.json` with `"bomFormat": "CycloneDX"`
  - Since: #303

## Schema licences

- CHK-7: `./check` MUST fail when an entry of the generator's
  `sources.yaml` names no `license`, or one that is not an identifier in
  the registry's `policy/licenses.txt`.

  This is the licence gate for the vendored schemas (TP-1 of
  [third-party.md](third-party.md)). The registry's list is the one the
  gate applies to the generator's own licence (QA-2), read from the same
  checkout at `REGISTRY_REF`. A copyleft licence on that list, such as
  GPL-3.0-only, passes here as it passes there. The check runs before the
  sandbox image is built, so a missing licence fails within seconds.

  - Test: manual: in a throwaway copy of a generator, `./check` fails with
    `license` removed from an entry and with `license: WTFPL`, and passes
    with `license: GPL-3.0-only`
  - Since: #133

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Script | `check`, needs docker, git, curl, uv, yq and python3, and gh with `GH_TOKEN` (CHK-9) |
| Registry | `https://github.com/kadet-hub/registry.git` at `REGISTRY_REF`, default `main`; in CI `REGISTRY_SHA` in `check.yml` and `upstream.yml` (CHK-21) |
| Scanner pins | registry `.github/actions/setup-gate/action.yml` (gitleaks), `scan/requirements.txt` (semgrep, GuardDog, ruff), `scan/static-scan` (ClamAV image digest) |
| Workflow | `.github/workflows/check.yml`, uv via `astral-sh/setup-uv` with `enable-cache: false`; `concurrency` (CHK-11) |
| Review request | `.github/workflows/request-review.yml`, `pull_request` (CHK-6) |
| Licence allow list | registry `policy/licenses.txt`, first column (CHK-7) |
| Compose validation | `.github/workflows/check.yml`, `docker compose config --quiet` on `docker/tests/golden/compose.yml` (CHK-8) |
| Title and typed versions, release pull request | `tools/release.py --pr <base>`, the title in `TITLE`, the author in `AUTHOR`, the branch in `BRANCH` (CHK-12, CHK-16) |
| Weekly run | `.github/workflows/check.yml`, cron Monday 02:00 UTC, before the `upstream` workflow (CHK-13) |
| Workflow lint | actionlint and zizmor release tarballs, versions and SHA-256 in `.github/workflows/check.yml`, moved by Renovate (CHK-14) |
| Unit tests | `.github/workflows/check.yml`, step for CHK-10 |
| Locked environment | `pyproject.toml` (group `dev`), `uv.lock`, `.python-version` (CHK-17) |
| Type check | `ty.toml`, `ty` from the lock (CHK-18) |
| Secret scan | gitleaks release in `.github/workflows/check.yml`, hook in `.pre-commit-config.yaml`, `pre-commit` from the lock (CHK-20) |
| Renovate check | `tools/renovate-check` in `ghcr.io/renovatebot/renovate`, digest in `check.yml` (CHK-23) |
| SBOM | artifact `sbom` with `sbom.cdx.json`, CycloneDX 1.5 from `uv export` (CHK-22) |
