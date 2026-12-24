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
titles of the commits on `main`, writes the heading, the entry and
`__version__` in one commit, and tags that commit. The owner chose this on
2026-12-24.

The logic is `tools/release.py`, which needs only Python and git.
kadet-hub/recipes derives its versions from commit titles in the same way,
in `check/release.py` of recipes#278. Two release tools were read first:

| Tool | Why it was not taken |
|---|---|
| python-semantic-release 10.7.0 | Its monorepo guide says it "does not yet support a single, workspace-level configuration definition". Each of the 38 generators would need its own configuration file, and a release is one run and one commit per generator. It pushes these commits itself and needs the same access to `main` (OQ-1). |
| release-please 17.13.1, manifest mode | It collects the versions in a release pull request and tags when that pull request is merged. Every release would wait for a review and a merge of its own. |

Either tool would also run with the App's token, which PUB-5 gives to
nothing but the API calls of the `tag` job.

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
  - Since: this change

- PUB-7: The workflow MUST write each new version as the heading
  `## <version>` at the top of the generator's `CHANGELOG.md`, followed by
  one list item per commit with its title, and as the value of
  `__version__` in the generator's `__init__.py`. All versions of a run
  MUST go into one commit on `main`.

  The registry's gate requires both at the tag: an entry for the tagged
  version (QA-1) and an equal `__version__` (QA-1a). mutate and the four
  Terraform generators assign no `__version__` and get only the entry. The
  items are in the order of the commits, oldest first.

  The job `tag` creates the commit with the GraphQL mutation
  `createCommitOnBranch` and names the commit that `plan` read as
  `expectedHeadOid`. GitHub signs the commit in the App's name. Its title
  is `chore(release): <generator> <version>`, with every released
  generator. When `main` has moved since `plan` read it, the mutation
  fails and nothing is tagged. The run of the newer push then releases.

  The commit is a push to `main` and starts the workflow once more. In
  that run every released generator has its tag on the newest commit and no
  commit after it, so the run writes nothing and creates no tag.

  - Test: `tools/test_release.py` (`Plan`, `Workflow`)
  - Since: this change

## Release tags

- PUB-4: On every push to `main`, the `release` workflow MUST create the tag
  `<generator>-v<version>` for every generator whose newest `CHANGELOG.md`
  version has no tag of that name. The tag goes on the commit of PUB-7, or
  on the newest commit of `main` when the run writes none.

  The newest version is the first `## ` heading, as in PUB-1, and has the
  form `X.Y.Z`. With any other heading the run fails and names the
  generator. That generator gets no tag, the others get theirs.

  A heading that the run did not write is tagged as it stands. That is the
  first version of a new generator, which its author writes, or a version
  whose tag an earlier run failed to create. It is tagged only while the
  generator is unchanged since the commit that last changed its
  `CHANGELOG.md`. After a later change PUB-6 releases the next version
  from that commit on, and the untagged version is skipped. A tag therefore
  never holds a change that its entry leaves out. The tags are lightweight.
  The registry resolves either kind to its commit.

  `plan` reads the newest commit of `main`, not the pushed one, and a run
  creates only tags that do not exist. The next push or a dispatch
  therefore creates what a failed run left out. The `tag` job skips a tag
  that exists by the time it gets there. A dispatch plans only on `main`.
  On another ref the run does nothing, and the `release` environment admits
  no other branch either.

  - Test: `tools/test_release.py` (`Plan`, `Workflow`); manual: after a
    merge that changes a generator, `git ls-remote --tags origin
    '<generator>-v<version>'` names the release commit
  - Since: #292; on the release commit: this change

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
  GitHub API. Its token is limited to this repository and to contents
  write.

  - Test: `tools/test_release.py` (`Workflow`); `tools/workflow-policy`
    in the `check` workflow; manual: `gh secret list --env release -R
    kadet-hub/generators` lists both secrets
  - Since: #292

- PUB-8: The job `tag` MUST take from the job `plan` only tag names of the
  form `<generator>-vX.Y.Z` and files named `<generator>/CHANGELOG.md` or
  `<generator>/__init__.py`, and MUST fail before it commits when it gets
  anything else.

  `plan` runs `tools/release.py` with a read-only token. It hands over the
  tag names as a job output and the files it wrote as an artifact. Commit
  titles, which the author of a pull request writes, are data in both. The
  `tag` job builds the commit from the files and its title from the tag
  names. A fault in `plan` can thereby reach no workflow and no other file
  on `main`.

  - Test: `tools/test_release.py` (`Workflow`), with a stub in place of
    `gh`
  - Since: this change

- PUB-9: A dispatch of the workflow MUST only show what it would release,
  unless its input `dry-run` is switched off.

  A tag cannot be moved or deleted, so a wrong release stays. The summary
  of the run lists the tags and the changes to the files. Locally,
  `tools/release.py` prints the same tags and writes nothing without
  `--write`.

  - Test: `tools/test_release.py` (`Workflow`); manual: dispatch the
    workflow on `main` and compare the summary with `tools/release.py`
  - Since: this change

## Open questions

- OQ-1: How does the commit of PUB-7 get past the `main` ruleset? It
  requires a pull request with one approval and a passed `check`. Its only
  bypass actor is the admin role, for pull requests. The App `kadet-hub-bot`
  is a bypass actor of `tag creation` alone, so `createCommitOnBranch` on
  `main` is rejected today. PUB-7 as written needs the App as a bypass
  actor of `main` with the mode `always`, declared in the organisation's
  Terraform configuration, and UPD-7 changes with it. The owner decides.

## Implementation inventory

| Item | Value |
|---|---|
| Comparison | `tools/published.py <index.json>`, prints state and description as JSON, the generators with a missing version on stderr |
| Workflow | `.github/workflows/published.yml`, push to `main`, hourly at minute 23, `workflow_dispatch`; `statuses: write` |
| Release plan | `tools/release.py`, prints one tag per line; `--write` writes the `CHANGELOG.md` entries and `__version__` (PUB-6, PUB-7) |
| Release workflow | `.github/workflows/release.yml`, push to `main`, `workflow_dispatch` with the input `dry-run`; job `plan` with `contents: read`, job `tag` in the environment `release` |
| Release commit | `chore(release): <generator> <version>, ...`, by `createCommitOnBranch`; files from the artifact `release` of the job `plan` (PUB-7, PUB-8) |
| Secrets | `APP_CLIENT_ID`, `APP_PRIVATE_KEY` (GitHub App `kadet-hub-bot`) in the environment `release`, deployment branch `main` only |
| Ruleset, environment | `tag creation` with the App as bypass actor and the environment `release`, declared in the organisation's Terraform configuration |
| Index | latest release `index-<serial>` of kadet-hub/registry: `index.json`, `index.json.sigstore.json` |
