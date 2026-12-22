#!/usr/bin/env python3
"""State of the commit status `published` (docs/specs/published.md, PUB-1 and PUB-2).

Usage: tools/published.py <index.json>

Needs git and the full history. Prints state and description as JSON, and
the generators whose newest version is missing in the index on stderr.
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
    """(time it came to main, generator, version) of every newest version the index lacks or yanked, oldest first."""
    found = []
    for manifest in root.glob("*/kapitan-generator.yaml"):
        name = manifest.parent.name
        version = re.search(r"^## (\S+)$", (manifest.parent / "CHANGELOG.md").read_text(), re.M)[1]
        entry = index["generators"].get(name, {}).get(version)
        if entry is None or entry["yanked"]:
            log = ["git", "-C", root, "log", "--first-parent", "--format=%ct", f"-S## {version}\n", "--", f"{name}/CHANGELOG.md"]
            added = subprocess.run(log, check=True, capture_output=True, text=True).stdout.split()[-1]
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
    waiting = missing(json.loads(Path(sys.argv[1]).read_text()))
    for added, name, version in waiting:
        print(f"- {name} {version}, on main since {utc(added)}", file=sys.stderr)
    print(json.dumps(status(waiting, len(list(ROOT.glob("*/kapitan-generator.yaml"))), time.time())))
