#!/usr/bin/env python3
"""State of the commit status `published` (docs/specs/published.md, PUB-1 and PUB-2).

Usage: tools/published.py <index.json>

Needs git and the full history. Prints state and description as JSON, and
the generators whose newest version is missing in the index on stderr,
each with its oldest unpublished version.
"""

import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT = 24 * 60 * 60


def missing(index, root=ROOT):
    """(time it came to main, generator, version) of each generator's oldest unpublished version, oldest first."""
    found = []
    for manifest in root.glob("*/kapitan-generator.yaml"):
        name = manifest.parent.name
        versions = re.findall(r"^## (.*)$", (manifest.parent / "CHANGELOG.md").read_text(encoding="utf-8"), re.MULTILINE)
        if not versions:
            raise ValueError(f"{name}/CHANGELOG.md has no '## <version>' heading")
        published = index["generators"].get(name, {})
        if versions[0] not in published:
            waiting = next((i for i, v in enumerate(versions) if v in published), len(versions))
            version = versions[waiting - 1]
            log = ["git", "-C", root, "log", "--first-parent", "--format=%ct", f"-S## {version}\n", "--", f"{name}/CHANGELOG.md"]
            added = subprocess.run(log, check=True, stdout=subprocess.PIPE).stdout.split()[-1]
            found.append((int(added), name, version))
    return sorted(found)


def utc(seconds):
    return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(seconds))


def status(waiting, total, now):
    if not waiting:
        return {"state": "success", "description": f"all {total} generators are published"}
    added, name, version = waiting[0]
    return {
        "state": "failure" if now - added > LIMIT else "pending",
        "description": f"{len(waiting)} of {total} not published, longest: {name} {version} since {utc(added)}",
    }


if __name__ == "__main__":
    waiting = missing(json.loads(Path(sys.argv[1]).read_bytes()))
    for added, name, version in waiting:
        print(f"- {name} {version}, on main since {utc(added)}", file=sys.stderr)
    print(json.dumps(status(waiting, len(list(ROOT.glob("*/kapitan-generator.yaml"))), time.time())))
