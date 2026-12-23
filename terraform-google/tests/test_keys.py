"""Unit tests of the terraform-google generator's inventory keys (docs/specs/terraform.md TF-1); command in the spec's implementation inventory."""

import logging

from .. import inventory, main

GENERATOR = "terraform-google"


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
        "project": "p",
        "zone": "x",
        "network": {
            "main": {
                "cloud_nat": {},
                "nat": {"enable": False},
                "firewall": {"ssh": True},
                "subnets": {"a": {"region": "r", "cidr": "10.0.0.0/24", "gke": {"pods": "10.1.0.0/16", "services": "10.2.0.0/20", "nodes": "x"}, "flow_logs": {"sampling": 1}, "private": True}},
            }
        },
        "buckets": {
            "b": {
                "location": "EU",
                "public_access": "x",
                "lifecycle_rules": [
                    {"action": {"type": "Delete"}, "condition": {"age": 1}},
                    {"action": {"type": "Delete"}, "conditions": {"age": 365}},
                ],
            }
        },
    }) == [
        "terraform-google: ignoring unknown keys zone",
        "terraform-google: network main: ignoring unknown keys cloud_nat",
        "terraform-google: network main nat: ignoring unknown keys enable",
        "terraform-google: network main firewall: ignoring unknown keys ssh",
        "terraform-google: network main subnet a: ignoring unknown keys private",
        "terraform-google: network main subnet a gke: ignoring unknown keys nodes",
        "terraform-google: network main subnet a flow_logs: ignoring unknown keys sampling",
        "terraform-google: bucket b: ignoring unknown keys public_access",
        "terraform-google: bucket b lifecycle_rules[1]: ignoring unknown keys conditions",
    ]


def test_misspelled_required_key_warns():
    assert warnings({"projekt": "x"}, fails="project") == ["terraform-google: ignoring unknown keys projekt"]


def test_nested_blocks_warn_before_the_ranges_fail():
    subnets = {"a": {"region": "r", "cidr": "10.0.0.0/24"}, "b": {"region": "r", "cidr": "10.0.0.0/25"}}
    network = {"nat": {"enable": False}, "firewall": {"ssh": True}, "subnets": subnets}
    assert warnings({"project": "p", "network": {"main": network}}, fails="overlaps") == [
        "terraform-google: network main nat: ignoring unknown keys enable",
        "terraform-google: network main firewall: ignoring unknown keys ssh",
    ]


def test_known_keys_do_not_warn():
    assert warnings({
        "project": "p",
        "region": "r",
        "default_labels": {"any": "x"},
        "network": {
            "main": {
                "project": "host",
                "routing_mode": "REGIONAL",
                "delete_default_routes_on_create": True,
                "mtu": 1460,
                "nat": {"enabled": True, "source_ranges": "ALL_SUBNETWORKS_ALL_IP_RANGES", "log_filter": "ALL"},
                "firewall": {"iap_ssh": True, "health_checks": True, "internal": True},
                "subnets": {
                    "a": {
                        "region": "r",
                        "cidr": "10.0.0.0/24",
                        "private_google_access": True,
                        "flow_logs": {"enabled": True, "aggregation_interval": "INTERVAL_1_MIN", "flow_sampling": 1, "metadata": "x"},
                        "secondary_ranges": {"any": "10.3.0.0/24"},
                        "gke": {"pods": "10.1.0.0/16", "services": "10.2.0.0/20"},
                    }
                },
            }
        },
        "buckets": {
            "b": {
                "name": "x",
                "location": "EU",
                "storage_class": "STANDARD",
                "uniform_bucket_level_access": True,
                "public_access_prevention": "enforced",
                "versioning": True,
                "soft_delete_retention_seconds": 0,
                "force_destroy": False,
                "labels": {"any": "x"},
                "lifecycle_rules": [{"action": {"type": "Delete"}, "condition": {"age": 0}}],
                "iam": {"roles/any": ["user:x"]},
            }
        },
    }) == []
