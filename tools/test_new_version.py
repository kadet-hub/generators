"""Tests for tools/new-version (CHK-12, docs/specs/check.md); no network."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("new-version")


class NewVersion(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.write("tools/x", "")
        shutil.copy(SCRIPT, self.root / "tools")
        self.git("init", "-q")
        for generator in ("alpha", "beta"):
            self.write(f"{generator}/kapitan-generator.yaml", "")
            self.write(f"{generator}/tests/test_x.py", "")
            self.changelog(generator, "1.0.0")
        self.commit()
        self.git("tag", "alpha-v1.0.0")
        self.git("tag", "beta-v1.0.0")

    def git(self, *args):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.org")
        subprocess.run(["git", "-C", self.root, *identity, *args], check=True, env=env)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def write(self, path, text):
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text)

    def changelog(self, generator, *versions):
        self.write(f"{generator}/CHANGELOG.md", "# Changelog\n" + "".join(f"\n## {v}\n\n- Text.\n" for v in versions))

    def check(self):
        self.commit()
        proc = subprocess.run([self.root / "tools" / "new-version", "HEAD^1"], capture_output=True, text=True, check=False)
        self.assertEqual(proc.stderr, "")
        return proc.returncode, proc.stdout

    def test_change_without_a_new_version_fails(self):
        self.write("alpha/__init__.py", "x = 1\n")
        self.assertEqual(self.check(), (1, "CHK-12: alpha changed, but its newest version 1.0.0 is already in the base or tagged\n"))

    def test_change_with_a_new_version_passes(self):
        self.write("alpha/__init__.py", "x = 1\n")
        self.changelog("alpha", "1.0.1", "1.0.0")
        self.assertEqual(self.check(), (0, ""))

    def test_untagged_version_of_the_base_is_not_new(self):
        self.changelog("alpha", "1.1.0", "1.0.0")
        self.commit()
        self.write("alpha/__init__.py", "x = 1\n")
        self.assertEqual(self.check(), (1, "CHK-12: alpha changed, but its newest version 1.1.0 is already in the base or tagged\n"))
        self.write("alpha/__init__.py", "x = 2\n")
        self.changelog("alpha", "1.1.1", "1.1.0", "1.0.0")
        self.assertEqual(self.check(), (0, ""))

    def test_tagged_version_missing_in_the_base_is_not_new(self):
        self.git("tag", "alpha-v1.0.1")
        self.changelog("alpha", "1.0.1", "1.0.0")
        self.assertEqual(self.check(), (1, "CHK-12: alpha changed, but its newest version 1.0.1 is already in the base or tagged\n"))

    def test_only_a_readme_change_alone_needs_no_version(self):
        self.write("alpha/README.md", "x\n")
        self.assertEqual(self.check(), (0, ""))
        self.write("alpha/README.md", "y\n")
        self.write("alpha/__init__.py", "x = 1\n")
        self.assertEqual(self.check(), (1, "CHK-12: alpha changed, but its newest version 1.0.0 is already in the base or tagged\n"))

    def test_tests_and_files_outside_generators_need_no_version(self):
        self.write("alpha/tests/test_x.py", "x = 1\n")
        self.write("docs/x.md", "x\n")
        self.assertEqual(self.check(), (0, ""))

    def test_new_generator_passes_and_a_removed_one_is_skipped(self):
        shutil.rmtree(self.root / "beta")
        self.write("gamma/kapitan-generator.yaml", "")
        self.changelog("gamma", "0.1.0")
        self.assertEqual(self.check(), (0, ""))

    def test_unknown_base_fails(self):
        # without the base, every generator with an untagged version would pass
        self.git("tag", "-d", "alpha-v1.0.0")
        self.git("tag", "-d", "beta-v1.0.0")
        proc = subprocess.run([self.root / "tools" / "new-version", "nobase"], capture_output=True, text=True, check=False)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, "")

    def test_other_headings_fail(self):
        # an unreleased or dated heading has no tag either, so it would pass as new
        for heading in ("Unreleased", "1.0.1 (2027-01-05)", "1.0", "v1.0.1", "1.0.1-rc1"):
            self.changelog("alpha", heading, "1.0.0")
            self.assertEqual(self.check(), (1, f"CHK-12: alpha/CHANGELOG.md starts with '{heading}', not with a version\n"))


if __name__ == "__main__":
    unittest.main()
