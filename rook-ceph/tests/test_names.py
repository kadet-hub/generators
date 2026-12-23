"""Resource names of the rook-ceph generator (docs/specs/rook-ceph.md, RK-1)."""

from box import Box

from .. import inv, main

SECTIONS = {
    "clusters": ({"ceph_version": {"image": "ceph"}}, "apps/second-cephcluster"),
    "block_pools": ({}, "apps/second-blockpool"),
    "filesystems": ({}, "apps/second-cephfs"),
    "object_stores": ({}, "apps/second-objectstore"),
    "object_store_users": ({}, "apps/second-objectuser"),
    "nfs": ({}, "apps/second-nfs"),
    "rbd_mirrors": ({}, "apps/second-rbdmirror"),
    "clients": ({}, "apps/second-client"),
}


def render(**sections):
    inv["parameters"] = Box(namespace="apps", generators={"rook-ceph": sections})
    return {key: obj.root.to_dict() for key, obj in main({}).root.items()}



def test_same_name_fails():
    for section, (entry, output) in SECTIONS.items():
        try:
            render(**{section: {"first": {**entry, "name": "second"}, "second": entry}})
        except ValueError as e:
            assert str(e) == f"rook-ceph: two entries render '{output}'", section
        else:
            raise AssertionError(f"{section}: two entries rendering {output} compiled")


def test_same_name_in_two_namespaces():
    out = render(block_pools={"a": {"name": "ssd"}, "b": {"name": "ssd", "namespace": "ceph"}})
    assert set(out) == {"apps/ssd-blockpool", "ceph/ssd-blockpool"}
