"""Unit tests of the legacy kyverno.io sections, which Kyverno 1.20 rejects and no longer executes (README, Legacy kyverno.io kinds).

Run as test_match_kinds.py describes.
"""

from box import Box

from .. import _REMOVED_SECTIONS, inv, main

CEL_ENTRY = {"require-team": {"match_kinds": ["Pod"], "validations": [{"expression": "true"}]}}


def render(**sections):
    inv["parameters"] = Box(generators={"kyverno": sections})
    return list(main({}).root)


def test_removed_section_fails_the_compile():
    for section in _REMOVED_SECTIONS:
        # next to a CEL kind, which must not hide the error
        for sections in ({section: {"x": {}}}, {"validating_policies": CEL_ENTRY, section: {"x": {}}}):
            try:
                render(**sections)
            except ValueError as e:
                message = str(e)
                assert message.startswith(f"{section}:"), message
                assert "https://kyverno.io/docs/guides/migration-to-cel/" in message, message
            else:
                raise AssertionError(f"{section} compiled")


def test_empty_removed_section_is_fine():
    for section in _REMOVED_SECTIONS:
        for empty in ({}, None):
            assert render(validating_policies=CEL_ENTRY, **{section: empty}) == ["require-team-vpol"]
