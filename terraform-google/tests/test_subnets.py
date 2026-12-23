"""Unit tests of the terraform-google generator's subnet ranges (docs/specs/terraform.md TF-2); command in the spec's implementation inventory."""

from .. import inventory, main


def ranges(**subnets):
    """{subnet: (primary range, {name: secondary range})} of a network."""
    subnets = {name: {"region": "r", **subnet} for name, subnet in subnets.items()}
    inventory()["parameters"] = {"generators": {"terraform-google": {"project": "p", "network": {"n": {"subnets": subnets}}}}}
    resources = main().root["network-n.tf"]["resource"]
    out = {
        s["name"]: (s["ip_cidr_range"], {r["range_name"]: r["ip_cidr_range"] for r in s.get("secondary_ip_range", [])})
        for s in resources["google_compute_subnetwork"].values()
    }
    # the internal firewall rule admits exactly the ranges of the network
    internal = resources["google_compute_firewall"]["n_allow_internal"]["source_ranges"]
    assert sorted(internal) == sorted(cidr for primary, secondary in out.values() for cidr in (primary, *secondary.values()))
    return out


def error(*args, **kwargs):
    """The message the compile fails with."""
    try:
        ranges(*args, **kwargs)
    except ValueError as e:
        return str(e)
    raise AssertionError(f"compiled: {args} {kwargs}")


def test_primary_and_secondary_ranges():
    gke = {"pods": "10.4.0.0/14", "services": "10.8.0.0/20"}
    assert ranges(a={"cidr": "10.0.0.0/20", "gke": gke, "secondary_ranges": {"x": "10.9.0.0/24"}}, b={"cidr": "10.0.16.0/20"}) == {
        "a": ("10.0.0.0/20", {"a-pods": "10.4.0.0/14", "a-services": "10.8.0.0/20", "x": "10.9.0.0/24"}),
        "b": ("10.0.16.0/20", {}),
    }


def test_overlap_fails():
    assert error(a={"cidr": "10.0.0.0/20"}, b={"cidr": "10.0.15.0/24"}) == (
        "terraform-google: network n: subnet a 10.0.0.0/20 overlaps subnet b 10.0.15.0/24"
    )
    assert error(a={"cidr": "10.0.0.0/20", "secondary_ranges": {"x": "10.1.0.0/16"}}, b={"cidr": "10.1.2.0/24"}) == (
        "terraform-google: network n: secondary range x of subnet a 10.1.0.0/16 overlaps subnet b 10.1.2.0/24"
    )


def test_range_with_host_bits_fails():
    assert "network n subnet a: invalid CIDR: 10.0.0.1/20 has host bits set" in error(a={"cidr": "10.0.0.1/20"})
