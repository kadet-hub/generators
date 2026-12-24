"""Unit tests of the flux generator (docs/specs/flux.md); command in the spec's implementation inventory."""

from kapitan.inputs.kadet import inventory_global

from .. import main


def render(**sections):
    inventory_global()["unit-test"] = {"parameters": {"generators": {"flux": sections}}}
    return {key: obj for key, obj in main({}).root.items()}


def test_oci_repository_defaults():
    out = render(oci_repositories={"plain": {"url": "oci://r.example/a"}, "set": {"url": "oci://r.example/b", "provider": "aws", "spec": {"timeout": "2m"}}})
    plain, other = out["flux-system/plain-ocirepository"]["spec"], out["flux-system/set-ocirepository"]["spec"]
    assert (plain["provider"], plain["timeout"]) == ("generic", "60s"), plain
    assert (other["provider"], other["timeout"]) == ("aws", "2m"), other


def test_helm_chart_template_defaults():
    out = render(
        helm_repositories={"charts": {"url": "https://charts.example"}},
        helm_releases={
            "plain": {"source": "charts"},
            "pinned": {"source": "charts", "version": "1.2.3"},
            "passthrough": {"spec": {"chart": {"spec": {"chart": "x", "sourceRef": {"kind": "HelmRepository", "name": "charts"}, "reconcileStrategy": "Revision"}}}},
        },
    )
    chart = {name: out[f"flux-system/{name}-helmrelease"]["spec"]["chart"]["spec"] for name in ("plain", "pinned", "passthrough")}
    assert (chart["plain"]["version"], chart["plain"]["reconcileStrategy"]) == ("*", "ChartVersion"), chart
    assert (chart["pinned"]["version"], chart["pinned"]["reconcileStrategy"]) == ("1.2.3", "ChartVersion"), chart
    assert (chart["passthrough"]["version"], chart["passthrough"]["reconcileStrategy"]) == ("*", "Revision"), chart


def test_oci_chart_template_passes_through():
    chart = {"kind": "OCIRepository", "spec": {"url": "oci://r.example/charts/x", "ref": {"tag": "1.0.0"}}}
    out = render(helm_releases={"inline": {"spec": {"chart": chart}}})
    assert out["flux-system/inline-helmrelease"]["spec"]["chart"] == chart


def test_chart_and_version_need_a_source():  # FLX-4
    template = {"chart": {"spec": {"chart": "cilium", "sourceRef": {"kind": "HelmRepository", "name": "charts"}}}}
    for keys in ({"version": "v1.21.2"}, {"chart": "cilium"}, {"chart": "cilium", "version": "v1.21.2"}):
        try:
            out = render(helm_releases={"cilium": {"spec": template, **keys}})
        except ValueError as e:
            assert str(e) == (
                f"flux: HelmRelease flux-system/cilium sets {' and '.join(keys)} without source; "
                "they are read with source only, so set them in spec.chart.spec"
            )
        else:
            raise AssertionError(f"no ValueError: {out}")
    # null is unset, as for every flat key
    out = render(helm_releases={"cilium": {"spec": template, "chart": None, "version": None}})
    assert out["flux-system/cilium-helmrelease"]["spec"]["chart"]["spec"]["version"] == "*"


def test_non_mapping_chart_passes_through():
    # no template, so no defaults; the gate's schema check reports it as before (FLX-2)
    out = render(helm_releases={"bad": {"spec": {"chart": "podinfo"}}, "bad-spec": {"spec": {"chart": {"spec": "podinfo"}}}})
    assert out["flux-system/bad-helmrelease"]["spec"]["chart"] == "podinfo"
    assert out["flux-system/bad-spec-helmrelease"]["spec"]["chart"] == {"spec": "podinfo"}


def test_depends_on_must_be_a_list():
    for entry, message in (
        ({"depends_on": "infrastructure"}, "flux kustomizations: depends_on takes a list, not 'infrastructure'"),
        ({"depends_on": {"name": "infrastructure"}}, "flux kustomizations: depends_on takes a list, not {'name': 'infrastructure'}"),
        ({"spec": {"dependsOn": "infrastructure"}}, "flux kustomizations: spec.dependsOn of 'flux-system/apps' takes a list, not 'infrastructure'"),
    ):
        try:
            render(kustomizations={"apps": {"path": "./apps", **entry}})
        except ValueError as e:
            assert str(e) == message, e
        else:
            raise AssertionError(f"no ValueError for {entry}")
    out = render(kustomizations={"apps": {"path": "./apps", "depends_on": ["infrastructure"]}})
    assert out["flux-system/apps-kustomization"]["spec"]["dependsOn"] == [{"name": "infrastructure"}]
