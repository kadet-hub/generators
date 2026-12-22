"""Unit tests of the terraform-azurerm generator's subnet ranges (docs/specs/terraform.md TF-2); command in the spec's implementation inventory."""

from .. import inventory, main


def ranges(subnets, space="10.0.0.0/16"):
    """{subnet: range} of a network."""
    network = {"workload": "w", "environment": "e", "location": "l", "address_space": space, "subnets": subnets}
    inventory()["parameters"] = {"generators": {"terraform-azurerm": {"network": {"n": network}}}}
    resources = main().root["network-n.tf"]["resource"]["azurerm_subnet"]
    return {name.removeprefix("n_"): subnet["address_prefixes"] for name, subnet in resources.items()}


def error(*args, **kwargs):
    """The message the compile fails with."""
    try:
        ranges(*args, **kwargs)
    except ValueError as e:
        return str(e)
    raise AssertionError(f"compiled: {args} {kwargs}")


def test_first_free_block_in_inventory_order():
    assert ranges({"z": {"newbits": 8}, "a": {"newbits": 4}, "b": {"newbits": 8}}) == {
        "z": ["10.0.0.0/24"],
        "a": ["10.0.16.0/20"],  # aligned, behind z
        "b": ["10.0.1.0/24"],  # the gap between z and a
    }


def test_explicit_prefix_is_taken_first():
    assert ranges({"auto": {"newbits": 8}, "fixed": {"prefix": "10.0.0.0/23"}}) == {
        "auto": ["10.0.2.0/24"],
        "fixed": ["10.0.0.0/23"],
    }


def test_subnets_that_do_not_fit_fail():
    assert error({"a": {"newbits": 1}, "b": {"newbits": 1}, "c": {"newbits": 8}}) == (
        "network n subnet c: no free /24 left in 10.0.0.0/16"
    )
    assert "/30 is smaller than /29" in error({"a": {"newbits": 14}})
    assert "10.1.0.0/24 is outside address_space 10.0.0.0/16" in error({"a": {"prefix": "10.1.0.0/24"}})


def test_overlap_fails():
    message = error({"a": {"prefix": "10.0.0.0/23"}, "b": {"prefix": "10.0.1.0/24"}})
    assert message == "network n subnet b: 10.0.1.0/24 overlaps subnet a (10.0.0.0/23)"
