"""Unit tests of the terraform-aws generator's subnet ranges (docs/specs/terraform.md TF-2); command in the spec's implementation inventory."""

from .. import inventory, main


def ranges(cidr="10.0.0.0/16", azs=("a", "b", "c"), **vpc):
    """{subnet: (zone, range)} of a VPC."""
    config = {"region": "r", "vpc": {"main": {"cidr": cidr, "azs": list(azs), **vpc}}}
    inventory()["parameters"] = {"generators": {"terraform-aws": config}}
    [subnets] = [doc["resource"]["aws_subnet"] for doc in main().root.values() if "aws_subnet" in doc.get("resource", {})]
    return {name: (s["availability_zone"], s["cidr_block"]) for name, s in subnets.items()}


def error(*args, **kwargs):
    """The message the compile fails with."""
    try:
        ranges(*args, **kwargs)
    except ValueError as e:
        return str(e)
    raise AssertionError(f"compiled: {args} {kwargs}")


def test_default_offsets():
    assert ranges() == {
        "main_public_0": ("a", "10.0.0.0/24"),
        "main_public_1": ("b", "10.0.1.0/24"),
        "main_public_2": ("c", "10.0.2.0/24"),
        "main_private_0": ("a", "10.0.100.0/24"),
        "main_private_1": ("b", "10.0.101.0/24"),
        "main_private_2": ("c", "10.0.102.0/24"),
    }


def test_newbits_and_offsets():
    # /20 plus 6 bits: 64 blocks of /26, the last two are private
    out = ranges("10.1.16.0/20", ("a", "b"), subnet_newbits=6, public_offset=3, private_offset=62)
    assert [cidr for _, cidr in out.values()] == ["10.1.16.192/26", "10.1.17.0/26", "10.1.31.128/26", "10.1.31.192/26"]


def test_private_only():
    assert ranges(azs=("a",), public_subnets=False, private_offset=0) == {"main_private_0": ("a", "10.0.0.0/24")}


def test_subnets_that_do_not_fit_fail():
    assert "private subnets 254..256 do not fit, 10.0.0.0/16 has 256 /24 subnets" in error(private_offset=254)
    assert "subnet_newbits gives /29, it must give /17 to /28" in error(subnet_newbits=13)


def test_overlap_fails():
    assert "public and private subnet CIDRs overlap" in error(private_offset=2)
    assert ranges(private_offset=3)["main_private_0"] == ("a", "10.0.3.0/24")
