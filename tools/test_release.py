"""Tests for tools/release.py and the release workflow (docs/specs/published.md PUB-4 to PUB-9, docs/specs/check.md CHK-12, CHK-16); no network."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import release
import yaml

SCRIPT = Path(__file__).with_name("release.py")
WORKFLOW = Path(__file__).parent.parent / ".github" / "workflows" / "release.yml"
CHANGELOG = "# Changelog\n\n## 1.0.0\n\n- First.\n"
INIT = 'import os\n\n__version__ = "1.0.0"\n'
TYPED = "CHK-12: {} changes a version, which the release workflow writes (PUB-7)"
SBOM = {"sbom/sbom.cdx.json": '{"bomFormat": "CycloneDX", "specVersion": "1.5"}\n'}
NOT_THE_PLAN = ["CHK-16: the release pull request does not hold exactly the changes that tools/release.py computes for its base"]
# What the stub of gh answers while the tag job builds the release pull request; case patterns on its arguments.
GH = """*/git/ref/heads/main*) echo abc;;
*/git/commits/abc*) echo basetree;;
*/git/trees*) cat > "$RUNNER_TEMP/body"; echo newtree;;
*/git/commits*) echo newcommit;;
*/pulls/7/*) ;;
*"pr merge"*) ;;"""


class Repository(unittest.TestCase):
    """A repository with the generators alpha and beta, both released as 1.0.0."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        files = {}
        for generator in ("alpha", "beta"):
            files |= {f"{generator}/kapitan-generator.yaml": "", f"{generator}/__init__.py": INIT, f"{generator}/CHANGELOG.md": CHANGELOG}
        self.commit("feat: alpha and beta", files)
        self.git("tag", "alpha-v1.0.0")
        self.git("tag", "beta-v1.0.0")

    def git(self, *args):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.org")
        subprocess.run(["git", "-C", self.root, *identity, *args], check=True, env=env)

    def commit(self, title, files):
        for path, text in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-qm", title)

    def plan(self):
        return release.plan("HEAD", self.root)


class Plan(Repository):
    def test_the_title_sets_the_level(self):
        titles = {
            "fix(alpha): x": "1.0.1",
            "feat(alpha): x": "1.1.0",
            "fix(alpha)!: x": "2.0.0",
            "feat!: x": "2.0.0",
            "refactor: x": "1.0.1",
            "Update x": "1.0.1",
            "feature: x": "1.0.1",
        }
        for title, version in titles.items():
            self.assertEqual(release.bump("1.0.0", [title]), version, title)
        self.assertEqual(release.bump("1.2.3", ["fix: a", "feat: b", "docs: c"]), "1.3.0")
        self.assertEqual(release.bump("0.2.3", ["feat: a", "fix!: b"]), "1.0.0")

    def test_nothing_changed(self):
        self.assertEqual(self.plan(), ([], [], {}, []))

    def test_a_change_proposes_the_next_version(self):
        self.commit("fix(alpha): first (#1)", {"alpha/a.py": "1"})
        self.commit("feat(alpha): second (#2)", {"alpha/a.py": "2"})
        tags, versions, files, errors = self.plan()
        self.assertEqual((tags, versions, errors), ([], ["alpha-v1.1.0"], []))
        changelog = "# Changelog\n\n## 1.1.0\n\n- fix(alpha): first (#1)\n- feat(alpha): second (#2)\n\n## 1.0.0\n\n- First.\n"
        self.assertEqual(files, {"alpha/CHANGELOG.md": changelog, "alpha/__init__.py": 'import os\n\n__version__ = "1.1.0"\n'})

    def test_tests_readme_and_other_directories_release_nothing(self):
        self.commit("feat(alpha): x", {"alpha/tests/test_x.py": "", "alpha/README.md": "x", "docs/x.md": "x"})
        self.assertEqual(self.plan(), ([], [], {}, []))

    def test_one_commit_releases_every_generator_it_changed(self):
        self.commit("feat: x", {"alpha/a.py": "", "beta/b.py": ""})
        self.assertEqual(self.plan()[1], ["alpha-v1.1.0", "beta-v1.1.0"])

    def test_generator_without_version_gets_only_the_entry(self):
        self.commit("fix(beta): x", {"beta/__init__.py": "import os\n"})
        self.assertEqual(list(self.plan()[2]), ["beta/CHANGELOG.md"])

    def test_merged_release_is_tagged_and_proposes_nothing(self):
        # PUB-7: the merge of the release pull request must not start another one
        self.commit("fix(alpha): x", {"alpha/a.py": ""})
        self.commit("chore(release): alpha 1.0.1", self.plan()[2])
        self.assertEqual(self.plan(), (["alpha-v1.0.1"], [], {}, []))
        self.commit("docs: x", {"alpha/README.md": "x", "beta/tests/test_x.py": ""})
        self.assertEqual(self.plan(), (["alpha-v1.0.1"], [], {}, []))
        self.git("tag", "alpha-v1.0.1")
        self.assertEqual(self.plan(), ([], [], {}, []))

    def test_new_generator_is_tagged_as_its_author_wrote_it(self):
        self.commit("feat(gamma): new", {"gamma/kapitan-generator.yaml": "", "gamma/CHANGELOG.md": "# Changelog\n\n## 0.1.0\n", "gamma/__init__.py": ""})
        self.assertEqual(self.plan(), (["gamma-v0.1.0"], [], {}, []))

    def test_untagged_version_with_a_later_change_is_skipped(self):
        # PUB-4: a tag must not hold a change that its entry leaves out
        self.commit("fix(alpha): x", {"alpha/a.py": "1"})
        self.commit("chore(release): alpha 1.0.1", self.plan()[2])
        self.commit("feat(alpha): y", {"alpha/a.py": "2"})
        tags, versions, files, _ = self.plan()
        self.assertEqual((tags, versions), ([], ["alpha-v1.1.0"]))
        self.assertIn("## 1.1.0\n\n- feat(alpha): y\n\n## 1.0.1\n\n- fix(alpha): x\n", files["alpha/CHANGELOG.md"])

    def test_heading_that_is_no_version_fails_and_leaves_the_others(self):
        self.git("tag", "-d", "alpha-v1.0.0")
        for text, heading in (("# Changelog\n\n## 1.1.0 (2026-12-24)\n", "1.1.0 (2026-12-24)"), ("# Changelog\n", "")):
            self.commit("x", {"beta/CHANGELOG.md": text})
            self.assertEqual(self.plan(), (["alpha-v1.0.0"], [], {}, [f"PUB-4: beta/CHANGELOG.md starts with '{heading}', not with a version"]))

    def test_command_prints_both_lists_and_writes_only_on_request(self):
        (self.root / "tools").mkdir()
        shutil.copy(SCRIPT, self.root / "tools")
        self.commit("fix(alpha): x", {"alpha/a.py": ""})
        self.git("tag", "-d", "beta-v1.0.0")
        for arguments, written in (([], ""), (["--write"], "alpha/CHANGELOG.md\nalpha/__init__.py\n")):
            proc = subprocess.run([sys.executable, self.root / "tools" / "release.py", *arguments], capture_output=True, text=True, check=False)
            self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "tags=beta-v1.0.0\nversions=alpha-v1.0.1\n", ""))
            diff = subprocess.run(["git", "-C", self.root, "diff", "--name-only"], capture_output=True, text=True, check=True)
            self.assertEqual(diff.stdout, written)
        self.assertEqual((self.root / "alpha" / "__init__.py").read_text(), 'import os\n\n__version__ = "1.0.1"\n')

    def test_command_fails_on_a_heading_that_is_no_version(self):
        (self.root / "tools").mkdir()
        shutil.copy(SCRIPT, self.root / "tools")
        self.commit("x", {"beta/CHANGELOG.md": "# Changelog\n"})
        proc = subprocess.run([sys.executable, self.root / "tools" / "release.py"], capture_output=True, text=True, check=False)
        self.assertEqual((proc.returncode, proc.stdout), (1, "tags=\nversions=\n"))
        self.assertEqual(proc.stderr, "PUB-4: beta/CHANGELOG.md starts with '', not with a version\n")


class PullRequest(Repository):
    def check(self, title="fix(alpha): x", author="someone", branch="fix/x"):
        return release.pull_request("HEAD^", title, author, branch, self.root)

    def test_title_is_a_conventional_commit(self):
        self.commit("x", {"docs/x.md": ""})
        for title in ("fix: x", "feat(alpha): x", "feat(alpha, beta)!: x", "chore(deps): update x to 1.2.3", "revert: x"):
            self.assertEqual(self.check(title), [], title)
        for title in ("Update x", "feet: x", "Fix: x", "fix(alpha) x", "fix:x", "fix(): x", "fix: ", ""):
            found = self.check(title)
            self.assertEqual(len(found), 1, title)
            self.assertTrue(found[0].startswith(f"CHK-12: the title '{title}' is no Conventional Commit title"), found)

    def test_typed_version_fails(self):
        self.commit("x", {"alpha/CHANGELOG.md": "# Changelog\n\n## 1.0.1\n\n- Typed.\n\n## 1.0.0\n\n- First.\n"})
        self.assertEqual(self.check(), [TYPED.format("alpha/CHANGELOG.md")])
        self.commit("x", {"alpha/__init__.py": 'import os\n\n__version__ = "1.0.1"\n'})
        self.assertEqual(self.check(), [TYPED.format("alpha/__init__.py")])

    def test_text_under_a_heading_and_other_code_may_change(self):
        self.commit("x", {"alpha/CHANGELOG.md": "# Changelog\n\n## 1.0.0\n\n- First, corrected.\n", "alpha/__init__.py": 'import sys\n\n__version__ = "1.0.0"\n'})
        self.assertEqual(self.check(), [])

    def test_new_and_removed_generators_are_not_checked(self):
        shutil.rmtree(self.root / "beta")
        self.commit("x", {"gamma/kapitan-generator.yaml": "", "gamma/CHANGELOG.md": "# Changelog\n\n## 0.1.0\n", "gamma/__init__.py": '__version__ = "0.1.0"\n'})
        self.assertEqual(self.check("feat(gamma): new"), [])

    def test_release_pull_request_holds_exactly_the_plan(self):
        self.commit("fix(alpha): x", {"alpha/a.py": ""})
        self.commit("chore(release): alpha 1.0.1", self.plan()[2])
        self.assertEqual(self.check("chore(release): alpha 1.0.1", release.BOT, release.BRANCH), [])
        # from anyone else, and from another branch of the App, it is a pull request that types a version
        typed = [TYPED.format("alpha/CHANGELOG.md"), TYPED.format("alpha/__init__.py")]
        self.assertEqual(self.check("chore(release): alpha 1.0.1"), typed)
        self.assertEqual(self.check("chore(release): alpha 1.0.1", branch=release.BRANCH), typed)
        self.assertEqual(self.check("chore(release): alpha 1.0.1", release.BOT), typed)

    def test_other_pull_request_of_the_app_is_checked_like_any(self):
        self.commit("x", {"alpha/a.py": ""})
        self.assertEqual(self.check("feat(alpha): x", release.BOT, "feat/x"), [])

    def test_release_pull_request_with_anything_else_fails(self):
        self.commit("fix(alpha): x", {"alpha/a.py": ""})
        files = self.plan()[2]
        others = (
            files | {"tools/x": ""},
            files | {"alpha/CHANGELOG.md": files["alpha/CHANGELOG.md"] + "More.\n"},
            files | {"alpha/__init__.py": 'import os\n\n__version__ = "9.0.0"\n'},
            {"alpha/CHANGELOG.md": files["alpha/CHANGELOG.md"]},
        )
        for other in others:
            self.commit("chore(release): alpha 1.0.1", other)
            self.assertEqual(self.check("chore(release): alpha 1.0.1", release.BOT, release.BRANCH), NOT_THE_PLAN, list(other))
            self.git("reset", "-q", "--hard", "HEAD^")

    def test_release_pull_request_behind_its_base_fails(self):
        # the merge commit that check sees then holds a commit the pull request did not count
        self.commit("fix(alpha): x", {"alpha/a.py": "1"})
        files = self.plan()[2]
        self.commit("feat(alpha): y", {"alpha/a.py": "2"})
        self.commit("chore(release): alpha 1.0.1", files)
        self.assertEqual(self.check("chore(release): alpha 1.0.1", release.BOT, release.BRANCH), NOT_THE_PLAN)


class Workflow(unittest.TestCase):
    def setUp(self):
        workflow = yaml.safe_load(WORKFLOW.read_text())
        self.jobs = workflow["jobs"]
        self.on = workflow[True]  # YAML 1.1 reads the key "on" as true
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.calls = self.tmp / "calls"

    def run_step(self, job, stubs, files=(), **env):
        """Run the job's last script in a directory with the files, the stub commands on PATH; (exit code, stdout, GITHUB_OUTPUT)."""
        work = self.tmp / "work"
        for path, text in {**{f"bin/{n}": f"#!/usr/bin/env bash\n{s}\n" for n, s in stubs.items()}, **dict(files)}.items():
            (work / path).parent.mkdir(parents=True, exist_ok=True)
            (work / path).write_text(text)
            (work / path).chmod(0o755)
        output = self.tmp / "output"
        output.write_text("")
        env = {"PATH": f"{work}/bin:{os.environ['PATH']}", "GITHUB_OUTPUT": output, "GITHUB_STEP_SUMMARY": os.devnull, "RUNNER_TEMP": self.tmp, "CALLS": self.calls, **env}
        script = [s["run"] for s in self.jobs[job]["steps"] if "run" in s][-1]
        proc = subprocess.run(["bash", "-euo", "pipefail", "-c", script], cwd=work, env=env, capture_output=True, text=True, check=False)
        return proc.returncode, proc.stdout, output.read_text()

    def tag(self, gh, tags="", versions="", files=()):
        """Run the tag job's script for the commit abc of o/r; (exit code, stdout, the calls of gh, each on one line)."""
        stub = f'echo "${{*//$\'\\n\'/ | }}" >> "$CALLS"\ncase "$*" in\n{gh}\nesac'
        env = {"TAGS": tags, "VERSIONS": versions, "GITHUB_REPOSITORY": "o/r", "GITHUB_REPOSITORY_OWNER": "o", "GITHUB_SHA": "abc"}
        code, out, _ = self.run_step("tag", {"gh": stub}, files, **env)
        return code, out, self.calls.read_text().splitlines() if self.calls.exists() else []

    def test_a_bad_heading_does_not_hold_back_the_other_tags(self):
        plan = {"tools/release.py": "#!/usr/bin/env bash\necho tags=a-v1.0.0 b-v2.0.0; echo versions=; exit 1\n"}
        code, _, output = self.run_step("plan", {"git": ""}, plan)
        self.assertEqual((code, output), (0, "tags=a-v1.0.0 b-v2.0.0\nversions=\nstatus=1\n"))
        self.assertEqual(self.jobs["headings"]["if"], "needs.plan.outputs.status != '0'")
        self.assertEqual(self.run_step("headings", {})[0], 1)

    def test_the_plan_hands_over_the_files_it_wrote(self):
        files = {"tools/release.py": "#!/usr/bin/env bash\necho tags=; echo versions=a-v1.0.1\n", "a/CHANGELOG.md": "new\n", "a/other": "x"}
        git = 'if [[ $* == "diff --name-only -z" ]]; then printf "a/CHANGELOG.md\\0"; fi'
        code, _, output = self.run_step("plan", {"git": git}, files)
        self.assertEqual((code, output), (0, "tags=\nversions=a-v1.0.1\nstatus=0\n"))
        self.assertEqual([p.relative_to(self.tmp / "release").as_posix() for p in (self.tmp / "release").rglob("*") if p.is_file()], ["a/CHANGELOG.md"])
        upload = self.jobs["plan"]["steps"][-1]
        self.assertEqual((upload["if"], upload["with"]["path"]), ("steps.plan.outputs.versions != ''", "${{ runner.temp }}/release"))

    def test_an_existing_tag_is_skipped(self):
        gh = "*/git/ref/tags/a-v1.0.0*) exit 0;; */git/ref/tags/*) exit 1;; *) echo created;;"
        code, out, calls = self.tag(gh, tags="a-v1.0.0 b-v2.0.0", files=SBOM)
        self.assertEqual((code, out), (0, "a-v1.0.0 exists\ncreated\ncreated\n"))
        self.assertEqual(calls[2], "api repos/o/r/git/refs -f ref=refs/tags/b-v2.0.0 -f sha=abc --jq .ref")
        # PUB-10: only the tag this run created gets a release, with the SBOM
        self.assertTrue(calls[3].startswith("release create b-v2.0.0 sbom/sbom.cdx.json -R o/r --verify-tag --title b-v2.0.0 --notes "), calls[3])
        self.assertEqual(len(calls), 4)

    def test_versions_become_a_pull_request_with_auto_merge(self):
        gh = GH + '\n*"-X PATCH"*) exit 1;;\n*/pulls\\?*) ;;\n*/pulls*) echo 7;;'
        files = {"release/a/CHANGELOG.md": "# Changelog\n", "release/b-c/__init__.py": '__version__ = "2.0.0"\n'}
        code, out, calls = self.tag(gh, versions="a-v1.0.1 b-c-v2.0.0", files=files)
        self.assertEqual((code, out), (0, ""))
        tree = yaml.safe_load((self.tmp / "body").read_text())
        self.assertEqual(tree["base_tree"], "basetree")
        entries = sorted(tree["tree"], key=lambda e: e["path"])
        self.assertEqual([(e["path"], e["content"]) for e in entries], [("a/CHANGELOG.md", "# Changelog\n"), ("b-c/__init__.py", '__version__ = "2.0.0"\n')])
        self.assertEqual({(e["mode"], e["type"]) for e in entries}, {("100644", "blob")})
        self.assertEqual(calls[3], "api repos/o/r/git/commits -f message=chore(release): 2 generators |  | - a 1.0.1 | - b-c 2.0.0 -f tree=newtree -f parents[]=abc --jq .sha")
        self.assertEqual(calls[4:6], ["api -X PATCH repos/o/r/git/refs/heads/chore/release -f sha=newcommit -F force=true --silent", "api repos/o/r/git/refs -f ref=refs/heads/chore/release -f sha=newcommit --silent"])
        self.assertTrue(calls[6].startswith("api repos/o/r/pulls?state=open&base=main&head=o:chore/release --jq"), calls[6])
        self.assertTrue(calls[7].startswith("api repos/o/r/pulls -f title=chore(release): 2 generators -f body="), calls[7])
        self.assertTrue(calls[7].endswith(" |  | - a 1.0.1 | - b-c 2.0.0 -f head=chore/release -f base=main --jq .number"), calls[7])
        self.assertEqual(calls[8:], ["api repos/o/r/pulls/7/requested_reviewers -f reviewers[]=neat-bot --silent", "pr merge 7 -R o/r --auto --squash"])

    def test_an_open_pull_request_is_updated_and_reviewed_again(self):
        gh = "*/git/ref/tags/*) exit 1;;\n" + GH + "\n*/pulls\\?*) echo 7;;"
        code, _, calls = self.tag(gh, tags="c-v1.0.0", versions="a-v1.0.1", files={"release/a/CHANGELOG.md": "x"} | SBOM)
        self.assertEqual(code, 0)
        self.assertEqual(calls[1], "api repos/o/r/git/refs -f ref=refs/tags/c-v1.0.0 -f sha=abc --jq .ref")
        self.assertTrue(calls[2].startswith("release create c-v1.0.0 "), calls[2])
        self.assertEqual(calls[6], "api repos/o/r/git/commits -f message=chore(release): a 1.0.1 |  | - a 1.0.1 -f tree=newtree -f parents[]=abc --jq .sha")
        # the branch exists, so it is moved and not created
        self.assertEqual(calls[7], "api -X PATCH repos/o/r/git/refs/heads/chore/release -f sha=newcommit -F force=true --silent")
        self.assertTrue(calls[9].startswith("api -X PATCH repos/o/r/pulls/7 -f title=chore(release): a 1.0.1 -f body="), calls[9])
        self.assertEqual(calls[10:], ["api repos/o/r/pulls/7/requested_reviewers -f reviewers[]=neat-bot --silent", "pr merge 7 -R o/r --auto --squash"])

    def test_a_run_of_an_older_commit_tags_and_leaves_the_pull_request(self):
        gh = "*/git/ref/heads/main*) echo def;;\n*/git/ref/tags/*) exit 1;;"
        code, out, calls = self.tag(gh, tags="c-v1.0.0", versions="a-v1.0.1", files={"release/a/CHANGELOG.md": "x"} | SBOM)
        self.assertEqual((code, out), (0, "main has moved, the run of the newer push proposes the versions\n"))
        self.assertEqual([c.split()[1] for c in calls], ["repos/o/r/git/ref/tags/c-v1.0.0", "repos/o/r/git/refs", "create", "repos/o/r/git/ref/heads/main"])

    def test_unexpected_names_and_files_fail_before_anything_is_written(self):
        ok = {"release/a/CHANGELOG.md": "x"}
        cases = (
            ("a-v1.0.0 ../b-v1.0.0", "a-v1.0.1", ok, "PUB-8: unexpected name ../b-v1.0.0"),
            ("a-v1.0.0", "a-v1.0.1-rc1", ok, "PUB-8: unexpected name a-v1.0.1-rc1"),
            ("a-v1.0.0", "a-v1.0.1", ok | {"release/tools/release.py": "x"}, "PUB-8: unexpected file tools/release.py"),
            ("a-v1.0.0", "a-v1.0.1", ok | {"release/a/tests/CHANGELOG.md": "x"}, "PUB-8: unexpected file a/tests/CHANGELOG.md"),
            ("a-v1.0.0", "a-v1.0.1", ok, "PUB-8: unexpected SBOM"),
            ("a-v1.0.0", "", {"sbom/sbom.cdx.json": '{"bomFormat": "SPDX"}'}, "PUB-8: unexpected SBOM"),
        )
        for tags, versions, files, message in cases:
            shutil.rmtree(self.tmp / "work", ignore_errors=True)
            self.assertEqual(self.tag("", tags, versions, files), (1, message + "\n", []), message)
        shutil.rmtree(self.tmp / "work")
        (self.tmp / "work" / "release" / "a").mkdir(parents=True)
        (self.tmp / "work" / "release" / "a" / "CHANGELOG.md").symlink_to("/etc/hostname")
        self.assertEqual(self.tag("", "", "a-v1.0.1"), (1, "PUB-8: unexpected file a/CHANGELOG.md\n", []))
        shutil.rmtree(self.tmp / "work")
        (self.tmp / "work" / "sbom").mkdir(parents=True)
        (self.tmp / "sbom.cdx.json").write_text(SBOM["sbom/sbom.cdx.json"])
        (self.tmp / "work" / "sbom" / "sbom.cdx.json").symlink_to(self.tmp / "sbom.cdx.json")
        self.assertEqual(self.tag("", "a-v1.0.0"), (1, "PUB-8: unexpected SBOM\n", []))

    def test_the_tags_get_the_sbom_of_the_plan(self):
        upload = next(s for s in self.jobs["plan"]["steps"] if s.get("with", {}).get("name") == "sbom")
        download = next(s for s in self.jobs["tag"]["steps"] if s.get("with", {}).get("name") == "sbom")
        self.assertEqual((upload["if"], download["if"], download["with"]["path"]), ("steps.plan.outputs.tags != ''", "needs.plan.outputs.tags != ''", "sbom"))

    def test_only_main_is_planned(self):
        self.assertEqual(self.jobs["plan"]["if"], "github.ref == 'refs/heads/main'")
        self.assertEqual(self.jobs["tag"]["needs"], "plan")

    def test_a_dispatch_is_a_dry_run_unless_switched_off(self):
        self.assertIs(self.on["workflow_dispatch"]["inputs"]["dry-run"]["default"], True)
        self.assertTrue(self.jobs["tag"]["if"].endswith("&& !inputs.dry-run"))

    def test_only_the_tag_job_reads_secrets(self):
        self.assertEqual([name for name, job in self.jobs.items() if "secrets" in str(job)], ["tag"])
        self.assertEqual(self.jobs["tag"]["environment"], "release")

    def test_the_tag_job_runs_no_code_of_this_repository(self):
        steps = self.jobs["tag"]["steps"]
        self.assertEqual([s["uses"].split("@")[0] for s in steps if "uses" in s], ["actions/create-github-app-token", "actions/download-artifact", "actions/download-artifact"])
        for step in steps:
            self.assertNotRegex(step.get("run", ""), r"tools/|\./|git |python")


if __name__ == "__main__":
    unittest.main()
