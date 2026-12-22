"""Unit tests of the terraform-opentelekomcloud generator's inventory keys (docs/specs/terraform.md TF-1); command in the spec's implementation inventory."""

import logging

from .. import inventory, main

GENERATOR = "terraform-opentelekomcloud"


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
        "tenant_name": "eu-de_x",
        "tenant": "x",
        "network": {"main": {"cidr": "10.0.0.0/16", "name": "x", "nat": {"enabled": False, "bandwidth": 5}, "subnets": {"a": {"newbit": 4}}}},
        "bucket": {"b-1": {"versioned": True, "kms": {"key": "x"}}},
    }) == [
        "terraform-opentelekomcloud: ignoring unknown keys tenant",
        "terraform-opentelekomcloud: network.main: ignoring unknown keys name",
        "terraform-opentelekomcloud: network.main.nat: ignoring unknown keys bandwidth",
        "terraform-opentelekomcloud: network.main.subnets.a: ignoring unknown keys newbit",
        "terraform-opentelekomcloud: bucket.b-1: ignoring unknown keys versioned",
        "terraform-opentelekomcloud: bucket.b-1.kms: ignoring unknown keys key",
    ]


def test_misspelled_required_key_warns():
    assert warnings({"tenant": "x"}, fails="tenant_name") == ["terraform-opentelekomcloud: ignoring unknown keys tenant"]


def test_nested_blocks_warn_before_another_check_fails():
    network = {"cidr": "10.0.0.0/16", "nat": {"bandwidth": 5}, "subnets": {"a": {"cidr": "10.1.0.0/24"}}}
    assert warnings({"tenant_name": "eu-de_x", "network": {"main": network}}, fails="must lie inside") == [
        "terraform-opentelekomcloud: network.main.nat: ignoring unknown keys bandwidth"
    ]
    bucket = {"bucket": "Invalid", "kms": {"key": "x"}}
    assert warnings({"tenant_name": "eu-de_x", "bucket": {"b-1": bucket}}, fails="not a valid OBS bucket name") == [
        "terraform-opentelekomcloud: bucket.b-1.kms: ignoring unknown keys key"
    ]


def test_known_keys_do_not_warn():
    assert warnings({
        "tenant_name": "eu-de_x",
        "auth_url": "https://iam.example.org/v3",
        "region": "eu-de",
        "network": {
            "main": {
                "cidr": "10.0.0.0/16",
                "tags": {"any": "x"},
                "dns": ["192.0.2.53"],
                "nat": {"enabled": True, "spec": "1", "bandwidth_mbit": 5, "subnet": "a"},
                "subnets": {"a": {"newbits": 4, "index": 1, "egress": False}, "b": {"cidr": "10.0.0.0/24"}},
            }
        },
        "bucket": {
            "b-1": {
                "bucket": "b-2",
                "versioning": True,
                "kms": {"create_key": True, "pending_days": 8, "key_id": None},
                "noncurrent_expiration_days": 1,
                "abort_multipart_days": None,
                "force_destroy": True,
                "tags": {"any": "x"},
            }
        },
    }) == []
