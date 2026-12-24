# Published versions

Status: As-built
Code: `tools/published.py`, `tools/release-tags`, `.github/workflows/published.yml`, `.github/workflows/release.yml`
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

## Release tags

- PUB-4: On every push to `main`, the `release` workflow MUST create the tag
  `<generator>-v<version>` on the pushed commit for every generator whose
  newest `CHANGELOG.md` version has no tag of that name.

  The newest version is the first `## ` heading, as in PUB-1, and has the
  form `X.Y.Z`. With any other heading the run fails and names the
  generator. That generator gets no tag, the others get theirs.

  The tag goes on the pushed commit, not on the commit that added the
  heading. Between the two, CHK-12 lets a pull request change only
  `README.md` and `tests/` of the generator, so both hold the same code.
  CHK-12 compares with the tip of `main`, and the ruleset of `main` takes
  a change only as a pull request whose branch holds that tip. A pull
  request that an administrator merges past a failed `check` is not held
  to this. The tags are
  lightweight. The registry resolves either kind to its commit.

  A run creates only tags that do not exist, so the next push or a dispatch
  of the workflow creates what a failed run left out. The `tag` job skips
  a tag that exists by the time it gets there, so re-running it after a
  failure creates the rest. A dispatch plans only on `main`. On another
  ref the run does nothing, and the `release` environment admits no other
  branch either. A version that was
  replaced before a run tagged it gets no tag. Re-running the run of an
  older commit can still tag the version that was the newest there. The
  registry's Renovate proposes only the highest version, so such a tag is
  never pinned.

  - Test: `tools/test_release_tags.py` (`ReleaseTags`); manual: after a
    merge that adds a version, `git ls-remote --tags origin
    '<generator>-v<version>'` names the merge commit
  - Since: #292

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
  registry's gate as a release. The job that holds it gets the tag names
  from the job `plan`, which reads the repository with a read-only token,
  and itself only calls the GitHub API. Its token is limited to this
  repository and to contents write.

  - Test: `tools/test_release_tags.py` (`Workflow`); `tools/workflow-policy`
    in the `check` workflow; manual: `gh secret list --env release -R
    kadet-hub/generators` lists both secrets
  - Since: #292

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Comparison | `tools/published.py <index.json>`, prints state and description as JSON, the generators with a missing version on stderr |
| Workflow | `.github/workflows/published.yml`, push to `main`, hourly at minute 23, `workflow_dispatch`; `statuses: write` |
| Missing tags | `tools/release-tags`, prints one tag per line |
| Release workflow | `.github/workflows/release.yml`, push to `main`, `workflow_dispatch`; job `plan` with `contents: read`, job `tag` in the environment `release` |
| Secrets | `APP_CLIENT_ID`, `APP_PRIVATE_KEY` (GitHub App `kadet-hub-bot`) in the environment `release`, deployment branch `main` only |
| Ruleset, environment | `tag creation` with the App as bypass actor and the environment `release`, declared in the organisation's Terraform configuration |
| Index | latest release `index-<serial>` of kadet-hub/registry: `index.json`, `index.json.sigstore.json` |
