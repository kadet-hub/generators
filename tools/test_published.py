"""Tests for tools/published.py (docs/specs/published.md PUB-1, PUB-2)."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import published

HOUR = 3600
START = 1_800_000_000


class Published(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.release("alpha", ["1.0.0"], START)
        self.release("beta", ["0.1.0"], START)

    def git(self, *args, at=START):
        env = {**os.environ, "GIT_COMMITTER_DATE": f"{at} +0000", "GIT_CONFIG_GLOBAL": os.devnull}
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.org")
        subprocess.run(["git", "-C", self.root, *identity, *args], check=True, env=env)

    def release(self, generator, versions, at):
        """Commit generator's CHANGELOG.md with versions, newest first."""
        directory = self.root / generator
        directory.mkdir(exist_ok=True)
        (directory / "kapitan-generator.yaml").write_text(f"name: {generator}\n")
        (directory / "CHANGELOG.md").write_text("# Changelog\n" + "".join(f"\n## {v}\n\n- Text.\n" for v in versions))
        self.git("add", "-A")
        self.git("commit", "-qm", "x", at=at)

    def status(self, now, **versions):
        index = {"generators": {g: {v: {} for v in vs} for g, vs in versions.items()}}
        missing = published.missing(index, self.root)
        return missing, published.status(missing, 2, now)

    def test_all_published(self):
        missing, status = self.status(START + 99 * HOUR, alpha=["1.0.0"], beta=["0.0.9", "0.1.0"])
        self.assertEqual(missing, [])
        self.assertEqual(status, {"state": "success", "description": "all 2 generators are published"})

    def test_missing_version_is_pending_for_24_hours(self):
        self.release("alpha", ["1.1.0", "1.0.0"], START + HOUR)
        published_versions = {"alpha": ["1.0.0"], "beta": ["0.1.0"]}
        missing, status = self.status(START + 25 * HOUR, **published_versions)
        self.assertEqual(missing, [(START + HOUR, "alpha", "1.1.0")])
        self.assertEqual(status["state"], "pending")
        self.assertEqual(status["description"], "1 of 2 not published, longest: alpha 1.1.0 since 2027-01-15 09:00 UTC")
        self.assertEqual(self.status(START + 25 * HOUR + 1, **published_versions)[1]["state"], "failure")

    def test_a_later_merge_does_not_restart_the_time(self):
        self.release("alpha", ["1.1.0", "1.0.0"], START + HOUR)
        self.release("beta", ["0.2.0", "0.1.0"], START + 24 * HOUR)
        missing, status = self.status(START + 26 * HOUR, alpha=["1.0.0"], beta=["0.1.0"])
        self.assertEqual([m[1:] for m in missing], [("alpha", "1.1.0"), ("beta", "0.2.0")])
        self.assertEqual(status["state"], "failure")
        self.assertIn("longest: alpha 1.1.0 since", status["description"])

    def test_a_later_version_of_the_generator_does_not_restart_the_time(self):
        self.release("alpha", ["1.1.0", "1.0.0"], START + HOUR)
        self.release("alpha", ["1.2.0", "1.1.0", "1.0.0"], START + 24 * HOUR)
        missing, status = self.status(START + 26 * HOUR, alpha=["1.0.0"], beta=["0.1.0"])
        self.assertEqual(missing, [(START + HOUR, "alpha", "1.1.0")])
        self.assertEqual(status["state"], "failure")
        self.assertEqual(self.status(START + 26 * HOUR, alpha=["1.2.0", "1.0.0"], beta=["0.1.0"])[1]["state"], "success")

    def test_unexpected_heading_does_not_fall_through_to_an_older_version(self):
        self.release("alpha", ["1.1.0 (2027-01-15)", "1.0.0"], START + HOUR)
        missing, status = self.status(START + HOUR, alpha=["1.1.0", "1.0.0"], beta=["0.1.0"])
        self.assertEqual(missing, [(START + HOUR, "alpha", "1.1.0 (2027-01-15)")])
        self.assertEqual(status["state"], "pending")

    def test_new_generator_counts_from_its_oldest_version(self):
        self.release("beta", ["0.2.0", "0.1.0"], START + HOUR)
        self.assertEqual(self.status(START + HOUR, alpha=["1.0.0"])[0], [(START, "beta", "0.1.0")])

    def test_changelog_without_a_version_is_an_error(self):
        self.release("alpha", [], START + HOUR)
        with self.assertRaisesRegex(ValueError, "alpha/CHANGELOG.md"):
            self.status(START + HOUR, alpha=["1.0.0"], beta=["0.1.0"])

    def test_no_file_is_read_in_the_locale_encoding(self):
        index = self.root / "index.json"
        index.write_text('{"generators": {}}')
        strict = [sys.executable, "-X", "warn_default_encoding", "-W", "error::EncodingWarning"]
        run = subprocess.run([*strict, published.ROOT / "tools/published.py", index], capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr.decode())

    def test_this_repository(self):
        # every generator has a version heading that git history knows
        versions = published.missing({"generators": {}})
        self.assertEqual(len(versions), len(list(published.ROOT.glob("*/kapitan-generator.yaml"))))
        json.dumps(published.status(versions, len(versions), START))


if __name__ == "__main__":
    unittest.main()
