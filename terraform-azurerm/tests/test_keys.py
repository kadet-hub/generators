"""Unit tests of the terraform-azurerm generator's inventory keys (docs/specs/terraform.md TF-1); command in the spec's implementation inventory."""

import logging

from .. import inventory, main

GENERATOR = "terraform-azurerm"


def warnings(config, fails=""):
    """The messages a compile of config logs; with fails, one that raises an error naming it."""
    messages = []
    handler = logging.Handler()
    handler.emit = lambda record: messages.append(record.getMessage())
    logger = logging.getLogger(main.__module__)
    logger.addHandler(handler)
    inventory()["parameters"] = {"generators": {GENERATOR: config}}
    try:
        main()
        assert not fails, f"compiled without {fails}"
    except ValueError as e:
        if not fails or fails not in str(e):
            raise
    finally:
        logger.removeHandler(handler)
    return messages


def test_unknown_keys_warn():
    assert warnings({
        "networks": {},
        "network": {
            "main": {"workload": "w", "environment": "e", "location": "l", "address_space": "10.0.0.0/16", "dns": [], "subnets": {"a": {"newbits": 8, "cidr": "x"}}}
        },
        "storage": {"s": {"workload": "w", "environment": "e", "location": "l", "resource_group": "main", "public_network_acces": "Enabled"}},
    }) == [
        "terraform-azurerm: ignoring unknown keys networks",
        "terraform-azurerm: network main: ignoring unknown keys dns",
        "terraform-azurerm: network main subnet a: ignoring unknown keys cidr",
        "terraform-azurerm: storage s: ignoring unknown keys public_network_acces",
    ]


def test_misspelled_required_key_warns():
    network = {"workload": "w", "environment": "e", "location": "l", "address_space": "10.0.0.0/16", "subnets": {"a": {"newbit": 8}}}
    assert warnings({"network": {"main": network}}, fails="newbits") == ["terraform-azurerm: network main subnet a: ignoring unknown keys newbit"]


def test_known_keys_do_not_warn():
    assert warnings({
        "network": {
            "main": {
                "workload": "w",
                "environment": "e",
                "location": "l",
                "location_short": "s",
                "instance": "002",
                "tags": {"any": "x"},
                "address_space": "10.0.0.0/16",
                "subnets": {
                    "a": {"newbits": 8, "nsg": True, "security_rules": [], "default_outbound_access_enabled": True, "private_endpoint_network_policies": "Disabled"},
                    "b": {"prefix": "10.0.9.0/24"},
                },
            }
        },
        "storage": {
            "s": {
                "workload": "w",
                "environment": "e",
                "location": "l",
                "location_short": "s",
                "instance": "002",
                "tags": {"any": "x"},
                "resource_group": "main",
                "allowed_subnets": ["a"],
                "account_replication_type": "LRS",
                "public_network_access": "Enabled",
                "shared_access_key_enabled": True,
                "infrastructure_encryption_enabled": True,
                "versioning_enabled": False,
                "delete_retention_days": 1,
                "container_delete_retention_days": 1,
                "ip_rules": ["203.0.113.1"],
                "containers": ["c"],
            },
            "t": {"workload": "t", "environment": "e", "location": "l", "resource_group_name": "rg"},
        },
    }) == []
