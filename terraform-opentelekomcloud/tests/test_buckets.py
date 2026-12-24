"""Unit tests of the terraform-opentelekomcloud generator's bucket defaults (docs/specs/terraform.md TF-3); command in the spec's implementation inventory."""

from .. import inventory, main


def bucket(**keys):
    config = {"tenant_name": "eu-de", "bucket": {"b-1": keys}}
    inventory()["parameters"] = {"generators": {"terraform-opentelekomcloud": config}}
    return main().root["bucket-b_1.tf"]["resource"]


def test_empty_keys_keep_the_defaults():
    [default] = bucket()["opentelekomcloud_obs_bucket"].values()
    assert default["versioning"] is True
    assert default["force_destroy"] is False
    assert "opentelekomcloud_kms_key_v1" in bucket()
    assert bucket(versioning=None, kms={"create_key": None}) == bucket()
    assert bucket(kms=None) == bucket()
    empty = bucket(bucket=None, versioning=None, force_destroy=None, tags=None, kms={"create_key": None, "pending_days": None, "key_id": None})
    assert empty == bucket()
    # a value still replaces the default, and null still turns a lifecycle rule off
    [obs] = bucket(versioning=False, noncurrent_expiration_days=None, abort_multipart_days=None)["opentelekomcloud_obs_bucket"].values()
    assert obs["versioning"] is False
    assert "lifecycle_rule" not in obs
