"""Tests for tools/release-tags and the release workflow (PUB-4, PUB-5, docs/specs/published.md); no network."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

SCRIPT = Path(__file__).with_name("release-tags")
WORKFLOW = Path(__file__).parent.parent / ".github" / "workflows" / "release.yml"


class ReleaseTags(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "tools").mkdir()
        shutil.copy(SCRIPT, self.root / "tools")
        self.git("init", "-q")
        for generator in ("alpha", "beta"):
            (self.root / generator).mkdir()
            (self.root / generator / "kapitan-generator.yaml").write_text("")
            self.changelog(generator, "1.0.0")
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        self.git("tag", "alpha-v1.0.0")

    def git(self, *args):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.org")
        subprocess.run(["git", "-C", self.root, *identity, *args], check=True, env=env)

    def changelog(self, generator, *versions):
        text = "# Changelog\n" + "".join(f"\n## {v}\n\n- Text.\n" for v in versions)
        (self.root / generator / "CHANGELOG.md").write_text(text)

    def tags(self):
        proc = subprocess.run([self.root / "tools" / "release-tags"], capture_output=True, text=True, check=False)
        return proc.returncode, proc.stdout, proc.stderr

    def test_newest_version_without_a_tag(self):
        self.assertEqual(self.tags(), (0, "beta-v1.0.0\n", ""))

    def test_new_version_of_a_tagged_generator(self):
        self.changelog("alpha", "1.1.0", "1.0.0")
        self.assertEqual(self.tags(), (0, "alpha-v1.1.0\nbeta-v1.0.0\n", ""))

    def test_nothing_to_tag(self):
        self.git("tag", "-a", "-m", "beta 1.0.0", "beta-v1.0.0")
        self.assertEqual(self.tags(), (0, "", ""))

    def test_older_untagged_version_is_skipped(self):
        self.changelog("alpha", "1.0.0", "0.9.0")
        self.git("tag", "beta-v1.0.0")
        self.assertEqual(self.tags(), (0, "", ""))

    def test_heading_that_is_no_version_fails(self):
        self.changelog("beta", "1.1.0 (2026-12-24)", "1.0.0")
        code, _, err = self.tags()
        self.assertEqual((code, err), (1, "PUB-4: beta/CHANGELOG.md starts with '1.1.0 (2026-12-24)', not with a version\n"))

    def test_changelog_without_a_heading_fails(self):
        (self.root / "beta" / "CHANGELOG.md").write_text("# Changelog\n")
        code, _, err = self.tags()
        self.assertEqual((code, err), (1, "PUB-4: beta/CHANGELOG.md starts with '', not with a version\n"))


class Workflow(unittest.TestCase):
    def setUp(self):
        self.jobs = yaml.safe_load(WORKFLOW.read_text())["jobs"]

    def test_only_the_tag_job_reads_secrets(self):
        self.assertEqual([name for name, job in self.jobs.items() if "secrets" in str(job)], ["tag"])
        self.assertEqual(self.jobs["tag"]["environment"], "release")

    def test_the_tag_job_runs_no_code_of_this_repository(self):
        steps = self.jobs["tag"]["steps"]
        self.assertEqual([s["uses"].split("@")[0] for s in steps if "uses" in s], ["actions/create-github-app-token"])
        for step in steps:
            self.assertNotRegex(step.get("run", ""), r"tools/|\./|git ")


if __name__ == "__main__":
    unittest.main()
