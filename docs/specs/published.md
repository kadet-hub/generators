# Published versions

Status: As-built
Code: `tools/published.py`, `tools/release.py`, `.github/workflows/published.yml`, `.github/workflows/release.yml`
Verified against: main @ 8dc4fe9

## Problem and decision

A merge to `main` does not publish anything. Consumers get a new version
only after its tag is pushed, a pull request in kadet-hub/registry pins it,
and the registry's `release.yml` has built, signed and indexed it. Nothing
here showed whether that happened. On 2026-12-22 the newest version of 23 of
the 38 generators was not published, 8 days after the tags were pushed.

The commit status `published` on `main` now shows it. A job that waits for
the release was rejected: two measured releases took 18 and 49 minutes after
the pin was merged, and the approval before that can take days. A scheduled
run asks again every hour instead.

Pushing the tag took an admin, and on 2026-12-24 11 of the 23 unpublished
versions had none. The `release` workflow now creates the tag on the merge
commit with a token of the GitHub App `kadet-hub-bot`, as kadet-hub/recipes
does. The owner allowed the App to create release tags here on 2026-12-24.
The pin stays with the registry's Renovate.

The version itself was still typed by hand, as the `CHANGELOG.md` heading
and as `__version__`, and CHK-12 failed a pull request without it. The pull
requests of the `upstream` workflow and of Renovate failed until a reviewer
had typed one. The `release` workflow now derives the version from the
titles of the commits on `main` and proposes the heading, the entry and
`__version__` in a pull request of its own. The review bot approves it,
auto-merge lands it, and the run of that merge creates the tags. The owner
chose both on 2026-12-24: commit titles as the source, and a pull request
as the way into `main`.

The logic is `tools/release.py`, which needs only Python and git.
kadet-hub/recipes derives its versions from commit titles in the same way,
in `check/release.py` of recipes#278. These alternatives were not taken:

| Alternative | Why not |
|---|---|
| python-semantic-release 10.7.0 | Its monorepo guide says it "does not yet support a single, workspace-level configuration definition". Each of the 38 generators would need its own configuration file, and a release is one run and one commit per generator. It pushes these commits to `main` itself, which the ruleset rejects. |
| release-please 17.13.1, manifest mode | It releases only commits with the prefix `feat`, `fix` or `deps`. A change merged as `refactor` or `chore` would reach no consumer, which CHK-12 was introduced to prevent. It also keeps a manifest of its own with one entry per generator, and runs with the App's token, which PUB-5 gives to nothing but API calls. |
| A commit to `main` by the App | It needs the App as a bypass actor of the `main` ruleset. The owner keeps that ruleset as the only way into `main` (UPD-7). |

## Status on main

- PUB-1: On every push to `main` and every hour, the `published` workflow
  MUST set the commit status `published` on the newest commit of `main`.
  It is `success` when the registry's index lists the newest `CHANGELOG.md`
  version of every generator, otherwise `pending`.

  The newest version is the whole text of the first `## ` heading. A
  heading with more than the version in it, such as a date, therefore
  counts as missing. A `CHANGELOG.md` without any such heading cannot be
  compared, so the run fails with an error that names the generator.

  The description counts the generators whose newest version is missing and
  names the version that waits longest (PUB-2). The job summary lists each
  of these generators with its oldest unpublished version. An older
  commit keeps the status it had when the next one was merged. The workflow
  writes a status only when it differs from the current one, because GitHub
  accepts 1000 per commit and context, which hourly writes reach after 41
  days.

  - Test: `tools/test_published.py`; manual: dispatch the workflow and
    compare the job summary with the index
  - Since: #274

- PUB-2: When the newest version of a generator is missing and its oldest
  unpublished version has been on `main` for more than 24 hours, the status
  MUST be `failure` and the run MUST fail.

  The oldest unpublished version is the lowest `CHANGELOG.md` heading above
  the newest version in the index, or the lowest of all headings when the
  index does not list the generator. The time counts from the commit on
  `main` that added this heading, so neither a later merge nor a later
  version of the same generator restarts it. The run then fails every hour
  until the newest version is published. A version that was skipped by then
  no longer counts.

  - Test: `tools/test_published.py`
  - Since: #274

- PUB-3: The workflow MUST verify the index with `gh attestation verify`
  against the registry's `release.yml` on `main` before it reads it. A run
  that cannot download or verify the index MUST fail and leave the status
  as it is.

  The index is the `index.json` of the registry's latest release, next to
  its Sigstore bundle. It holds the digest of every published version, so
  its attestation covers them.

  - Test: manual: `gh attestation verify` as in the workflow passes on the
    release's `index.json` and fails after a byte of it is changed
  - Since: #274

## Why the status fails after tagging

On 2026-12-26 the index, verified as in PUB-3, lacked the newest
version of 24 of the 38 generators. The oldest, 20 of them, have been on
`main` since 2026-12-13. Their tags exist on `origin`. The cause lies in
kadet-hub/registry, not in the `release` workflow here:

- The registry's `renovate.json` runs Renovate only on Mondays from 00:00
  to 05:59 Europe/Berlin (`"schedule": ["* 0-5 * * 1"]`), with
  `minimumReleaseAge: "3 days"`. A tag waits up to a week before its pin
  is proposed.
- Entry bumps never merge on their own (`automerge: false` for
  `generators/*.yaml`, registry DEC-3). A maintainer approves each one.
- Its Dependency Dashboard (registry issue 37) lists the bumps of the
  older versions under "Awaiting Schedule" and those of certmanager,
  kyverno, docker and linkerd under "Pending Status Checks", so Renovate
  sees the tags. `generators/calico.yaml` still pins `calico-v1.1.4`.
- Only one entry bump was ever opened: registry #743 (linkerd), opened on
  2026-11-30 and merged 12 days later. In the window of 2026-12-21 Renovate
  opened two pull requests, none for an entry. Why it opened no entry bump
  then is not established.

PUB-2's 24 hours therefore fail nearly every release, and the failure is
correct: consumers do not get the version. A fix needs a change in
kadet-hub/registry, such as a daily schedule for `generators/*.yaml` or a
different approval rule. This repository has no credential for that and
gets none, so the diagnosis stays here until the registry decides.

## Versions

- PUB-6: For every generator that changed on `main` after its newest
  version, outside `tests/` and `README.md`, the `release` workflow MUST
  release a new version. It is the next major version when the title of one
  of the commits that changed it marks a breaking change with `!`,
  otherwise the next minor version when one has the type `feat`, otherwise
  the next patch version.

  The commits are those since the tag of the generator's newest
  `CHANGELOG.md` version. A squash merge leaves one commit per pull request,
  with the title that CHK-12 checked. A change to `tests/` or `README.md`
  alone releases nothing, as before. The catalog shows the README of the
  latest release.

  Every other title releases a patch version, also one that is no
  Conventional Commit. The files that consumers get have changed, and a
  title on `main` cannot be corrected. The body of a commit is not read, so
  a `BREAKING CHANGE:` footer does not count.

  One title sets the level for every generator its commit changed. A pull
  request that needs a major version for one generator and a patch version
  for another is split. A breaking change of a `0.x` version releases
  `1.0.0`.

  - Test: `tools/test_release.py` (`Plan`)
  - Since: #301

- PUB-7: The workflow MUST propose each new version in a pull request from
  the branch `chore/release`: the heading `## <version>` at the top of the
  generator's `CHANGELOG.md`, followed by one list item per commit with its
  title, and the version as the value of `__version__` in the generator's
  `__init__.py`. One pull request MUST hold every version that is due.

  The registry's gate requires both at the tag: an entry for the tagged
  version (QA-1) and an equal `__version__` (QA-1a). mutate and the four
  Terraform generators assign no `__version__` and get only the entry. The
  items are in the order of the commits, oldest first.

  The pull request passes the `main` ruleset like any other. The job `tag`
  builds one commit on top of the pushed commit and points `chore/release`
  at it. It then opens the pull request or updates the open one, requests
  `neat-bot` (CHK-6) and enables auto-merge. `check` verifies that the pull
  request holds exactly the computed changes (CHK-16) and checks the
  generators in it. The approval of `neat-bot` or of a maintainer then
  merges it. Its title is `chore(release): <generator> <version>`, or
  `chore(release): <n> generators` for more than one, and its description
  lists the versions.

  Every push to `main` builds the branch again on the pushed commit, with
  the commits that came since. The ruleset merges only a branch that is up
  to date with `main`, and a push to the branch dismisses the approval, so
  the job requests `neat-bot` again each time. A run whose commit is no
  longer the newest of `main` leaves the pull request to the run of the
  newer push. The versions therefore wait while other pull requests merge
  faster than `check` and the review of the release pull request take.

  The merge is a push to `main`. In its run the generators of the pull
  request have a heading without a tag and no change after it. The run
  tags them (PUB-4) and proposes nothing, so the workflow does not start
  itself again. It never commits to `main`.

  All versions share one pull request. A generator in it that fails `check`
  therefore holds back the versions of the others until it is fixed.

  - Test: `tools/test_release.py` (`Plan`, `Workflow`); manual: after a
    merge that changes a generator, `kadet-hub-bot` opens a pull request
    `chore(release): ...`, and after its merge the tag exists
  - Since: #301

## Release tags

- PUB-4: On every push to `main`, the `release` workflow MUST create the tag
  `<generator>-v<version>` on the pushed commit for every generator whose
  newest `CHANGELOG.md` version has no tag of that name.

  The newest version is the first `## ` heading, as in PUB-1, and has the
  form `X.Y.Z`. With any other heading the run fails and names the
  generator. That generator gets no tag, the others get theirs.

  A heading without a tag comes from a merged release pull request
  (PUB-7), or it is the first version of a new generator, which its author
  writes. The tag goes on the pushed commit, not on the commit that added
  the heading. It is created only while the generator is unchanged between
  the two, outside `tests/` and `README.md`, so both hold the same code.
  After a change PUB-6 counts from the commit that added the heading, and
  the untagged version is skipped. A tag therefore never holds a change
  that its entry leaves out. The tags are lightweight. The registry
  resolves either kind to its commit.

  A run creates only tags that do not exist, so the next push or a dispatch
  of the workflow creates what a failed run left out. The `tag` job skips
  a tag that exists by the time it gets there, so re-running it after a
  failure creates the rest. A dispatch plans only on `main`. On another
  ref the run does nothing, and the `release` environment admits no other
  branch either. Re-running the run of an older commit can still tag the
  version that was the newest there. The registry's Renovate proposes only
  the highest version, so such a tag is never pinned.

  - Test: `tools/test_release.py` (`Plan`, `Workflow`); manual: after
    the merge of a release pull request, `git ls-remote --tags origin
    '<generator>-v<version>'` names the merge commit
  - Since: #292; only while the generator is unchanged: #301

- PUB-5: The key of the App `kadet-hub-bot` MUST be read only by the job
  `tag` of the `release` workflow, which MUST name the environment
  `release` and MUST NOT check out or run code of this repository.

  The App's client ID and private key are the secrets `APP_CLIENT_ID` and
  `APP_PRIVATE_KEY` of the environment `release`, which admits only
  `main`. `tools/workflow-policy` checks that for every job that reads a
  secret (UPD-6). The `tag creation` ruleset lets the App create tags
  (UPD-7), and the `release tags` ruleset lets nobody move or delete one.

  The registry's Renovate proposes every new tag as an entry bump. The key
  is therefore enough to put any commit of this repository in front of the
  registry's gate as a release. The job that holds it itself only calls the
  GitHub API. Its token is limited to this repository, to contents write
  for the tags, their releases (PUB-10) and the branch `chore/release`,
  and to pull requests write for the release pull request (PUB-7).

  - Test: `tools/test_release.py` (`Workflow`); `tools/workflow-policy`
    in the `check` workflow; manual: `gh secret list --env release -R
    kadet-hub/generators` lists both secrets
  - Since: #292

- PUB-8: The job `tag` MUST take from the job `plan` only names of the
  form `<generator>-vX.Y.Z`, files named `<generator>/CHANGELOG.md` or
  `<generator>/__init__.py`, and the CycloneDX file `sbom.cdx.json` of
  PUB-10, and MUST fail before it writes anything when it gets something
  else.

  `plan` runs `tools/release.py` with a read-only token. It hands over the
  tags to create and the versions to propose as job outputs, and the files
  it wrote as an artifact. Commit titles, which the author of a pull
  request writes, are data in all three. The `tag` job builds the commit
  from the files, and the title and description of the pull request from
  the names. A fault in `plan` can thereby put no other file into the
  release pull request.

  - Test: `tools/test_release.py` (`Workflow`), with a stub in place of
    `gh`
  - Since: #301

- PUB-10: For every tag it creates, the job `tag` MUST create a GitHub
  release of that tag with the CycloneDX SBOM of the commit's `uv.lock` as
  the asset `sbom.cdx.json`.

  `plan` writes the SBOM as CHK-22 does and hands it over as the artifact
  `sbom`. The file becomes a release asset only and never part of a
  commit. A tag that existed before the run gets no release, because its
  commit may be another one. A run that fails between the tag and the
  release therefore leaves that tag without one.

  - Test: `tools/test_release.py` (`Workflow`)
  - Since: this change

- PUB-9: A dispatch of the workflow MUST only show what it would release,
  unless its input `dry-run` is switched off.

  A tag cannot be moved or deleted, so a wrong release stays. The summary
  of every run lists the tags, the versions and the changes to the files.
  Locally, `tools/release.py` prints the same two lists and writes nothing
  without `--write`.

  - Test: `tools/test_release.py` (`Workflow`); manual: dispatch the
    workflow on `main` and compare the summary with `tools/release.py`
  - Since: #301

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Comparison | `tools/published.py <index.json>`, prints state and description as JSON, the generators with a missing version on stderr |
| Workflow | `.github/workflows/published.yml`, push to `main`, hourly at minute 23, `workflow_dispatch`; `statuses: write` |
| Release plan | `tools/release.py`, prints `tags=` and `versions=` with the names `<generator>-v<version>`; `--write` writes the `CHANGELOG.md` entries and `__version__` (PUB-4, PUB-6, PUB-7) |
| Release workflow | `.github/workflows/release.yml`, push to `main`, `workflow_dispatch` with the input `dry-run`; job `plan` with `contents: read`, job `tag` in the environment `release` |
| Release pull request | `chore/release` into `main`, opened by `kadet-hub-bot`, auto-merge by squash; files from the artifact `release` of the job `plan` (PUB-7, PUB-8) |
| Secrets | `APP_CLIENT_ID`, `APP_PRIVATE_KEY` (GitHub App `kadet-hub-bot`) in the environment `release`, deployment branch `main` only |
| Ruleset, environment | `tag creation` with the App as bypass actor and the environment `release`, declared in the organisation's Terraform configuration |
| App permissions | `kadet-hub-bot`: contents and pull requests write on this repository |
| SBOM | artifact `sbom` of the job `plan`, asset `sbom.cdx.json` of the release `<generator>-v<version>` (PUB-10) |
| Index | latest release `index-<serial>` of kadet-hub/registry: `index.json`, `index.json.sigstore.json` |
