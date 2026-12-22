"""Unit tests of the terraform-opentelekomcloud generator's subnet ranges (docs/specs/terraform.md TF-2); command in the spec's implementation inventory."""

from .. import inventory, main


def ranges(subnets, cidr="10.0.0.0/16"):
    """{subnet: (range, gateway)} of a network."""
    config = {"tenant_name": "eu-de", "network": {"n": {"cidr": cidr, "subnets": subnets}}}
    inventory()["parameters"] = {"generators": {"terraform-opentelekomcloud": config}}
    resources = main().root["network-n.tf"]["resource"]["opentelekomcloud_vpc_subnet_v1"]
    return {name.removeprefix("n_"): (s["cidr"], s["gateway_ip"]) for name, s in resources.items()}


def error(*args, **kwargs):
    """The message the compile fails with."""
    try:
        ranges(*args, **kwargs)
    except ValueError as e:
        return str(e)
    raise AssertionError(f"compiled: {args} {kwargs}")


def test_position_in_sorted_order():
    assert ranges({"b": None, "a": {"newbits": 8}, "c": {}}) == {
        "a": ("10.0.0.0/24", "10.0.0.1"),
        "b": ("10.0.1.0/24", "10.0.1.1"),
        "c": ("10.0.2.0/24", "10.0.2.1"),
    }


def test_newbits_index_and_cidr():
    subnets = {"a": {"newbits": 4, "index": 15}, "b": {"cidr": "10.1.20.0/28"}, "c": {"newbits": 2, "index": 2}}
    assert ranges(subnets, "10.1.16.0/20") == {
        "a": ("10.1.31.0/24", "10.1.31.1"),
        "b": ("10.1.20.0/28", "10.1.20.1"),
        "c": ("10.1.24.0/22", "10.1.24.1"),
    }


def test_subnets_that_do_not_fit_fail():
    assert "index 256 does not fit, 10.0.0.0/16 holds 256 /24 subnets" in error({"a": {"index": 256}})
    assert "newbits 13 gives /29, allowed is /16 to /28" in error({"a": {"newbits": 13}})
    assert "10.1.0.0/24 must lie inside 10.0.0.0/16" in error({"a": {"cidr": "10.1.0.0/24"}})


def test_overlap_fails():
    message = error({"a": {"newbits": 4}, "b": {"cidr": "10.0.1.0/24"}})
    assert "subnets a (10.0.0.0/20) and b (10.0.1.0/24) overlap" in message
