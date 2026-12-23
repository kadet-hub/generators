# Published versions

Status: As-built
Code: `tools/published.py`, `.github/workflows/published.yml`
Verified against: main @ ebd30f5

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

## Open questions

None.

## Implementation inventory

| Item | Value |
|---|---|
| Comparison | `tools/published.py <index.json>`, prints state and description as JSON, the generators with a missing version on stderr |
| Workflow | `.github/workflows/published.yml`, push to `main`, hourly at minute 23, `workflow_dispatch`; `statuses: write` |
| Index | latest release `index-<serial>` of kadet-hub/registry: `index.json`, `index.json.sigstore.json` |
