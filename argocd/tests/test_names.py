"""Resource names of the argocd generator (docs/specs/argocd.md, ACD-9)."""

from box import Box

from .. import inv, main

SECTIONS = {
    "applications": ({"project": "default"}, "argocd/second-application"),
    "projects": ({}, "argocd/second-appproject"),
    "application_sets": ({}, "argocd/second-appset"),
}


def render(**sections):
    inv["parameters"] = Box(namespace="apps", generators={"argocd": sections})
    return {key: obj.root.to_dict() for key, obj in main({}).root.items()}



def test_same_name_fails():
    for section, (entry, output) in SECTIONS.items():
        try:
            render(**{section: {"first": {**entry, "name": "second"}, "second": entry}})
        except ValueError as e:
            assert str(e) == f"argocd: two entries render '{output}'", section
        else:
            raise AssertionError(f"{section}: two entries rendering {output} compiled")


def test_same_name_in_two_namespaces():
    out = render(projects={"a": {"name": "web"}, "b": {"name": "web", "namespace": "apps"}})
    assert set(out) == {"argocd/web-appproject", "apps/web-appproject"}
