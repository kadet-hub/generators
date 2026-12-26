"""CHK-19, TP-2 and TP-4: locked packages and vendored schemas against the licence ledger."""

import importlib.metadata
import pathlib
import re
import tomllib
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
# CHK-19: SPDX identifiers, then the classifier and free-text names that packages of the lock declare
ALLOWED = {
    "MIT", "MIT-0", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Zlib", "PSF-2.0",
    "MIT License", "Apache Software License", "Apache 2.0", "Apache License 2.0", "BSD License", "BSD", "BSD 3-Clause",
    "Python Software Foundation License",
}
# The ledger of third-party.md (TP-4), with the licence the metadata declares: a new name here needs a row there.
EXCEPTIONS = {
    "certifi": "Mozilla Public License 2.0 (MPL 2.0)",
    "jinja2-ansible-filters": "GPL3",
    "kapicorp-reclass": "Artistic License",
    "pathspec": "Mozilla Public License 2.0 (MPL 2.0)",
    "yamllint": "GPL-3.0-or-later",
}
# TP-2: the groups whose upstream holds a NOTICE at the pinned ref; the upstreams of all other entries hold none.
UPSTREAM_NOTICE = {
    "crossplane/aws.m.upbound.io",
    "kyverno/kyverno.io",
    "kyverno/policies.kyverno.io",
    "multus/k8s.cni.cncf.io",
    "prometheus-operator/monitoring.coreos.com",
    "rabbitmq/rabbitmq.com",
}
# Groups whose files share a directory with other files.
DIRECTORY = {
    "talos/core/v1alpha1": "core",
    "terraform-aws/terraform/hashicorp/aws": "terraform",
    "terraform-azurerm/terraform/hashicorp/azurerm": "terraform",
    "terraform-google/terraform/hashicorp/google": "terraform",
    "terraform-opentelekomcloud/terraform/opentelekomcloud/opentelekomcloud": "terraform",
}
EXHIBIT_A = "This Source Code Form is subject to the terms of the Mozilla Public License, v. 2.0."
MIT_PERMISSION = "Permission is hereby granted, free of charge"


def licence(meta):
    classifiers = [c.split(" :: ")[-1] for c in meta.get_all("Classifier", []) if c.startswith("License ::")]
    return meta.get("License-Expression") or "; ".join(classifiers) or meta.get("License") or ""


def permissive(text):
    # TP-4: one alternative of an OR, with every AND and WITH term and every classifier, on the list
    if "(" in text:
        return False
    return any(all(term.strip() in ALLOWED for term in re.split(r" AND | WITH |; ", alt)) for alt in text.split(" OR "))


class Licences(unittest.TestCase):
    def test_policy_rejects_copyleft_and_unknown(self):
        refused = (
            "GPL-3.0-or-later", "Mozilla Public License 2.0 (MPL 2.0)", "", "Proprietary", "UNKNOWN",
            "Apache-2.0 WITH Commons-Clause", "LicenseRef-Proprietary AND MIT", "CC-BY-NC-4.0 AND MIT",
            "SSPL-1.0 AND MIT", "Other/Proprietary License; MIT License", "(MIT OR GPL-3.0) AND GPL-3.0", "mit",
        )
        for text in refused:
            self.assertFalse(permissive(text), text)
        for text in ("Apache-2.0 OR BSD-3-Clause", "BSD 3-Clause OR Apache-2.0", "MIT AND BSD-3-Clause", "Apache Software License; BSD License", "GPL-3.0 OR MIT"):
            self.assertTrue(permissive(text), text)

    def test_locked_packages(self):
        # TP-4: the ledger holds only packages that are run, so the lock builds no package to ship
        self.assertIs(tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["uv"]["package"], False)
        lock = tomllib.loads((ROOT / "uv.lock").read_text())
        names = {p["name"] for p in lock["package"] if "virtual" not in p["source"]}
        installed = {re.sub(r"[-_.]+", "-", d.metadata["Name"]).lower(): d for d in importlib.metadata.distributions()}
        missing = names - installed.keys()
        # only packages of other platforms are locked and not installed
        self.assertLessEqual(missing, {"pywin32", "tzdata", "colorama"}, "run with uv run --locked")
        refused = {n: licence(installed[n].metadata) for n in names - missing if not permissive(licence(installed[n].metadata))}
        self.assertEqual(refused, EXCEPTIONS)

    def test_vendored_schema_notices(self):
        needs_notice, needs_licence, groups = set(), set(), set()
        for sources in sorted(ROOT.glob("*/schemas/sources.yaml")):
            for group, entry in yaml.safe_load(sources.read_text()).items():
                name = f"{sources.parent.parent.name}/{group}"
                groups.add(name)
                directory = sources.parent / DIRECTORY.get(name, group)
                self.assertTrue(directory.is_dir(), name)
                # TP-4: what ships is permissive, or MPL-2.0 with its notice
                self.assertIn(entry["license"], ("Apache-2.0", "MIT", "MPL-2.0"), name)
                if entry["license"] == "MPL-2.0":
                    self.assertTrue((directory / "NOTICE").read_text().startswith(EXHIBIT_A), name)
                if entry["license"] == "MPL-2.0" or name in UPSTREAM_NOTICE:
                    needs_notice.add(directory)
                if entry["license"] == "MIT":
                    self.assertIn(MIT_PERMISSION, (directory / "LICENSE").read_text(), name)
                    needs_licence.add(directory)
        self.assertLessEqual(UPSTREAM_NOTICE, groups)
        self.assertEqual({n.parent for n in ROOT.glob("*/schemas/**/NOTICE")}, needs_notice)
        self.assertEqual({n.parent for n in ROOT.glob("*/schemas/**/LICENSE")}, needs_licence)


if __name__ == "__main__":
    unittest.main()
