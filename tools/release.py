#!/usr/bin/env python3
"""Versions from commit titles (docs/specs/published.md PUB-4, PUB-6, PUB-7; docs/specs/check.md CHK-12, CHK-16).

Usage: tools/release.py [--write]
       tools/release.py --pr <base>

Without --pr it prints "tags=" and "versions=", each with names
<generator>-v<version>: the tags HEAD is missing, and the versions to
propose. --write writes the CHANGELOG.md entries and __version__ of these
versions. It exits 1 when a CHANGELOG.md does not start with a version.

With --pr it checks the pull request that is merged at HEAD onto <base>,
with its title in TITLE, its author in AUTHOR and its branch in BRANCH,
prints what it finds and exits 1 on any finding.

Needs git with the full history and the release tags.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOT = "kadet-hub-bot[bot]"
BRANCH = "chore/release"
TYPES = ("build", "chore", "ci", "docs", "feat", "fix", "perf", "refactor", "revert", "style", "test")
TITLE = re.compile(r"(\w+)(\([^()]+\))?(!)?: \S.*")
HEADING = re.compile(r"^## (.*)$", re.MULTILINE)
VERSION = re.compile(r"^__version__ = ([\"'])[^\"'\n]*\1$", re.MULTILINE)


def git(*args, root=ROOT):
    """Output of a git command, None if it fails. Decoded here, so that line ends stay as they are."""
    done = subprocess.run(["git", "-C", root, *args], capture_output=True, check=False)
    return done.stdout.decode("utf-8") if done.returncode == 0 else None


def bump(version, titles):
    """The version after this one, from the titles of the commits since (PUB-6)."""
    major, minor, patch = map(int, version.split("."))
    kinds = [TITLE.fullmatch(t) for t in titles]
    if any(k and k[3] for k in kinds):
        return f"{major + 1}.0.0"
    if any(k and k[1] == "feat" for k in kinds):
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def plan(rev="HEAD", root=ROOT):
    """(tags rev is missing, versions to propose, {path: content} that writes them, generators without a version)."""
    tags, versions, files, errors = [], [], {}, []
    released = set(git("tag", root=root).split())
    tree = git("ls-tree", "-r", "-z", "--name-only", rev, root=root).split("\0")
    for name in sorted(p.split("/")[0] for p in tree if re.fullmatch(r"[^/]+/kapitan-generator\.yaml", p)):
        changelog = git("show", f"{rev}:{name}/CHANGELOG.md", root=root) or ""
        heading = HEADING.search(changelog)
        newest = heading[1] if heading else ""
        if not re.fullmatch(r"\d+\.\d+\.\d+", newest):
            errors.append(f"PUB-4: {name}/CHANGELOG.md starts with '{newest}', not with a version")
            continue
        tag = f"{name}-v{newest}"
        # PUB-4: without a tag, the commit that wrote the heading is where the version begins
        since = tag if tag in released else git("log", "-1", "--format=%H", rev, "--", f"{name}/CHANGELOG.md", root=root).strip()
        log = ("log", "--reverse", "--format=%s", f"{since}..{rev}", "--", name, f":!{name}/tests", f":!{name}/README.md")
        titles = git(*log, root=root).splitlines()
        if titles:
            version = bump(newest, titles)
            versions.append(f"{name}-v{version}")
            entry = f"## {version}\n\n" + "".join(f"- {t}\n" for t in titles) + "\n"
            files[f"{name}/CHANGELOG.md"] = changelog[: heading.start()] + entry + changelog[heading.start() :]
            init = git("show", f"{rev}:{name}/__init__.py", root=root) or ""
            if VERSION.search(init):
                files[f"{name}/__init__.py"] = VERSION.sub(f'__version__ = "{version}"', init, count=1)
        elif tag not in released:
            tags.append(tag)
    return tags, versions, files, errors


def pull_request(base, title, author, branch, root=ROOT):
    """What is wrong with the pull request merged at HEAD onto base (CHK-12, CHK-16)."""
    changed = [p for p in git("diff", "-z", "--name-only", base, "HEAD", root=root).split("\0") if p]
    if (author, branch) == (BOT, BRANCH):  # the App opens other pull requests too
        files = plan(base, root)[2]
        if sorted(changed) == sorted(files) and all(git("show", f"HEAD:{p}", root=root) == text for p, text in files.items()):
            return []
        return ["CHK-16: the release pull request does not hold exactly the changes that tools/release.py computes for its base"]
    found = []
    kind = TITLE.fullmatch(title)
    if not (kind and kind[1] in TYPES):
        found.append(f"CHK-12: the title '{title}' is no Conventional Commit title, <type>(<scope>)!: <text> with one of the types {', '.join(TYPES)}")
    for path in changed:
        name, _, file = path.partition("/")
        pattern = {"CHANGELOG.md": HEADING, "__init__.py": VERSION}.get(file)
        if pattern and git("cat-file", "-e", f"{base}:{name}/kapitan-generator.yaml", root=root) is not None:
            old, new = (git("show", f"{rev}:{path}", root=root) for rev in (base, "HEAD"))
            if old is not None and new is not None and [m[0] for m in pattern.finditer(old)] != [m[0] for m in pattern.finditer(new)]:
                found.append(f"CHK-12: {path} changes a version, which the release workflow writes (PUB-7)")
    return found


if __name__ == "__main__":
    if sys.argv[1:2] == ["--pr"]:
        found = pull_request(sys.argv[2], os.environ["TITLE"], os.environ.get("AUTHOR", ""), os.environ.get("BRANCH", ""))
        for finding in found:
            print(finding)
        sys.exit(1 if found else 0)
    tags, versions, files, errors = plan()
    if "--write" in sys.argv[1:]:
        for path, text in files.items():
            (ROOT / path).write_bytes(text.encode("utf-8"))
    print(f"tags={' '.join(tags)}")
    print(f"versions={' '.join(versions)}")
    for error in errors:
        print(error, file=sys.stderr)
    sys.exit(1 if errors else 0)
