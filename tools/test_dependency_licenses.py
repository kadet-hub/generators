"""CHK-19 and TP-2: locked packages and vendored schemas against the licence ledger."""

import importlib.metadata
import pathlib
import re
import tomllib
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
PERMISSIVE = re.compile(r"\b(MIT|MIT-0|BSD|Apache|ISC|Zlib|PSF)\b")
COPYLEFT = re.compile(r"GPL|MPL|Mozilla|Artistic|EPL|CDDL")
# The ledger of third-party.md (TP-4): a new name here needs a row there.
EXCEPTIONS = {"certifi", "jinja2-ansible-filters", "kapicorp-reclass", "pathspec", "yamllint"}


def licence(meta):
    classifiers = [c.split(" :: ")[-1] for c in meta.get_all("Classifier", []) if c.startswith("License ::")]
    return meta.get("License-Expression") or "; ".join(classifiers) or meta.get("License") or ""


def permissive(text):
    return bool(PERMISSIVE.search(text)) and not COPYLEFT.search(text)


class Licences(unittest.TestCase):
    def test_policy_rejects_copyleft_and_unknown(self):
        for text in ("GPL-3.0-or-later", "Mozilla Public License 2.0 (MPL 2.0)", "", "Proprietary"):
            self.assertFalse(permissive(text), text)
        self.assertTrue(permissive("Apache-2.0 OR BSD-3-Clause"))

    def test_locked_packages(self):
        lock = tomllib.loads((ROOT / "uv.lock").read_text())
        names = {p["name"] for p in lock["package"] if "virtual" not in p["source"]}
        installed = {re.sub(r"[-_.]+", "-", d.metadata["Name"]).lower(): d for d in importlib.metadata.distributions()}
        missing = names - installed.keys()
        # only packages of other platforms are locked and not installed
        self.assertLessEqual(missing, {"pywin32", "tzdata", "colorama"}, "run with uv run --locked")
        refused = {n for n in names - missing if not permissive(licence(installed[n].metadata))}
        self.assertEqual(refused, EXCEPTIONS)

    def test_vendored_schema_notices(self):
        for sources in ROOT.glob("*/schemas/sources.yaml"):
            for group, entry in yaml.safe_load(sources.read_text()).items():
                if entry["license"] in ("MIT", "MPL-2.0"):
                    # talos lists core/v1alpha1, whose NOTICE lies in core/
                    top = sources.parent / group.split("/")[0]
                    self.assertTrue((top / "NOTICE").is_file() or (top / "LICENSE").is_file(), top)


if __name__ == "__main__":
    unittest.main()
