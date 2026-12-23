"""Resource names of the kyverno generator (docs/specs/kyverno.md, KYV-1)."""

from box import Box

from .. import inv, main

SPEC = {"spec": {"validations": []}}
SECTIONS = {
    "cluster_policies": ({}, "second-cpol"),
    "policies": ({}, "apps/second-pol"),
    "policy_exceptions": ({}, "apps/second-polex"),
    "cluster_cleanup_policies": ({}, "second-ccleanup"),
    "cleanup_policies": ({}, "apps/second-cleanup"),
    "validating_policies": (SPEC, "second-vpol"),
    "namespaced_validating_policies": (SPEC, "apps/second-nvpol"),
    "mutating_policies": (SPEC, "second-mpol"),
    "namespaced_mutating_policies": (SPEC, "apps/second-nmpol"),
    "generating_policies": (SPEC, "second-gpol"),
    "namespaced_generating_policies": (SPEC, "apps/second-ngpol"),
    "deleting_policies": (SPEC, "second-dpol"),
    "namespaced_deleting_policies": (SPEC, "apps/second-ndpol"),
    "cel_policy_exceptions": (SPEC, "apps/second-celpolex"),
}


def render(**sections):
    inv["parameters"] = Box(namespace="apps", generators={"kyverno": sections})
    return {key: obj.root.to_dict() for key, obj in main({}).root.items()}



def test_same_name_fails():
    for section, (entry, output) in SECTIONS.items():
        try:
            render(**{section: {"first": {**entry, "name": "second"}, "second": entry}})
        except ValueError as e:
            assert str(e) == f"kyverno: two entries render '{output}'", section
        else:
            raise AssertionError(f"{section}: two entries rendering {output} compiled")


def test_same_name_in_every_section():
    out = render(**{section: {"second": entry} for section, (entry, _) in SECTIONS.items()})
    assert set(out) == {output for _, output in SECTIONS.values()} and len(out) == 14


def test_same_name_in_two_namespaces():
    out = render(namespaced_validating_policies={"a": {**SPEC, "name": "p"}, "b": {**SPEC, "name": "p", "namespace": "web"}})
    assert set(out) == {"apps/p-nvpol", "web/p-nvpol"}
