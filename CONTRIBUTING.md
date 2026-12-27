# Contributing

You can report a problem with a generator, change one, or take over an
upstream update that the automation could not finish. All of it ends in a
pull request, described at the end.

To publish a generator of your own, start from
[generator-template](https://github.com/kadet-hub/generator-template) in
your own repository and list it as the registry's
[CONTRIBUTING.md](https://github.com/kadet-hub/registry/blob/main/CONTRIBUTING.md)
describes. A generator you would like someone else to write is requested
with the registry's
[generator request form](https://github.com/kadet-hub/registry/issues/new?template=generator-request.yml).

## Reporting a problem

Problems, questions and requests for a key go into an issue here. The
inventory block you compiled and the output you expected help most. A
vulnerability goes through private reporting, as [SECURITY.md](SECURITY.md)
describes.

## Changing a generator

Where [docs/specs/README.md](docs/specs/README.md) lists a spec for the
generator, the change starts there. The first commit of the pull request
adds or edits the requirement with its `Test:` line, and a last commit
sets `Since:` to the pull request's number. Requirement IDs are never
renumbered. [#184](https://github.com/kadet-hub/generators/pull/184) is a
recent example.

A change to the code or the rendered output also

- documents a new key in the generator's `README.md`.
- sets the key in a fixture target under `tests/fixtures`, usually
  `complete`, so that `./check` compiles it and validates the output
  against the generator's schemas.
- extends the unit tests where the generator has `tests/test_*.py`.

You set no version. After the merge the `release` workflow derives it from
the pull request's title and writes the `CHANGELOG.md` entry and
`__version__` (PUB-6 in [docs/specs/published.md](docs/specs/published.md)).
The entry is the title, so the title says what changes for someone who
uses the generator. Whether output changes for inventories that do not use
the change belongs in the pull request's description. The `check` workflow
fails a pull request that changes a version heading or `__version__`
(CHK-12). Only a new generator brings its first heading and
`__version__`.

A change to a README or to tests alone releases nothing. The catalog on
kadet-hub.org shows the README of the latest release, so it appears there
with the next one.

The gate scans the code and compiles the fixture project in a sandbox
without network. What it allows, such as the imports, is in the
[generator contract](https://kadet-hub.org/guides/writing-a-kapitan-generator/#generator-contract).

## Running the checks

Set up once. This installs the locked environment (CHK-17 in
[docs/specs/check.md](docs/specs/check.md)) and the pre-commit hook, which
scans the staged changes for secrets:

```sh
uv sync --locked
uv run --locked pre-commit install
```

`uv run --locked ty check`, run from the repository root, type-checks the
checks and the generators, as CI does on every pull request.

`./check <generator>` runs the gate's static scan and the sandbox compile
of the fixture project with the registry's own scripts. It needs Linux
x86-64 with docker, git, curl, uv, yq and python3, and pulls a ClamAV
image of about 390 MB on the first run. The syscall trace needs gVisor and
runs only in the gate ([docs/specs/check.md](docs/specs/check.md)).

The `check` workflow runs the unit tests of every generator a pull request
changes, before `./check` (CHK-10 in [docs/specs/check.md](docs/specs/check.md)).
A change to `check`, `conftest.py`, `.github/workflows/check.yml`,
`pyproject.toml`, `uv.lock` or `.python-version` runs every suite.
To run them yourself for the generator you change, from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 uv run --locked python3 -m pytest -q -p no:cacheprovider <generator>/tests
```

Bytecode in the tree fails the gate's scan, hence `PYTHONDONTWRITEBYTECODE`.
The tests of `ocm` and `mutate` run from their own directory, and those of
generators with a hyphen in their name need `--import-mode=importlib`, as
their spec or test file says.

A change to `tools/`, `.github/`, `pyproject.toml`, `uv.lock`, a schema or
a generator's `k8s.py` also runs the tests of `tools/`, as CI does:

```sh
uv run --locked python3 -m unittest discover -s tools
```

CI also lints a change to `.github/` with actionlint and zizmor (CHK-14).
To run them yourself, install the releases of
[actionlint](https://github.com/rhysd/actionlint/releases) and
[zizmor](https://github.com/zizmorcore/zizmor/releases) that the lint step
in `.github/workflows/check.yml` pins. Then run, from the repository root:

```sh
actionlint
zizmor --offline .github
```

## Upstream updates

Every Monday the `upstream` workflow compares each generator's schemas
with the latest upstream release. When the new schemas pass `./check`, it
opens a pull request. When they do not, it opens an issue
`[upstream] <generator>: <software> <version>`, and the generator has to
be adapted by hand. Those issues are open for anyone to pick up. The
README's [Upstream updates](README.md#upstream-updates) shows how to run
the tool without writing anything.

A maintainer reviews such a pull request as
[docs/specs/upstream.md](docs/specs/upstream.md#reviewing-an-upstream-pull-request)
describes, including the major release when upstream stops accepting a kind.

## Pull requests

Open the pull request from a fork. Only maintainers and the upstream
automation push branches to this repository. Titles and commits follow
Conventional Commits with the generator as scope, as in
`feat(kubernetes): StatefulSet pod management policy and pod topology spread`.
The title of the pull request becomes the commit on `main` and decides the
release of every generator the pull request changes. A `!` before the
colon releases a major version, the type `feat` a minor version, and every
other type a patch version.
Commits here carry a `Signed-off-by` line (`git commit -s`). Please add
one, although no check enforces it.

The first workflow run of a new contributor waits until a maintainer
approves it. The `check` workflow then runs `./check` for every generator
the pull request changes, and for all of them when a file changes that
every check depends on (CHK-4 in [docs/specs/check.md](docs/specs/check.md)).
`check` is the required status check, and the branch has to be up to date
with `main` before the merge.

`neat-bot`, a review bot with write access, reviews every pull request. On
a fork a maintainer requests it after a first look (CHK-6). The `main`
ruleset requires a passed `check` and one approval. The approval can come
from `neat-bot` or a maintainer, but not from whoever pushed last, and a
later push dismisses it. A review by `neat-bot` itself is not required.

After the merge the `release` workflow opens a pull request
`chore(release): ...` with the new versions. Once `check` has passed and
`neat-bot` or a maintainer has approved it, it merges by itself, and the
workflow tags each release `<generator>-v<version>` (PUB-4, PUB-7). The
registry's Renovate proposes the tag in kadet-hub/registry, whose gate checks the
generator again before the release is published. The commit status
`published` on `main` turns green once every newest version is published,
and fails when a generator has waited for that for more than 24 hours
(PUB-1, PUB-2).
