"""Resource names of the certmanager generator (docs/specs/certmanager.md, CM-3)."""

from box import Box

from .. import inv, main

SPEC = {"spec": {"ca": {"secretName": "ca"}}}
SECTIONS = {
    "certs": ({"spec": {"secretName": "tls"}}, "apps/second-cert"),
    "issuers": (SPEC, "apps/second-issuer"),
    "clusterissuers": (SPEC, "second-cissuer"),
    "bundles": ({"spec": {"sources": [{"useDefaultCAs": True}]}}, "second-bundle"),
}


def render(**sections):
    inv["parameters"] = Box(namespace="apps", generators={"certmanager": sections})
    return {key: obj.root.to_dict() for key, obj in main({}).root.items()}



def test_same_name_fails():
    for section, (entry, output) in SECTIONS.items():
        try:
            render(**{section: {"first": {**entry, "name": "second"}, "second": entry}})
        except ValueError as e:
            assert str(e) == f"certmanager: two entries render '{output}'", section
        else:
            raise AssertionError(f"{section}: two entries rendering {output} compiled")


def test_same_name_in_two_namespaces():
    out = render(issuers={"a": {**SPEC, "name": "ca"}, "b": {**SPEC, "name": "ca", "namespace": "web"}})
    assert set(out) == {"apps/ca-issuer", "web/ca-issuer"}
